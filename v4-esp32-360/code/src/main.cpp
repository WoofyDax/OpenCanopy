// OpenCanopy v4: 360 degree camera trap on one ESP32-S3.  See docs/02_DESIGN_ARCHITECTURE.md, firmware section.
// PIR k wakes the chip -> sector k's camera exposes first, then the other two opposite pairs -> the governor checks motion and distance ->
// accepted: read all six out (two SPI buses in parallel) and repeat; rejected: keep one frame marked R and go back to sleep.
#include <Arduino.h>
#include <JPEGDEC.h>
#include <SD_MMC.h>
#include <SPI.h>
#include <Update.h>
#include <Wire.h>
#include <driver/gpio.h>
#include <driver/rtc_io.h>
#include <esp_sleep.h>
#include <esp_task_wdt.h>
#include <esp32s3/rtc.h>
#include "mega_cam.h"
#include "oc_core.h"
#include "pins.h"
using namespace oc;

static SPIClass busA(FSPI), busB(HSPI); static MegaCam cam[6]; static Config cfg; static JPEGDEC jpg; static SemaphoreHandle_t sdLock;
static uint8_t *bg[6], *thumb, *big; constexpr size_t BIG = 2 * 1024 * 1024, CHUNK = 16 * 1024; static uint8_t* io[2];
static bool sdOk = false, rtcOk = false, bgOk[6]; static uint32_t bgAt = 0;
RTC_DATA_ATTR static uint32_t eventCount = 0; RTC_DATA_ATTR static EventGate gate; RTC_DATA_ATTR static int lastSector = 0;

// ------------------------------------------------------------ status light (first minute only, dark afterwards)
static void light(uint8_t r, uint8_t g, uint8_t b) { neopixelWrite(PIN_RGB, r, g, b); }

// ------------------------------------------------------------ DS3231 clock
static uint8_t bcd(uint8_t v) { return v / 10 << 4 | v % 10; } static uint8_t dec(uint8_t v) { return (v >> 4) * 10 + (v & 15); }
static bool rtcRead(Clock& k, float& temp) {
  Wire.beginTransmission(0x68); Wire.write(0); if (Wire.endTransmission()) return false; if (Wire.requestFrom(0x68, 19) != 19) return false;
  uint8_t r[19]; for (auto& x : r) x = Wire.read();
  k = {2000 + dec(r[6]), dec(r[5] & 0x1F), dec(r[4]), dec(r[2] & 0x3F), dec(r[1]), dec(r[0] & 0x7F)}; temp = (int8_t)r[17] + (r[18] >> 6) * 0.25f;
  return valid(k) && !(r[15] & 0x80);                              // bit 7 of the status register = the clock stopped since it was last set
}
static bool rtcWrite(const Clock& k) {
  Wire.beginTransmission(0x68); Wire.write(0); for (int v : {k.s, k.mi, k.h}) Wire.write(bcd(v)); Wire.write(1); for (int v : {k.d, k.mo, k.y - 2000}) Wire.write(bcd(v)); if (Wire.endTransmission()) return false;
  Wire.beginTransmission(0x68); Wire.write(0x0F); Wire.write(0); return Wire.endTransmission() == 0;
}
static Clock now(float* t = nullptr) { Clock k{2025, 1, 1, 0, 0, 0}; float c = 0; Clock q; if (rtcRead(q, c)) { k = q; rtcOk = true; } else rtcOk = false; if (t) *t = c; return k; }
static uint32_t nowSeconds() { return esp_rtc_get_time_us() / 1000000ULL; }

// ------------------------------------------------------------ card
static void appendLine(const char* path, const char* s) { xSemaphoreTake(sdLock, portMAX_DELAY); File f = SD_MMC.open(path, FILE_APPEND, true); if (f) { f.print(s); f.close(); } xSemaphoreGive(sdLock); }
static uint32_t freeMb() { return (SD_MMC.totalBytes() - SD_MMC.usedBytes()) >> 20; }
static void readCard() {
  SD_MMC.setPins(PIN_SD_CLK, PIN_SD_CMD, PIN_SD_D0);
  for (int i = 0; i < 3 && !sdOk; ++i) { sdOk = SD_MMC.begin("/sdcard", true, false, 20000); if (!sdOk) delay(200); }
  if (!sdOk) return;
  if (File f = SD_MMC.open("/config.txt")) { String s = f.readString(); f.close(); int bad = parse_config(s.c_str(), cfg); if (bad) appendLine("/problems.txt", ("config.txt: " + String(bad) + " line(s) ignored\n").c_str()); }
  if (File f = SD_MMC.open("/settime.txt")) { Clock k; String s = f.readStringUntil('\n'); f.close(); if (parse_clock(s.c_str(), k) && rtcWrite(k)) SD_MMC.remove("/settime.txt"); else appendLine("/problems.txt", "settime.txt not understood; use 2027-05-14 18:30:00\n"); }
  if (File f = SD_MMC.open("/firmware.bin")) { bool ok = Update.begin(f.size()) && Update.writeStream(f) == f.size() && Update.end(true); f.close(); SD_MMC.rename("/firmware.bin", ok ? "/firmware.done" : "/firmware.bad"); if (ok) ESP.restart(); }
}

