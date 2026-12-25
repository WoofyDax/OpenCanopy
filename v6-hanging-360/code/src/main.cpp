// OpenCanopy v6: six ESP32-S3 camera boards that work as one camera trap with no blind spot.  Design: booklet, section "Firmware".
// Any motion sensor -> its board pulls the shared wire low -> all six wake -> the lead board (board 6, the one that looks down) reads the tilt sensor, asks who saw what and calls the order of
// exposure -> every board takes one photo and compares it with its own background -> the lead decides -> accepted: more photos, all collected onto the one card.  Rejected: one photo marked R.  Then everybody sleeps.
#include <Arduino.h>
#include <JPEGDEC.h>
#include <Preferences.h>
#include <SD_MMC.h>
#include <Update.h>
#include <Wire.h>
#include <driver/gpio.h>
#include <driver/uart.h>
#include <esp_sleep.h>
#include <esp_task_wdt.h>
#include <esp32s3/rtc.h>
#include "cam.h"
#include "oc_core.h"
#include "oc_link.h"
#include "pins.h"
using namespace oc;
SET_LOOP_TASK_STACK_SIZE(12 * 1024);                                                                       // the deepest path needs about 5 kB, the usual 8 kB would leave little for the card library

constexpr uint32_t ARENA = 4600 * 1024, INBOX = 1024 * 1024, CHUNK = 16384; constexpr int MAX_BLOBS = 80;
static int me = 0; static Config cfg; static JPEGDEC jpg; static uint8_t *arena, *bg, *thumb, *scratch, *inbox, *chunk;
struct Blob { uint32_t at, n; }; static Blob blob[MAX_BLOBS]; static int blobs = 0; static uint32_t used = 0;       // pictures waiting in this board's memory
static bool haveBg = false, bgNight = false, isDark = false, thumbNight = false, haveSetup = false; static float nightGain = 8; static uint16_t clipMs = 0; static uint8_t motion = 0;
static bool sdOk = false, clockOk = false, tiltOk = false; static Vec up{0, 0, 1}, level{0, 0, 0}; static uint8_t alive = 1 << LEAD; static EventGate gate; static int lastCam = 0; static inline bool lead() { return me == LEAD; } static uint32_t lastCheck = 0, lastPulse = 0;
#pragma pack(push, 1)
struct Status { uint8_t id, motion, flags; };                                                              // flags: 1 camera works, 2 dark, 4 has its settings, 8 memory ok
struct Go { uint8_t phases, phase[NODES], sets, night, clear, last, check, clip_s, clip_cam; uint16_t phase_ms; Vec up; };
struct Result { uint8_t verdict; float range_m, sharp, sway; uint16_t cells, clip_ms; uint8_t blobs; uint32_t size[MAX_BLOBS]; };
struct Want { uint8_t blob; uint32_t offset, length; };
#pragma pack(pop)
static uint32_t secs() { return esp_rtc_get_time_us() / 1000000ULL; }
static void light(uint8_t r, uint8_t g, uint8_t b) { neopixelWrite(PIN_RGB, r, g, b); }

// ------------------------------------------------------------ motion sensors
static bool checking = false; static uint8_t handled = 0, seen = 0, late = 0;                               // handled: signals already dealt with, they count again after going quiet.  seen: fired while this board was busy.  late: fired during a routine check, still to be answered
static uint8_t sensors() { uint8_t s = digitalRead(PIN_MOTION_A) | digitalRead(PIN_MOTION_B) << 1; seen |= s; return s; }

// ------------------------------------------------------------ the two talk wires
static Parser parser; static uint8_t txb[MAX_PAYLOAD + OVERHEAD], seqNo = 0;
static void linkBegin() {
  Serial1.setRxBufferSize(32768); Serial1.begin(4000000, SERIAL_8N1, lead() ? PIN_BUS_B : PIN_BUS_A, lead() ? PIN_BUS_A : -1); Serial1.setRxFIFOFull(48);      // empty the chip's 128-byte buffer early: at 2.5 us a byte the usual 120 leaves only 20 us before bytes are lost
  if (!lead()) pinMode(PIN_BUS_B, INPUT_PULLUP);
}
static void say(uint8_t dst, uint8_t type, const void* d = nullptr, uint16_t n = 0) { Serial1.write(txb, pack(txb, dst, type, seqNo, d, n)); }
static void voice(bool on) {                                                                                // the other boards let go of the answer wire when they are not speaking
  if (lead()) return;
  if (on) uart_set_pin(UART_NUM_1, PIN_BUS_B, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE); else { Serial1.flush(); gpio_reset_pin((gpio_num_t)PIN_BUS_B); pinMode(PIN_BUS_B, INPUT_PULLUP); }
}
static void answer(uint8_t type, const void* d = nullptr, uint16_t n = 0) { voice(true); say(0, type, d, n); voice(false); }
static uint8_t rxb[512]; static int rxn = 0, rxi = 0;                                                       // bytes are taken from the driver in lumps: one at a time would be slower than the wire
static bool hear(uint32_t ms) { uint32_t t = millis(); do { sensors(); while (true) { if (rxi == rxn) { int n = Serial1.available(); if (!n) break; rxn = Serial1.read(rxb, min<int>(n, sizeof rxb)); rxi = 0; if (rxn <= 0) { rxn = 0; break; } } if (parser.push(rxb[rxi++])) return true; } } while (millis() - t < ms); return false; }
static void drain() { rxi = rxn = 0; while (Serial1.available()) Serial1.read(rxb, sizeof rxb); }
static bool ask(uint8_t dst, uint8_t type, const void* d, uint16_t n, uint8_t reply, uint32_t ms, int tries = 3) {
  while (tries--) { drain(); ++seqNo; say(dst, type, d, n); uint32_t t = millis(); while (millis() - t < ms) if (hear(ms) && parser.packet().type == reply && parser.packet().seq == seqNo) return true; esp_task_wdt_reset(); } return false;
}

// ------------------------------------------------------------ taking and judging pictures (every board)
static uint8_t* into; static int smallW, smallH;
static int drawThumb(JPEGDRAW* d) {
  for (int y = 0; y < d->iHeight; ++y) { int Y = d->y + y; if (Y >= smallH) break; for (int x = 0; x < d->iWidthUsed; ++x) if (d->x + x < smallW) into[Y * smallW + d->x + x] = ((uint8_t*)d->pPixels)[y * d->iWidth + x]; } return 1;
}
static bool makeThumb(uint8_t* p, uint32_t n) {                                                              // a quarter-size grey copy; the smaller camera's is stretched to the same 512 x 384
  if (!jpg.openRAM(p, n, drawThumb)) return false; smallW = jpg.getWidth() / 4; smallH = jpg.getHeight() / 4; bool fits = smallW == TW && smallH == TH, ok = smallW > 1 && smallH > 1 && smallW * smallH <= (int)SCRATCH;
  into = fits ? thumb : scratch; jpg.setPixelType(EIGHT_BIT_GRAYSCALE); ok = ok && jpg.decode(0, 0, JPEG_SCALE_QUARTER); jpg.close(); if (ok && !fits) fit_picture(scratch, smallW, smallH, thumb); return ok;
}
static int brightness() { uint32_t s = 0, n = 0; for (int i = 0; i < TW * TH; i += 7, ++n) s += thumb[i]; return s / n; }
static bool keep(camera_fb_t* f) {
  if (!f) return false; bool ok = blobs < MAX_BLOBS && used + f->len <= ARENA; if (ok) { memcpy(arena + used, f->buf, f->len); blob[blobs++] = {used, (uint32_t)f->len}; used += f->len; } esp_camera_fb_return(f); return ok;
}
static void waitUntil(int64_t t) { sensors(); while (esp_timer_get_time() < t) if (t - esp_timer_get_time() > 3000) delay(1); }
static void lamp(bool on) { digitalWrite(PIN_LAMP, on && cfg.lamps); }
static void capture(const Go& g, int64_t t0) {
  if (g.clear) { blobs = 0; used = 0; clipMs = 0; } g.night ? cam_night(nightGain) : cam_day();
  for (int s = 0; s < g.sets; ++s) for (int p = 0; p < g.phases; ++p) if (g.phase[p] >> me & 1) {
    int64_t on = t0 + (s * g.phases + p) * g.phase_ms * 1000LL; waitUntil(on); if (g.night) { lamp(true); on = esp_timer_get_time() + cam_night_us(); }
    camera_fb_t* f = cam_frame_after(on, g.phase_ms + 500); if (!f) cam_fit(0); keep(f); lamp(false); esp_task_wdt_reset();       // at night the frame must start after the lamp has been on for one full exposure
  }
  if (g.clip_s && g.clip_cam == me && cam_small(true)) {
    if (g.night) lamp(true); uint32_t t = millis(), first = 0; int64_t next = esp_timer_get_time() + 300000;
    while (millis() - t < g.clip_s * 1000UL && blobs < MAX_BLOBS && used < ARENA - 200000) { if (!keep(cam_frame_after(next, 600))) break; if (!first) first = millis(); clipMs = millis() - first; next += 125000; esp_task_wdt_reset(); }
    lamp(false); cam_small(false);
  }
  if (g.last) cam_sleep();                                                                                  // nothing more to photograph: the image sensor is off while the pictures travel over the wires
}
static Result judge(bool night, bool check, Vec now_up) {
  Result r{}; Reading q{Verdict::OK, -1, 0, 0, 0, 0, 0, 0}; r.blobs = blobs; for (int i = 0; i < blobs; ++i) r.size[i] = blob[i].n;
  if (!blobs || !makeThumb(arena + blob[0].at, blob[0].n)) q.verdict = Verdict::NO_MOTION;
  else {
    thumbNight = night; if (haveBg && bgNight == night) { float t[3]; q = govern_steady(thumb, bg, camera_up(me, now_up), cfg, scratch, t); r.sway = sqrtf(t[0] * t[0] + t[1] * t[1] + t[2] * t[2]); } else if (check) q.verdict = Verdict::NO_MOTION;      // no matching background yet: keep a real trigger, ignore a routine check (dusk and dawn)
    if (night) nightGain = next_gain(nightGain, brightness());
  }
  r.verdict = (uint8_t)q.verdict; r.range_m = q.range_m; r.sharp = q.sharp; r.cells = q.cells; r.clip_ms = clipMs; return r;
}
static void useAsBackground() { if (blobs) { memcpy(bg, thumb, TW * TH); haveBg = true; bgNight = thumbNight; } }
static void lookAtLight() {                                                                                 // is it dark, and do photos of this view fit the buffer?
  cam_wake(); cam_day(); int mean = -1; int64_t t = esp_timer_get_time() + 700000;                          // after an event the camera is already in standby
  for (int i = 0; i < 4; ++i) { camera_fb_t* f = cam_frame_after(t, 1500); bool fits = cam_fit(f ? f->len : 0); if (f) { if ((fits || i == 3) && makeThumb(f->buf, f->len)) mean = brightness(); esp_camera_fb_return(f); } esp_task_wdt_reset(); if (fits) break; t = esp_timer_get_time() + 250000; }
  if (mean >= 0) isDark = cam_dark(mean); if (isDark) cam_night(nightGain);                                                // the next photo needs the lamp: have the settings ready before the camera goes to sleep
}
static void pullTrigger(uint32_t ms) { digitalWrite(PIN_TRIG, LOW); delay(ms); digitalWrite(PIN_TRIG, HIGH); }  // open drain: HIGH only lets go
enum Wake { BY_TIMER, BY_MOTION, BY_WIRE };
static Wake nap(uint32_t ms) {
  uint8_t s = sensors(); handled &= s; if ((s & ~handled) | late) { motion = (s & ~handled) | late; late = 0; handled = s; return BY_MOTION; }                      // it fired while this board was busy with something else
  auto arm = [](int p, bool on, gpio_int_type_t l) { if (on) gpio_wakeup_enable((gpio_num_t)p, l); else gpio_wakeup_disable((gpio_num_t)p); }; arm(PIN_TRIG, true, GPIO_INTR_LOW_LEVEL); arm(PIN_MOTION_A, !(s & 1), GPIO_INTR_HIGH_LEVEL); arm(PIN_MOTION_B, !(s & 2), GPIO_INTR_HIGH_LEVEL);
  esp_sleep_enable_gpio_wakeup(); esp_sleep_enable_timer_wakeup((s ? min<uint32_t>(ms, 1000) : ms) * 1000ULL); esp_light_sleep_start(); esp_task_wdt_reset();
  s = sensors(); handled &= s; motion = s & ~handled; handled = s; return motion ? BY_MOTION : digitalRead(PIN_TRIG) == LOW ? BY_WIRE : BY_TIMER;
}
static void settle() { if (checking) { late = seen; handled = 0; } else handled = sensors(); }                // something that moved during a routine check still deserves its own event
static void burn(uint32_t ms) { uint32_t t = millis(); while (millis() - t < ms) {} }                        // six busy processors are the load that keeps a power bank awake
static uint8_t flags() { return cam_ok | isDark << 1 | haveSetup << 2 | (arena && inbox) << 3; }