// ------------------------------------------------------------ cameras
static void busesOff() { busA.end(); busB.end(); for (int p : {PIN_SCK_A, PIN_MOSI_A, PIN_MISO_A, PIN_SCK_B, PIN_MOSI_B, PIN_MISO_B}) pinMode(p, INPUT_PULLDOWN); for (int p : PIN_CS) { pinMode(p, OUTPUT); digitalWrite(p, LOW); } }   // never feed an unpowered camera through its signal pins
static int camerasOn() {
  for (int p : PIN_LAMP) { pinMode(p, OUTPUT); digitalWrite(p, LOW); } digitalWrite(PIN_CAM_EN, HIGH); pinMode(PIN_CAM_EN, OUTPUT); delay(60);
  busA.begin(PIN_SCK_A, PIN_MISO_A, PIN_MOSI_A, -1); busB.begin(PIN_SCK_B, PIN_MISO_B, PIN_MOSI_B, -1); int n = 0;
  for (int k = 0; k < 6; ++k) cam[k].attach(k & 1 ? &busB : &busA, PIN_CS[k]);
  for (int k = 0; k < 6; ++k) { for (int t = 0; t < 3 && !cam[k].ok; ++t) cam[k].begin(); n += cam[k].ok; esp_task_wdt_reset(); } return n;
}
static void camerasOff() { for (int p : PIN_LAMP) digitalWrite(p, LOW); busesOff(); digitalWrite(PIN_CAM_EN, LOW); for (auto& c : cam) c.ok = false; }
static void lampPair(int i, bool on) { digitalWrite(PIN_LAMP[i], on && cfg.lamps); }

struct Job { MegaCam* c; int bus; char path[64]; bool ok; TaskHandle_t boss; };
static bool save(MegaCam& c, int bus, const char* path) {          // camera buffer -> card, in 16 kB pieces
  uint32_t n = c.length(); if (n < 1000 || n > 4000000) return false;
  xSemaphoreTake(sdLock, portMAX_DELAY); File f = SD_MMC.open(path, FILE_WRITE, true); xSemaphoreGive(sdLock); if (!f) return false; bool ok = true;
  while (n && ok) { uint32_t m = n < CHUNK ? n : CHUNK; c.read(io[bus], m); xSemaphoreTake(sdLock, portMAX_DELAY); ok = f.write(io[bus], m) == m; xSemaphoreGive(sdLock); n -= m; esp_task_wdt_reset(); }
  xSemaphoreTake(sdLock, portMAX_DELAY); f.close(); if (!ok) SD_MMC.remove(path); xSemaphoreGive(sdLock); return ok;
}
static void saveTask(void* p) { Job* j = (Job*)p; esp_task_wdt_add(nullptr); j->ok = save(*j->c, j->bus, j->path); esp_task_wdt_delete(nullptr); xTaskNotifyGive(j->boss); vTaskDelete(nullptr); }
static int savePair(Job& a, Job& b) {                              // both SPI buses at once, one per core
  a.boss = b.boss = xTaskGetCurrentTaskHandle(); int n = 0; for (Job* j : {&a, &b}) if (j->c) { xTaskCreatePinnedToCore(saveTask, "save", 6144, j, 5, nullptr, j->bus); ++n; }
  for (int i = 0; i < n; ++i) ulTaskNotifyTake(pdFALSE, portMAX_DELAY); return (a.c && a.ok) + (b.c && b.ok);
}
static bool expose(const Step& s) {                                // one opposite pair, lamps on only while the shutters are open
  lampPair(s.lamp_pair, true); delay(cfg.lamps ? cfg.lamp_lead_ms : 0); MegaCam *a = &cam[s.cam_a], *b = &cam[s.cam_b]; if (a->ok) a->trigger(); if (b->ok) b->trigger();
  bool r = false; if (a->ok) r |= a->wait_done(1500); if (b->ok) r |= b->wait_done(1500); lampPair(s.lamp_pair, false); return r;
}
static int drawThumb(JPEGDRAW* d) { for (int y = 0; y < d->iHeight; ++y) { int Y = d->y + y; if (Y >= TH) break; for (int x = 0; x < d->iWidthUsed; ++x) if (d->x + x < TW) thumb[Y * TW + d->x + x] = ((uint8_t*)d->pPixels)[y * d->iWidth + x]; } return 1; }
static bool grabThumb(MegaCam& c, uint32_t* len = nullptr) {       // whole JPEG to PSRAM, decoded at 1/8 scale in grey
  uint32_t n = c.length(); if (n < 1000 || n > BIG) return false; for (uint32_t i = 0; i < n; i += CHUNK) c.read(big + i, n - i < CHUNK ? n - i : CHUNK); if (len) *len = n;
  if (!jpg.openRAM(big, n, drawThumb)) return false; jpg.setPixelType(EIGHT_BIT_GRAYSCALE); bool ok = jpg.decode(0, 0, JPEG_SCALE_EIGHTH); jpg.close(); return ok;
}
static void refreshBackground() { Step s[3]; plan_sweep(0, s); for (auto& q : s) { if (digitalRead(PIN_PIR[q.cam_a]) || digitalRead(PIN_PIR[q.cam_b])) continue; expose(q); for (int k : {q.cam_a, q.cam_b}) if (cam[k].ok && grabThumb(cam[k])) { memcpy(bg[k], thumb, TW * TH); bgOk[k] = true; } esp_task_wdt_reset(); } bgAt = nowSeconds(); }