// ------------------------------------------------------------ the five other boards: wake, do as told, sleep
static bool polled = false;                                                                                 // has the lead board answered the call?
static void serve(uint32_t patience) {
  static Result res; static Go go; static uint32_t fwNext; static uint8_t pl[MAX_PAYLOAD]; uint32_t t = millis();
  while (millis() - t < patience) {
    esp_task_wdt_reset(); if (!hear(5)) continue;
    const Packet& p = parser.packet(); int64_t now = esp_timer_get_time(); t = millis(); patience = 4000; if (p.dst != me && p.dst != ALL) continue;      // any talk on the wire means the event is still going on
    seqNo = p.seq;
    if (p.type == POLL) { polled = true; Status s{(uint8_t)me, motion, flags()}; answer(STATE, &s, sizeof s); }
    else if (p.type == SETUP && p.len == sizeof(Config)) { memcpy(&cfg, p.data, sizeof cfg); haveSetup = true; cam_flip(cfg.camera_flip); }
    else if (p.type == GO && p.len == sizeof(Go)) { memcpy(&go, p.data, sizeof go); delay(1); drain(); parser = Parser(); checking = go.check;      // the order comes twice, in case one is damaged on the way: drop the copy
      capture(go, now); res = judge(go.night, go.check, go.up); t = millis(); }
    else if (p.type == ASK) answer(RESULT, &res, offsetof(Result, size) + 4 * res.blobs);
    else if (p.type == DATA_REQ && p.len == sizeof(Want)) {
      Want w; memcpy(&w, p.data, sizeof w); if (w.blob >= blobs || w.offset + w.length > blob[w.blob].n) continue; voice(true);
      for (uint32_t o = w.offset; o < w.offset + w.length; o += 1024) { uint32_t n = min<uint32_t>(1024, blob[w.blob].n - o); memcpy(pl, &o, 4); memcpy(pl + 4, arena + blob[w.blob].at + o, n); say(0, DATA, pl, n + 4); } voice(false);
    }
    else if (p.type == NAP && p.len == 4) { uint32_t ms; memcpy(&ms, p.data, 4); Serial1.flush(); gpio_wakeup_disable((gpio_num_t)PIN_TRIG); gpio_wakeup_disable((gpio_num_t)PIN_MOTION_A); gpio_wakeup_disable((gpio_num_t)PIN_MOTION_B); esp_sleep_enable_timer_wakeup(ms * 1000ULL); esp_light_sleep_start(); drain(); parser = Parser(); t = millis(); }   // its pictures will be fetched later: sleep until then
    else if (p.type == SLEEP) { if (p.len && (p.data[0] & 4)) checking = true; if (p.len && (p.data[0] & 1)) useAsBackground(); if (p.len && (p.data[0] & 2)) lookAtLight(); return; }
    else if (p.type == FW_BEGIN && p.len == 4) { uint32_t n; memcpy(&n, p.data, 4); fwNext = 0; answer(Update.begin(n) ? ACK : NAK); }
    else if (p.type == FW_DATA && p.len > 4) { uint32_t o; memcpy(&o, p.data, 4); uint32_t n = p.len - 4; bool ok = o < fwNext; if (o == fwNext) { ok = Update.write((uint8_t*)p.data + 4, n) == n; if (ok) fwNext += n; } answer(ok ? ACK : NAK); }
    else if (p.type == FW_END) { bool ok = Update.end(true); answer(ok ? ACK : NAK); if (ok) { delay(200); ESP.restart(); } }
  }
}
static void followerLoop() {
  Wake w = nap(10000); if (w == BY_TIMER) return;
  if (w == BY_MOTION) pullTrigger(12); else { delay(5); if (digitalRead(PIN_TRIG)) { burn(400); return; } }   // a 2 ms pulse only means: draw some current so the power bank stays on
  static int calls = 0; uint8_t mine = w == BY_MOTION ? motion : 0;
  drain(); checking = polled = false; seen = 0; cam_wake(); serve(600); cam_sleep(); motion = 0; settle();
  if (mine && !polled && ++calls < 8) late |= mine; else calls = 0;                                         // the lead was just finishing something else and did not hear the call: try again
}

// ------------------------------------------------------------ lead board: clock, tilt sensor and card
static uint8_t bcd(uint8_t v) { return v / 10 << 4 | v % 10; } static uint8_t dec(uint8_t v) { return (v >> 4) * 10 + (v & 15); }
static bool clockRead(Clock& k, float& temp) {
  Wire1.beginTransmission(0x68); Wire1.write(0); if (Wire1.endTransmission()) return false; if (Wire1.requestFrom(0x68, 19) != 19) return false; uint8_t r[19]; for (auto& x : r) x = Wire1.read();
  k = {2000 + dec(r[6]), dec(r[5] & 0x1F), dec(r[4]), dec(r[2] & 0x3F), dec(r[1]), dec(r[0] & 0x7F)}; temp = (int8_t)r[17] + (r[18] >> 6) * 0.25f;
  return valid(k) && !(r[15] & 0x80);                                                                       // bit 7 = the clock has stopped since it was last set
}
static bool clockWrite(const Clock& k) {
  Wire1.beginTransmission(0x68); Wire1.write(0); for (int v : {k.s, k.mi, k.h}) Wire1.write(bcd(v)); Wire1.write(1); for (int v : {k.d, k.mo, k.y - 2000}) Wire1.write(bcd(v)); if (Wire1.endTransmission()) return false;
  Wire1.beginTransmission(0x68); Wire1.write(0x0F); Wire1.write(0); return Wire1.endTransmission() == 0;
}
static uint32_t starts = 0;                                                                                 // without a clock: one made-up day per start, plus the time since power-on
static Clock now(float* t = nullptr) { Clock k = later({2025, 1, 1, 0, 0, 0}, starts % 3650 * 86400 + secs() % 86400), q; float c = 0; clockOk = clockRead(q, c); if (clockOk) k = q; if (t) *t = c; return k; }
static bool tiltReg(uint8_t r, uint8_t v) { Wire1.beginTransmission(0x1C); Wire1.write(r); Wire1.write(v); return Wire1.endTransmission() == 0; }
static bool tiltRead(Vec& v) {                                                                              // MMA8452Q: 2 g, high resolution, 100 readings a second; average 16 of them, then back to standby (2 uA)
  if (!tiltReg(0x2A, 0) || !tiltReg(0x0E, 0) || !tiltReg(0x2B, 0x02) || !tiltReg(0x2A, 0x1D)) return false; float s[3] = {}; int n = 0; delay(40);
  for (int i = 0; i < 16; ++i) { delay(11); Wire1.beginTransmission(0x1C); Wire1.write(1); if (Wire1.endTransmission(false) || Wire1.requestFrom(0x1C, 6) != 6) continue; for (float& q : s) { int hi = Wire1.read(), lo = Wire1.read(); q += (int16_t)(hi << 8 | lo); } ++n; }   // this chip forgets the register after a stop, so the reading follows without one
  tiltReg(0x2A, 0); if (!n) return false; float k = 1.0f / n / 16384; v = {s[0] * k, s[2] * k, -s[1] * k};    // the chip lies on the hub board, which stands upright facing camera 2: its X, Y, Z are the trap's x, down and y
  float g = v.x * v.x + v.y * v.y + v.z * v.z; return g > 0.5f && g < 1.6f;                                  // must feel about 1 g, otherwise the sensor is not telling the truth
}
static void readTilt() { Vec a; tiltOk = tiltRead(a); up = tiltOk ? body_up(a, level) : Vec{0, 0, cfg.upside_down ? -1.0f : 1.0f}; }
static void appendLine(const char* path, const char* s) { File f = SD_MMC.open(path, FILE_APPEND, true); if (f) { f.print(s); f.close(); } else sdOk = false; }
static uint32_t freeMb() { return (SD_MMC.totalBytes() - SD_MMC.usedBytes()) >> 20; }
static bool putAll(File& f, const uint8_t* d, uint32_t n) { for (uint32_t o = 0; o < n; o += CHUNK) { uint32_t m = min(CHUNK, n - o); memcpy(chunk, d + o, m); if (f.write(chunk, m) != m) return false; esp_task_wdt_reset(); } return true; }
static bool newCard = false;
static bool reconnect() { SD_MMC.end(); newCard = sdOk = SD_MMC.begin("/sdcard", true, false, 10000); return sdOk; }       // the card was swapped while the power was on
static bool store(const char* path, const uint8_t* d, uint32_t n, int k) {                                    // a photo, with a tag that makes it open the right way up
  File f = SD_MMC.open(path, FILE_WRITE, true); if (!f && reconnect()) f = SD_MMC.open(path, FILE_WRITE, true); if (!f) return sdOk = false; uint8_t e[2 + EXIF_LEN] = {0xFF, 0xD8}; exif_segment(e + 2, picture_turn(camera_up(k, up))); bool ok = f.write(e, sizeof e) == sizeof e && putAll(f, d + 2, n - 2); f.close(); if (!ok) { SD_MMC.remove(path); sdOk = false; } return ok;
}
static bool fetch(int k, int b, uint32_t n) {                                                                // one picture from another board's memory into the inbox
  if (n < 1000 || n > INBOX) return false; static Gather g; g.begin(inbox, n); Want w; w.blob = b; int idle = 0;
  while (idle < 6 && g.missing(w.offset, w.length, 16384)) {
    drain(); ++seqNo; say(k, DATA_REQ, &w, sizeof w); uint32_t left = (w.length + 1023) / 1024, t = millis(); bool any = false;
    while (left && millis() - t < 25) if (hear(25)) { const Packet& p = parser.packet(); if (p.type == DATA && p.seq == seqNo && g.add(p)) { any = true; --left; t = millis(); } }
    idle = any ? 0 : idle + 1; esp_task_wdt_reset();
  }
  return g.done();
}
static void updateAll(File& f) {                                                                             // firmware.bin on the card: the other boards first, the lead board last
  uint32_t n = f.size(); static uint8_t b[MAX_PAYLOAD]; String note = "firmware.bin:";
  for (int k = 0; k < NODES; ++k) {
    if (k == LEAD || !(alive >> k & 1)) continue; f.seek(0); bool ok = ask(k, FW_BEGIN, &n, 4, ACK, 6000, 1);
    for (uint32_t o = 0; ok && o < n; o += 1024) { uint32_t m = f.read(b + 4, min<uint32_t>(1024, n - o)); memcpy(b, &o, 4); ok = m && ask(k, FW_DATA, b, m + 4, ACK, 300, 5); }
    ok = ok && ask(k, FW_END, nullptr, 0, ACK, 3000, 1); note += " board" + String(k + 1) + (ok ? "=ok" : "=FAILED");
  }
  f.seek(0); bool ok = Update.begin(n) && Update.writeStream(f) == n && Update.end(true); f.close(); SD_MMC.rename("/firmware.bin", ok ? "/firmware.done" : "/firmware.bad");
  appendLine("/problems.txt", (note + (ok ? " lead=ok\n" : " lead=FAILED\n")).c_str()); if (ok) { delay(1500); ESP.restart(); }
}
static bool cardTest() {                                                                                     // write 16 kB and read it back
  for (uint32_t i = 0; i < CHUNK; ++i) chunk[i] = i * 7 + (i >> 8); File f = SD_MMC.open("/test.bin", FILE_WRITE, true); if (!f) return false; bool ok = f.write(chunk, CHUNK) == CHUNK; f.close(); memset(chunk, 0, CHUNK); f = SD_MMC.open("/test.bin"); if (!f) return false; ok = ok && f.read(chunk, CHUNK) == CHUNK; f.close();
  for (uint32_t i = 0; ok && i < CHUNK; ++i) ok = chunk[i] == (uint8_t)(i * 7 + (i >> 8)); SD_MMC.remove("/test.bin"); return ok;
}
static void readCard() {
  SD_MMC.setPins(PIN_SD_CLK, PIN_SD_CMD, PIN_SD_D0); for (int i = 0; i < 3 && !sdOk; ++i) { sdOk = SD_MMC.begin("/sdcard", true, false, i ? 10000 : 20000) && cardTest(); if (!sdOk) { SD_MMC.end(); delay(200); } } if (!sdOk) return;      // 20 MHz if the wires allow it, otherwise 10
  if (File f = SD_MMC.open("/config.txt")) { String s = f.readString(); f.close(); int bad = parse_config(s.c_str(), cfg); if (bad) appendLine("/problems.txt", ("config.txt: " + String(bad) + " line(s) ignored\n").c_str()); }
  if (SD_MMC.exists("/setlevel.txt")) { Vec a; Preferences q; bool ok = tiltRead(a); if (ok && unit(a).z > 0.8f && q.begin("oc")) { q.putBytes("level", &a, sizeof a); q.end(); level = a; SD_MMC.remove("/setlevel.txt"); } else appendLine("/problems.txt", ok ? "setlevel.txt: the camera is not hanging straight\n" : "setlevel.txt: no tilt sensor found\n"); }      // done once, hanging still
  if (File f = SD_MMC.open("/settime.txt")) { Clock k; String s = f.readStringUntil('\n'); f.close(); if (parse_clock(s.c_str(), k) && clockWrite(k)) SD_MMC.remove("/settime.txt"); else appendLine("/problems.txt", "settime.txt not understood; use 2027-05-14 18:30:00\n"); }
}