static void clip(int k, const Clock& t) {                          // optional 720p MJPEG clip from the triggering sector
  if (!cam[k].set_mode(MegaCam::HD)) return; char p[72]; snprintf(p, sizeof p, "/%s/%04d%02d%02d/%02d%02d%02d_S%d.avi", cfg.site, t.y, t.mo, t.d, t.h, t.mi, t.s, k); File f = SD_MMC.open(p, FILE_WRITE, true);
  if (f) { uint8_t h[AVI_HEADER], e[16]; avi_header(h, 1280, 720, 4, 0, 0, 0); f.write(h, AVI_HEADER); static uint8_t idx[16 * 600]; uint32_t n = 0, off = 4, mx = 0, t0 = millis(); lampPair(k % 3, true);
    while (millis() - t0 < cfg.clip_seconds * 1000UL && n < 600) { cam[k].trigger(); if (!cam[k].wait_done(1000)) break; uint32_t L = cam[k].length(); if (L < 500 || L > BIG) break; for (uint32_t i = 0; i < L; i += CHUNK) cam[k].read(big + i, L - i < CHUNK ? L - i : CHUNK);
      avi_chunk_head(e, L); f.write(e, 8); if (f.write(big, L) != L) break; if (L & 1) f.write((uint8_t)0); avi_index_entry(idx + 16 * n, off, L); off += 8 + L + (L & 1); if (L > mx) mx = L; ++n; esp_task_wdt_reset(); }
    lampPair(k % 3, false); float fps = n * 1000.0f / (millis() - t0 + 1); memcpy(e, "idx1", 4); uint32_t z = n * 16; memcpy(e + 4, &z, 4); f.write(e, 8); f.write(idx, z); f.seek(0); avi_header(h, 1280, 720, fps < 0.5f ? 0.5f : fps, n, off - 4, mx); f.write(h, AVI_HEADER); f.close(); }
  cam[k].set_mode(MegaCam::QXGA);
}

// ------------------------------------------------------------ one trigger
static void handle(uint8_t mask) {
  uint32_t t0 = millis(); int k = pick_sector(mask, lastSector); if (k < 0) return; lastSector = k; float temp = 0; Clock t = now(&temp);
  if (!sdOk || freeMb() < (uint32_t)cfg.min_free_mb || !gate.allow(nowSeconds(), t.h, cfg)) return;
  Step s[3]; plan_sweep(k, s); expose(s[0]); uint32_t first = millis() - t0; expose(s[1]); expose(s[2]);        // all six frames now wait inside the cameras
  Reading r{Verdict::NO_MOTION, -1, 0, 0, 0, 0, 0, 0}; uint32_t len = 0; bool have = cam[k].ok && grabThumb(cam[k], &len);
  float h = cfg.mount_height_m + (k & 1 ? LENS_Z_HIGH : LENS_Z_LOW); if (have && bgOk[k]) r = govern(thumb, bg[k], h, cfg); else r.verdict = Verdict::OK;    // no background yet: keep everything
  bool ok = r.verdict == Verdict::OK; int files = 0; char p[72];
  if (have && (ok || cfg.keep_rejected)) { image_path(p, sizeof p, cfg.site, t, k, 0, ok); File f = SD_MMC.open(p, FILE_WRITE, true); if (f) { files += f.write(big, len) == len; f.close(); } }
  if (ok) for (int b = 0; b < cfg.burst; ++b) {
    if (b) for (auto& q : s) expose(q);
    for (auto& q : s) { Job a{}, c{}; for (int i = 0; i < 2; ++i) { int m = i ? q.cam_b : q.cam_a; Job& j = i ? c : a; if (cam[m].ok && !(b == 0 && m == k && have)) { j.c = &cam[m]; j.bus = m & 1; image_path(j.path, sizeof j.path, cfg.site, t, m, b, true); } } files += savePair(a, c); }
  }
  if (ok && cfg.clip_seconds) clip(k, t);
  char line[160]; log_line(line, sizeof line, t, mask, k, r, files, first, millis() - t0, temp); snprintf(p, sizeof p, "/%s/log.csv", cfg.site); if (!SD_MMC.exists(p)) appendLine(p, LOG_HEADER); appendLine(p, line); ++eventCount;
}
static uint8_t pirMask() { uint8_t m = 0; for (int i = 0; i < 6; ++i) m |= digitalRead(PIN_PIR[i]) << i; return m; }

void setup() {
  digitalWrite(PIN_CAM_EN, LOW); pinMode(PIN_CAM_EN, OUTPUT); for (int p : PIN_PIR) { rtc_gpio_deinit((gpio_num_t)p); pinMode(p, INPUT_PULLDOWN); } bool woke = esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_EXT1; uint8_t wmask = 0;
  if (woke) { uint64_t w = esp_sleep_get_ext1_wakeup_status(); for (int i = 0; i < 6; ++i) if (w >> PIN_PIR[i] & 1) wmask |= 1 << i; }
  Serial.begin(115200); sdLock = xSemaphoreCreateMutex(); esp_task_wdt_init(30, true); esp_task_wdt_add(nullptr); Wire.begin(PIN_SDA, PIN_SCL, 100000);
  for (auto& b : bg) b = (uint8_t*)ps_malloc(TW * TH); thumb = (uint8_t*)ps_malloc(TW * TH); big = (uint8_t*)ps_malloc(BIG); for (auto& b : io) b = (uint8_t*)heap_caps_malloc(CHUNK, MALLOC_CAP_DMA);
  for (int pin : {PIN_CAM_EN, PIN_LAMP[0], PIN_LAMP[1], PIN_LAMP[2], PIN_CS[0], PIN_CS[1], PIN_CS[2], PIN_CS[3], PIN_CS[4], PIN_CS[5], PIN_PIR[0], PIN_PIR[1], PIN_PIR[2], PIN_PIR[3], PIN_PIR[4], PIN_PIR[5]}) gpio_sleep_sel_dis((gpio_num_t)pin);   // keep camera power and selects driven while the chip naps
  bool mem = big && thumb && bg[5] && io[1]; readCard(); int n = camerasOn();
  if (woke && mem) { handle(wmask); }
  else {
    float tc; Clock t = now(&tc); int cams = 0; for (int i = 0; i < 6; ++i) cams |= cam[i].ok << i; char l[200]; snprintf(l, sizeof l, "%04d-%02d-%02d %02d:%02d:%02d BOOT reason=%d cameras=%d/6 mask=%02X card=%s free=%luMB clock=%s temp=%.1fC psram=%s\n", t.y, t.mo, t.d, t.h, t.mi, t.s, esp_reset_reason(), n, cams, sdOk ? "ok" : "MISSING", sdOk ? (unsigned long)freeMb() : 0UL, rtcOk ? "ok" : "NOT SET", tc, mem ? "ok" : "FAILED");
    Serial.print(l); if (sdOk) appendLine("/boot.txt", l);
    bool good = n == 6 && sdOk && rtcOk && mem; for (int i = 0; i < (good ? 5 : 15); ++i) { good ? light(0, 40, 0) : !sdOk ? light(40, 0, 0) : !rtcOk ? light(0, 0, 40) : light(40, 20, 0); delay(250); light(0, 0, 0); delay(250); esp_task_wdt_reset(); }   // green ok, red card, blue clock, amber camera
    if (n) refreshBackground();
  }
}
void loop() {
  esp_task_wdt_reset();
  if (cfg.long_run) { uint32_t t = millis(); while (pirMask() && millis() - t < 8000) delay(20); camerasOff(); uint64_t m = 0; for (int p : PIN_PIR) m |= 1ULL << p; esp_sleep_enable_ext1_wakeup(m, ESP_EXT1_WAKEUP_ANY_HIGH); esp_deep_sleep_start(); }
  if (uint8_t m = pirMask()) { handle(m); uint32_t t = millis(); while (pirMask() && millis() - t < 8000) { delay(20); esp_task_wdt_reset(); } return; }
  if (nowSeconds() - bgAt > cfg.background_min * 60UL) { refreshBackground(); return; }
  for (int p : PIN_PIR) gpio_wakeup_enable((gpio_num_t)p, GPIO_INTR_HIGH_LEVEL); esp_sleep_enable_gpio_wakeup(); esp_sleep_enable_timer_wakeup(15000000ULL); esp_light_sleep_start();      // cameras stay warm, chip naps; timer feeds the watchdog
}