// ------------------------------------------------------------ lead board: running an event
static uint8_t pir[NODES]; static bool dark = false; static Result res[NODES];
static void rollCall(int tries) {                                                                            // who is awake, what did they sense, is it dark
  alive = 1 << LEAD; pir[LEAD] = motion; int votes = isDark, n = 1;
  for (int k = 0; k < NODES; ++k) {
    if (k == LEAD) continue; pir[k] = 0; if (!ask(k, POLL, nullptr, 0, STATE, 4, tries)) continue; Status s; memcpy(&s, parser.packet().data, sizeof s); alive |= 1 << k; pir[k] = s.motion; votes += s.flags >> 1 & 1; ++n;
    if (!(s.flags & 4)) { ++seqNo; say(k, SETUP, &cfg, sizeof cfg); Serial1.flush(); delay(2); }              // a board that restarted on its own gets its settings back
  }
  dark = votes * 2 > n;
}
static Go order(int first, int sets, bool clear) { Go g{}; g.phases = plan(first, dark, cfg.lamps_at_once, g.phase); g.sets = sets; g.night = dark; g.clear = clear; g.phase_ms = dark ? 300 : 250; g.up = up; return g; }
static uint8_t perform(const Go& g) {                                                                       // everybody takes the pictures, then reports
  ++seqNo; say(ALL, GO, &g, sizeof g); say(ALL, GO, &g, sizeof g); Serial1.flush(); capture(g, esp_timer_get_time()); res[LEAD] = judge(g.night, g.check, g.up); uint8_t ok = res[LEAD].blobs ? 1 << LEAD : 0;
  for (int k = 0; k < NODES; ++k) if (k != LEAD && (alive >> k & 1) && ask(k, ASK, nullptr, 0, RESULT, 600, 4 + 2 * g.clip_s)) { memset(&res[k], 0, sizeof(Result)); memcpy(&res[k], parser.packet().data, min<size_t>(parser.packet().len, sizeof(Result))); if (res[k].blobs && res[k].blobs <= MAX_BLOBS) ok |= 1 << k; }
  return ok;
}
static bool saveOne(int k, int b, const char* path) { return k != LEAD ? fetch(k, b, res[k].size[b]) && store(path, inbox, res[k].size[b], k) : b < blobs && store(path, arena + blob[b].at, blob[b].n, k); }
static void goodNight(uint8_t what) { ++seqNo; say(ALL, SLEEP, &what, 1); Serial1.flush(); if (what & 1) useAsBackground(); if (what & 2) lookAtLight(); cam_sleep(); motion = 0; settle(); }
static void saveClip(int k, int firstBlob, const Clock& t) {
  int n = res[k].blobs - firstBlob; if (n < 2) return; char p[80]; snprintf(p, sizeof p, "/%s/%04d%02d%02d/%02d%02d%02d_clip_C%d.avi", cfg.site, t.y, t.mo, t.d, t.h, t.mi, t.s, k + 1); File f = SD_MMC.open(p, FILE_WRITE, true); if (!f) return;
  uint8_t h[AVI_HEADER], e[16]; static uint8_t idx[16 * MAX_BLOBS]; uint32_t off = 4, mx = 0; int m = 0; float fps = res[k].clip_ms > 200 ? 1000.0f * (n - 1) / res[k].clip_ms : 8; avi_header(h, 1280, 720, fps, 0, 0, 0);     // the speed it was really filmed at
  f.write(h, AVI_HEADER);
  for (int i = firstBlob; i < res[k].blobs; ++i) {
    uint32_t L = res[k].size[i]; const uint8_t* d = arena + blob[i].at; if (k != LEAD) { if (!fetch(k, i, L)) continue; d = inbox; }
    avi_chunk_head(e, L); f.write(e, 8); if (!putAll(f, d, L)) break; if (L & 1) f.write((uint8_t)0); avi_index_entry(idx + 16 * m++, off, L); off += 8 + L + (L & 1); mx = max(mx, L);
  }
  memcpy(e, "idx1", 4); uint32_t z = m * 16; memcpy(e + 4, &z, 4); f.write(e, 8); f.write(idx, z); f.seek(0); avi_header(h, 1280, 720, fps, m, off - 4, mx); f.write(h, AVI_HEADER); f.close();
}
static void run(bool check) {                                                                                // a motion event uses the tilt from the last check, so the first photo is not kept waiting
  uint32_t t0 = millis(); checking = check; seen = 0; cam_wake(); rollCall(8); if (check) readTilt(); float temp; Clock t = now(&temp); uint16_t mask = 0; uint8_t trig = 0; for (int k = 0; k < NODES; ++k) { mask |= (pir[k] & 3) << (2 * k); if (pir[k]) trig |= 1 << k; }
  int first = pick_camera(pir, alive, lastCam); if (first >= 0) { check = checking = false; lastCam = first; } else first = lastCam; if (check) lastCheck = secs(); else if (!trig) { checking = true; goodNight(4); return; }                       // woken, but nobody sensed anything: a broken board may be holding the wake wire down
  static bool told = false; if (sdOk && !told && freeMb() < (uint32_t)cfg.min_free_mb) { told = true; appendLine("/problems.txt", "card is full, recording stopped\n"); }
  if (!sdOk || freeMb() < (uint32_t)cfg.min_free_mb || (!check && !gate.allow(secs(), t.h, cfg))) { goodNight(check ? 2 : 0); return; }
  Go one = order(first, 1, true); one.check = check; one.last = !check && cfg.burst == 1 && !cfg.clip_seconds; uint8_t got = perform(one); uint32_t shot = millis() - t0; Reading r[NODES]; for (int k = 0; k < NODES; ++k) r[k] = Reading{(Verdict)res[k].verdict, res[k].range_m, res[k].cells, 0, 0, 0, 0, res[k].sharp};
  int who = decide(r, got, trig, cfg); if (who < 0) { goodNight(0); return; }
  bool ok = accepted(r[who], who, trig, cfg); if (check && ok && (cfg.check_save == 0 || (cfg.check_save == 1 && !dark) || !haveBg || !gate.allow(secs(), t.h, cfg))) ok = false; int files = 0; char p[80];
  if (ok) {
    int sets = cfg.burst; if (sets > 1 || cfg.clip_seconds) { Go m = order(who, sets - 1, false); m.clip_s = cfg.clip_seconds; m.clip_cam = who; m.last = 1; got |= perform(m); }
    uint32_t ahead = 0, wake[NODES] = {}, t1 = millis(); int turn[NODES], n = 0; turn[n++] = LEAD; if (who != LEAD) turn[n++] = who; for (int k = 0; k < NODES; ++k) if (k != LEAD && k != who) turn[n++] = k;      // the camera that saw the animal is saved first
    for (int i = 0; i < n; ++i) { int k = turn[i]; if (k == LEAD || !(got >> k & 1)) continue; uint32_t ms = ahead / 500; if (ms > 800) { say(k, NAP, &ms, 4); wake[k] = t1 + ms + 60; } for (int b = 0; b < res[k].blobs; ++b) ahead += res[k].size[b]; } Serial1.flush();   // the wire carries at most 400 bytes a millisecond, so nobody is needed earlier than this
    for (int i = 0; i < n; ++i) {
      int k = turn[i]; if (!(got >> k & 1)) continue; if (!sdOk) break; while (wake[k] && (int32_t)(millis() - wake[k]) < 0) { delay(5); esp_task_wdt_reset(); }
      for (int b = 0; b < sets && b < res[k].blobs && sdOk; ++b) { image_path(p, sizeof p, cfg.site, t, k, b, true); files += saveOne(k, b, p); } if (cfg.clip_seconds && k == who) saveClip(who, sets, t);
      if (k != LEAD && !check) { uint8_t none = 0; ++seqNo; say(k, SLEEP, &none, 1); }                        // this board has done its part and may sleep again
    }
  } else if (!check && cfg.keep_rejected && res[who].blobs) { image_path(p, sizeof p, cfg.site, t, who, 0, false); files += saveOne(who, 0, p); }
  if (!check) readTilt(); if (sdOk && (!check || ok)) { char line[200]; log_line(line, sizeof line, t, check ? "CHECK" : "MOTION", mask, who, r[who], files, shot, millis() - t0, temp, up, res[who].sway); snprintf(p, sizeof p, "/%s/log.csv", cfg.site); if (!SD_MMC.exists(p)) appendLine(p, LOG_HEADER); appendLine(p, line); }
  static int changed = 0; static bool visited = false; if (!check && ok) visited = true;                     // something new in the view: an animal must not become part of the background.  If it is still there at the next check, it is a branch, and does.
  if (check) { changed = r[who].verdict == Verdict::OK && haveBg ? changed + 1 : 0; if (changed >= (visited ? 12 : 2)) changed = 0; visited = false; }                                             // but while the motion sensors keep reporting visits, wait for an hour before calling it a branch
  goodNight(!check ? 0 : changed ? 2 : 3);                                                                   // after a check the view becomes the new background, and every board looks how light it is
}
static void leaderLoop() {
  uint32_t pulse = cfg.keep_awake_s ? cfg.keep_awake_s : 10; Wake w = nap(min<uint32_t>(pulse, 10) * 1000); uint32_t n = secs();
  if ((!sdOk || newCard) && w == BY_TIMER && reconnect()) { SD_MMC.end(); ESP.restart(); }                    // no card, or it was swapped: look for one every 10 seconds, and start afresh with its settings when it is there
  if (w == BY_MOTION) { pullTrigger(12); run(false); }
  else if (w == BY_WIRE) { delay(5); if (!digitalRead(PIN_TRIG)) { uint32_t t = millis(); while (!digitalRead(PIN_TRIG) && millis() - t < 50) delay(1); static int held = 0; held = digitalRead(PIN_TRIG) ? 0 : held + 1; if (held == 30 && sdOk) appendLine("/problems.txt", "the wake wire is held low, one board or its cable is broken; the battery will not last\n"); run(false); if (n - lastCheck >= cfg.check_min * 60UL) run(true); } }
  else if (n - lastCheck >= cfg.check_min * 60UL) { pullTrigger(12); delay(3); run(true); }
  else if (cfg.keep_awake_s && n - lastPulse >= (uint32_t)cfg.keep_awake_s) { lastPulse = n; pullTrigger(2); burn(400); }
}

// ------------------------------------------------------------ start
static int boardNumber() {                                                                                  // 1 to 6, typed once into the serial monitor after flashing and remembered from then on
  Preferences q; q.begin("oc"); int n = q.getUChar("board", 0); if (q.getBytesLength("level") == sizeof level) q.getBytes("level", &level, sizeof level); starts = q.getUInt("starts", 0) + 1; q.putUInt("starts", starts); uint32_t t = millis();
  while (n < 1 || n > NODES || Serial.available() || millis() - t < 1500) {                                 // a new number can be typed in the first 1.5 s after a reset
    if (Serial.available()) { int c = Serial.read() - '0'; if (c >= 1 && c <= NODES) { n = c; q.putUChar("board", n); Serial.printf("This is now board %d\n", n); } }
    if (n < 1 || n > NODES) { light(20, 0, 20); if (millis() - t > 2000) { t = millis(); Serial.println("Which board is this? Type 1 to 6."); } } esp_task_wdt_reset(); delay(20);
  }
  q.end(); light(0, 0, 0); return n;
}
void setup() {
  digitalWrite(PIN_LAMP, LOW); pinMode(PIN_LAMP, OUTPUT); Serial.begin(115200); for (int p : {PIN_MOTION_A, PIN_MOTION_B}) pinMode(p, INPUT_PULLDOWN); digitalWrite(PIN_TRIG, HIGH); pinMode(PIN_TRIG, OUTPUT_OPEN_DRAIN | INPUT_PULLUP);
  esp_task_wdt_init(30, true); esp_task_wdt_add(nullptr); me = boardNumber() - 1; for (int p : {PIN_LAMP, PIN_TRIG, PIN_MOTION_A, PIN_MOTION_B, PIN_BUS_A, PIN_BUS_B}) gpio_sleep_sel_dis((gpio_num_t)p); if (lead()) for (int p : {PIN_SD_CLK, PIN_SD_CMD, PIN_SD_D0, PIN_SDA, PIN_SCL}) gpio_sleep_sel_dis((gpio_num_t)p);
  arena = (uint8_t*)ps_malloc(ARENA); inbox = (uint8_t*)ps_malloc(lead() ? INBOX : 1024); bg = (uint8_t*)ps_malloc(TW * TH); thumb = (uint8_t*)ps_malloc(TW * TH); scratch = (uint8_t*)ps_malloc(SCRATCH); chunk = (uint8_t*)heap_caps_malloc(CHUNK, MALLOC_CAP_DMA); bool mem = arena && inbox && bg && thumb && scratch && chunk;
  linkBegin(); if (lead()) { for (int p : {PIN_SD_CLK, PIN_SD_CMD, PIN_SD_D0}) pinMode(p, INPUT_PULLUP); Wire1.begin(PIN_SDA, PIN_SCL, 100000); readCard(); } haveSetup = lead(); cam_flip(cfg.camera_flip); bool cam = mem && cam_begin(); if (cam) lookAtLight();
  Serial.printf("OpenCanopy v6 board %d: camera=%s (%s) memory=%s\n", me + 1, cam ? "ok" : "MISSING", cam_name(), mem ? "ok" : "FAILED");
  if (!lead()) { for (int i = 0; i < 6; ++i) { cam ? light(0, 30, 0) : light(30, 15, 0); delay(150); light(0, 0, 0); delay(150); } drain(); serve(15000); cam_sleep(); return; }                                            // drain: questions from before this board was ready are too old to answer
  uint32_t t = millis(); do { pullTrigger(12); delay(300); rollCall(1); esp_task_wdt_reset(); } while (alive != (1 << NODES) - 1 && millis() - t < 8000);      // the others need a moment to start, or are asleep because only this board has restarted
  if (sdOk) if (File f = SD_MMC.open("/firmware.bin")) updateAll(f);
  readTilt(); float lean, to; tilt_of(up, lean, to); ++seqNo; say(ALL, SETUP, &cfg, sizeof cfg); Serial1.flush(); delay(5); float tc; Clock k = now(&tc); int cams = cam ? 0 : -1; for (int i = 0; i < NODES; ++i) cams += alive >> i & 1; char l[260];
  snprintf(l, sizeof l, "%04d-%02d-%02d %02d:%02d:%02d BOOT reason=%d boards=%02X cameras=%d/%d card=%s free=%luMB clock=%s temp=%.1fC dark=%d tilt=%s leaning %.1f degrees towards %.0f\n", k.y, k.mo, k.d, k.h, k.mi, k.s, esp_reset_reason(), alive, cams, NODES, sdOk ? "ok" : "MISSING", sdOk ? (unsigned long)freeMb() : 0UL, clockOk ? "ok" : "NOT SET", tc, dark, tiltOk ? "ok" : "MISSING", lean, to);
  Serial.print(l); if (sdOk) appendLine("/boot.txt", l); bool good = cams >= NODES - 1 && sdOk && clockOk && mem;
  for (int i = 0; i < (good ? 6 : 15); ++i) { good ? light(0, 200, 0) : !sdOk ? light(200, 0, 0) : !clockOk ? light(0, 0, 200) : light(180, 90, 0); delay(250); light(0, 0, 0); delay(250); esp_task_wdt_reset(); }   // green ok, red card, blue clock, amber camera
  run(true);
}
void loop() { esp_task_wdt_reset(); lead() ? leaderLoop() : followerLoop(); }
