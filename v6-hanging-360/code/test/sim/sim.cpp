// The pretend world.  Boards run as fibers; the one with the earliest clock always goes next, so nobody can hear something before it was said.
#ifdef _WIN32
#define NOMINMAX
#define NOGDI
#include <windows.h>
#undef INPUT
#undef FAR
#undef near
#endif
#include "fake.h"
#include <filesystem>
#include <fstream>
#include <random>
#include <sstream>
#ifdef _WIN32
typedef LPVOID Fiber; static Fiber hub; static void go(Fiber f) { SwitchToFiber(f); }
struct Start { void (*f)(void*); void* a; }; static void CALLBACK started(LPVOID p) { Start q = *(Start*)p; q.f(q.a); } static Fiber make(void (*fn)(void*), void* a) { return CreateFiber(4 << 20, started, new Start{fn, a}); }
#else
#include <ucontext.h>
typedef ucontext_t* Fiber; static Fiber hub = new ucontext_t, cur = hub; static void go(Fiber f) { Fiber c = cur; cur = f; swapcontext(c, f); }
static void (*startFn)(void*); static void* startArg; static void tramp() { startFn(startArg); }
static Fiber make(void (*fn)(void*), void* a) { Fiber u = new ucontext_t; getcontext(u); u->uc_stack.ss_sp = malloc(4 << 20); u->uc_stack.ss_size = 4 << 20; u->uc_link = hub; startFn = fn; startArg = a; makecontext(u, tramp, 0); return u; }
#endif
constexpr int N = 6, LEADB = 5; constexpr int64_t FAR = INT64_MAX / 4; int64_t DECODE_US = 130000, JUDGE_US = 560000;
#define DECL(k) namespace board_##k { void setup(); void loop(); void forget(); }
DECL(0) DECL(1) DECL(2) DECL(3) DECL(4) DECL(5)
static void (*SETUP[N])() = {board_0::setup, board_1::setup, board_2::setup, board_3::setup, board_4::setup, board_5::setup}; static void (*FORGET[N])() = {board_0::forget, board_1::forget, board_2::forget, board_3::forget, board_4::forget, board_5::forget}; static void (*LOOP[N])() = {board_0::loop, board_1::loop, board_2::loop, board_3::loop, board_4::loop, board_5::loop};
enum { TRIG = 21, LAMP = 47, MA = 1, MB = 14, WA = 42, WB = 41 };
struct Board {
  int id; int64_t clk = 0; Fiber f; bool dead = false, asleep = false, reboot = false, typed = false, noCam = false; int64_t slept = 0; bool wTrig = false, wA = false, wB = false; uint64_t timer = 0; int64_t feed = 0, wdt = 0;
  bool trig = false, lamp = false, driveB = false; int rx = -1, tx = -1; int64_t txNs = 0; std::deque<std::pair<int64_t, uint8_t>> in; bool a = false, b = false;
  int quality = 10; int64_t give = 0; bool sensor = false, manual = false, hd = false, flip = false; int64_t since = 0, last = -1; camera_fb_t fb; std::vector<int64_t> lampOn, lampOff; std::map<std::string, std::vector<uint8_t>> nvs; std::vector<uint8_t> fw; size_t fwSize = 0;
  double tSleep = 0, tCpu = 0, tSensor = 0, tLamp = 0; int64_t mark = 0;
}; Board* B; static Board S[N]; Console Serial; Uart Serial1; Chip ESP; Wire Wire1; Card SD_MMC; Updater Update;
struct Ev { int64_t t; int kind, x, y; int64_t z; }; static std::vector<Ev> evs; static size_t nextEv = 0;          // things that happen to the camera
static int64_t pullAt = FAR, backAt = FAR; static double detail = 1;                    // pull t1 t2: the card is out of its slot from t1 to t2.  detail x: pictures x times bigger than usual
static bool cardIn() { return B->clk < pullAt || B->clk >= backAt; }
static bool five = false, upside = false;                   // ov5640: the bigger camera instead of the OV2640.  upside: modules that deliver their pictures upside down
static bool night = false, noSd = false, noTilt = false, noClock = false; static double ber = 0, tiltv[3] = {0, 0, 1}; static int scene = 0; static int64_t sceneEnd = 0, stopAt = 60000000, baseTime = 0; static std::string root, bank; static std::mt19937 rng(7);
static long collisions = 0, badFrames = 0, overflow = 0, bytesOnWire = 0, maxLamps = 0, watchdog = 0; static double peakA = 0; static std::vector<std::string> trace;
static void account(Board& b) { double d = (b.clk - b.mark) / 1e6; b.mark = b.clk; if (d <= 0) return; (b.asleep ? b.tSleep : b.tCpu) += d; if (b.sensor) b.tSensor += d; if (b.lamp) b.tLamp += d; }
static void say(const char* f, ...) { char t[400]; va_list a; va_start(a, f); vsnprintf(t, sizeof t, f, a); va_end(a); char q[460]; snprintf(q, sizeof q, "%10.3f  ", (B ? B->clk : 0) / 1e6); trace.push_back(std::string(q) + t); }
static int64_t others() { int64_t m = nextEv < evs.size() ? evs[nextEv].t : FAR; for (auto& b : S) if (&b != B && !b.dead) m = std::min(m, b.clk); return m; }
static void yield() { while (B->clk > others()) { go(hub); } if (B->reboot) { B->reboot = false; throw Restart(); } if (B->wdt && B->clk - B->feed > B->wdt) { ++watchdog; say("board %d: WATCHDOG", B->id + 1); B->feed = B->clk; throw Restart(); } }
int64_t now_us() { return B->clk; } void spend(int64_t us) { B->clk += us; account(*B); yield(); } void delay(uint32_t ms) { spend(ms * 1000LL); }
static void wake(Board& b, int64_t t) { if (b.asleep && b.clk > t + 300) b.clk = std::max(b.slept, t) + 300; }
static int64_t stuckAt = FAR; static bool wireLow() { if (B && B->clk >= stuckAt) return true; for (auto& b : S) if (!b.dead && b.trig) return true; return false; }
void digitalWrite(int p, int v) { spend(1); if (p == TRIG) { B->trig = !v; if (!v) for (auto& b : S) if (&b != B && b.wTrig) wake(b, B->clk); } if (p == LAMP && B->lamp != !!v) { account(*B); B->lamp = v; (v ? B->lampOn : B->lampOff).push_back(B->clk); long n = 0, s = 0; for (auto& b : S) if (!b.dead) { n += b.lamp; s += b.sensor; } maxLamps = std::max(maxLamps, n); peakA = std::max(peakA, s * .25 + (N - s) * .065 + n * 3 / .85 / 5); } }
int digitalRead(int p) { spend(1); return p == TRIG ? !wireLow() : p == MA ? B->a : p == MB ? B->b : 1; } void pinMode(int, int) {} void neopixelWrite(uint8_t, uint8_t, uint8_t, uint8_t) {}
void* ps_malloc(size_t n) { static std::map<std::pair<int, size_t>, int> c; return calloc(1, n + 64); } void* heap_caps_malloc(size_t n, int) { return calloc(1, n + 64); }
int Console::available() { return !B->typed && B->nvs["board"].empty(); } int Console::read() { B->typed = true; return '1' + B->id; }
size_t Console::printf(const char* f, ...) { char t[500]; va_list a; va_start(a, f); int n = vsnprintf(t, sizeof t, f, a); va_end(a); if (n > 0 && t[n - 1] == '\n') t[n - 1] = 0; say("board %d says: %s", B->id + 1, t); return n; }
// ---- wires A and B at 4 million bits per second
void Uart::begin(uint32_t, int, int rx, int tx) { B->rx = rx; B->tx = tx; B->in.clear(); }
void uart_set_pin(int, int tx, int, int, int) { spend(4); B->tx = tx; if (tx == WB && B->id != LEADB) { for (auto& b : S) if (&b != B && !b.dead && b.driveB) { ++collisions; say("board %d and %d both drive wire B", b.id + 1, B->id + 1); } B->driveB = true; } }
void gpio_reset_pin(gpio_num_t p) { spend(3); if (p == WB) { B->driveB = false; if (B->tx == WB) B->tx = -1; } }
size_t Uart::write(const uint8_t* d, size_t n) { spend(3); B->txNs = std::max(B->txNs, B->clk * 1000); std::uniform_real_distribution<double> U(0, 1); for (size_t i = 0; i < n; ++i) { B->txNs += 2500; uint8_t v = d[i]; if (ber > 0 && U(rng) < ber * 8) v ^= 1 << (rng() & 7); for (auto& b : S) if (&b != B && !b.dead && b.rx == B->tx && B->tx >= 0) b.in.push_back({B->txNs / 1000, v}); } bytesOnWire += n; int64_t t = B->txNs / 1000 - 320; if (t > B->clk) spend(t - B->clk); return n; }
void Uart::flush() { int64_t t = B->txNs / 1000 + 3; if (t > B->clk) spend(t - B->clk); }
int Uart::available() { spend(2); size_t n = 0; for (auto& q : B->in) { if (q.first > B->clk) break; ++n; } if (n > 32768) { overflow += n - 32768; B->in.erase(B->in.begin(), B->in.begin() + (n - 32768)); n = 32768; } if (!n) { int64_t w = B->in.empty() ? 60 : std::min<int64_t>(60, B->in.front().first - B->clk + 1); spend(std::max<int64_t>(3, w)); } return (int)n; }
int Uart::read(uint8_t* d, size_t n) { spend(5 + n / 5); size_t i = 0; while (i < n && !B->in.empty() && B->in.front().first <= B->clk) { d[i++] = B->in.front().second; B->in.pop_front(); } return (int)i; }
// ---- sleep
void gpio_wakeup_enable(gpio_num_t p, gpio_int_type_t) { (p == TRIG ? B->wTrig : p == MA ? B->wA : B->wB) = true; } void gpio_wakeup_disable(gpio_num_t p) { (p == TRIG ? B->wTrig : p == MA ? B->wA : B->wB) = false; } void esp_sleep_enable_timer_wakeup(uint64_t us) { B->timer = us; }
void esp_light_sleep_start() { spend(200); if ((B->wTrig && wireLow()) || (B->wA && B->a) || (B->wB && B->b)) { spend(300); return; } B->slept = B->clk; B->asleep = true; B->clk += B->timer; int64_t s = B->slept; try { while (B->clk > others()) go(hub); } catch (...) { B->asleep = false; throw; } B->mark = s; account(*B); B->asleep = false; auto& q = B->in; int64_t e = B->clk; q.erase(std::remove_if(q.begin(), q.end(), [&](auto& v) { return v.first > s && v.first <= e; }), q.end()); spend(300); }
void esp_task_wdt_init(int s, bool) { B->wdt = s * 1000000LL; B->feed = B->clk; } void esp_task_wdt_add(void*) {} void esp_task_wdt_reset() { B->feed = B->clk; spend(1); } uint64_t esp_rtc_get_time_us() { spend(1); return now_us(); }
// ---- clock chip and tilt sensor
static uint8_t clockReg[19], tiltReg_[64]; static int reg = 0; static uint8_t bcd(int v) { return v / 10 << 4 | v % 10; }
int Wire::endTransmission(bool stop) { spend(100 + 100 * tx.size()); if (B->id != LEADB) return 2; if (adr == 0x68) { if (noClock) return 2; if (!tx.empty()) reg = tx[0]; for (size_t i = 1; i < tx.size(); ++i) clockReg[(reg + i - 1) % 19] = tx[i]; if (tx.size() > 4) baseTime = 0; return 0; } if (adr == 0x1C) { if (noTilt) return 2; if (!tx.empty()) reg = tx[0]; bool on = tiltReg_[0x2A] & 1; for (size_t i = 1; i < tx.size(); ++i) if (!on || reg == 0x2A) tiltReg_[(reg + i - 1) & 63] = tx[i]; if (stop) reg = 0; return 0; } return 2; }
int Wire::requestFrom(int a, int n) { spend(100 + 100 * n); rx.clear(); if (a == 0x68) { time_t t = 1810000000 + B->clk / 1000000; std::tm q = *gmtime(&t); clockReg[0] = bcd(q.tm_sec); clockReg[1] = bcd(q.tm_min); clockReg[2] = bcd(q.tm_hour); clockReg[4] = bcd(q.tm_mday); clockReg[5] = bcd(q.tm_mon + 1); clockReg[6] = bcd(q.tm_year % 100); clockReg[17] = 26; clockReg[18] = 0x40; for (int i = 0; i < n; ++i) rx.push_back(clockReg[(reg + i) % 19]); return n; }
  // the chip lies on the upright hub board, facing camera 2: its x, y, z are the trap's x, down and y.  12 bits, high byte first; settings can only be changed in standby, and the register is forgotten after a stop
  if (a == 0x1C && !noTilt) { std::normal_distribution<double> G(0, 2); const double c[3] = {tiltv[0], -tiltv[2], tiltv[1]}; for (int i = 0; i < 3; ++i) { int v = tiltReg_[0x2A] & 1 ? (int)std::lround(c[i] * 1024 + G(rng)) * 16 : 0; tiltReg_[1 + 2 * i] = v >> 8 & 255; tiltReg_[2 + 2 * i] = v & 255; } for (int i = 0; i < n; ++i) rx.push_back(tiltReg_[(reg + i) & 63]); reg = 0; return n; } return 0; }
// ---- memory card = a folder
static std::string at(const char* p) { return root + p; } bool Card::begin(const char*, bool, bool, int) { spend(80000); if (mounted) return true; mounted = !noSd && cardIn(); since = B->clk; return mounted; }
static bool good() { if (SD_MMC.mounted && (B->clk < pullAt || SD_MMC.since >= backAt)) return true; spend(100000); return false; }      // a card that was pulled out answers again only after a new begin()
File Card::open(const char* p, const char* m, bool make) { if (!good()) return File(at(p), nullptr); if (*m == 'w') say("card: %s", p); spend(*m == 'r' ? 4000 : 14000); std::string f = at(p); if (make) std::filesystem::create_directories(std::filesystem::path(f).parent_path()); return File(f, fopen(f.c_str(), *m == 'r' ? "rb" : *m == 'w' ? "w+b" : "ab")); }
bool Card::exists(const char* p) { if (!good()) return false; spend(3000); return std::filesystem::exists(at(p)); } bool Card::remove(const char* p) { spend(8000); return std::filesystem::remove(at(p)); } bool Card::rename(const char* a, const char* b) { std::filesystem::rename(at(a), at(b)); return true; }
size_t File::write(const uint8_t* d, size_t n) { spend(400 + (int64_t)(n / 1.4)); return fwrite(d, 1, n, f); } int File::read(uint8_t* d, size_t n) { spend(200 + n / 2); return (int)fread(d, 1, n, f); } size_t File::size() { return std::filesystem::file_size(path); }
String File::readString() { std::string s; int c; while ((c = fgetc(f)) != EOF) s += (char)c; return s; } String File::readStringUntil(char e) { std::string s; int c; while ((c = fgetc(f)) != EOF && c != e) s += (char)c; return s; }
uint8_t Preferences::getUChar(const char* k, uint8_t d) { auto& v = B->nvs[k]; return v.empty() ? d : v[0]; } void Preferences::putUChar(const char* k, uint8_t v) { B->nvs[k] = {v}; } size_t Preferences::getBytesLength(const char* k) { return B->nvs[k].size(); } size_t Preferences::getBytes(const char* k, void* d, size_t n) { auto& v = B->nvs[k]; memcpy(d, v.data(), min(n, v.size())); return v.size(); } void Preferences::putBytes(const char* k, const void* d, size_t n) { B->nvs[k].assign((const uint8_t*)d, (const uint8_t*)d + n); }
bool Updater::begin(size_t n) { spend(500000); B->fw.clear(); B->fwSize = n; return true; } size_t Updater::write(uint8_t* d, size_t n) { spend(3000); B->fw.insert(B->fw.end(), d, d + n); return n; } size_t Updater::writeStream(File& f) { std::vector<uint8_t> v(f.size()); size_t n = f.read(v.data(), v.size()); return write(v.data(), n); } bool Updater::end(bool) { std::ofstream(root + "/flashed_" + std::to_string(B->id + 1) + ".bin", std::ios::binary).write((char*)B->fw.data(), B->fw.size()); say("board %d: new program, %zu bytes", B->id + 1, B->fw.size()); return B->fw.size() == B->fwSize; }
// ---- camera: free-running at 8.3 pictures a second (OV5640: 10, and 15 when small); a picture is only bright at night if this board's lamp was on from one exposure before its start until its end
static std::vector<uint8_t>& picture(int cam, const char* light, int sc, bool small, bool turned) { static std::map<std::string, std::vector<uint8_t>> m; char n[80]; snprintf(n, sizeof n, "/C%d_%s_%d%s%s.jpg", cam + 1, light, sc, small ? "_hd" : five ? "" : "_s", turned && !small ? "_r" : ""); auto& v = m[n]; if (v.empty()) { std::ifstream f(bank + n, std::ios::binary); v.assign(std::istreambuf_iterator<char>(f), {}); if (v.empty()) { printf("missing picture %s\n", n); exit(3); } } return v; }
static sensor_t SEN; static int setReg(sensor_t*, int r, int, int v) { spend(400); if (r == (five ? 0x3008 : 0x109)) { account(*B); bool on = five ? v == 0x02 : !(v & 0x10); if (on && !B->sensor) { B->since = B->clk; B->last = -1; } B->sensor = on; } return 0; }
static int getReg(sensor_t*, int r, int) { spend(400); return r == 0x100 ? (night ? 0x7F : 0x08) : r == 0x350A ? (night ? 0 : 0) : r == 0x350B ? (night ? 0xF8 : 0x20) : r == 0x56A1 ? (night ? 9 : 112) : 0; } template <int F> static int setF(sensor_t*, int v) { spend(800); if (F == 0) B->manual = !v; if (F == 3) B->quality = v; if (F == 4) B->flip = v; if (F == 1) { B->hd = v == FRAMESIZE_HD; B->since = B->clk; B->last = -1; } return 0; }
int esp_camera_init(camera_config_t*) { spend(700000); if (B->noCam) return 1; account(*B); B->sensor = true; B->since = B->clk; B->last = -1; SEN.id.PID = five ? OV5640_PID : OV2640_PID; SEN.set_reg = setReg; SEN.get_reg = getReg; SEN.set_exposure_ctrl = setF<0>; SEN.set_framesize = setF<1>; SEN.set_quality = setF<3>; SEN.set_gain_ctrl = SEN.set_aec_value = SEN.set_agc_gain = SEN.set_whitebal = SEN.set_hmirror = setF<2>; SEN.set_vflip = setF<4>; return ESP_OK; } int esp_camera_deinit() { account(*B); B->sensor = false; return 0; } sensor_t* esp_camera_sensor_get() { return &SEN; }
static long tooBig = 0; static camera_fb_t* grab();
camera_fb_t* esp_camera_fb_get() { B->give = B->clk + 4000000; return grab(); }
static camera_fb_t* grab() {
  if (!B->sensor) { spend(4000000); return nullptr; } int64_t P = !five ? 120000 : B->hd ? 66000 : 100000, t0 = B->since + 160000, k = (B->clk - t0) / P - 1; if (B->clk < t0) k = -1; k = std::max(k, B->last + 1); int64_t s = t0 + k * P, e = s + P; if (e > B->clk) spend(e - B->clk); B->last = k; spend(150);
  bool lit = false; for (size_t i = 0; i < B->lampOn.size(); ++i) { int64_t a = B->lampOn[i], z = i < B->lampOff.size() ? B->lampOff[i] : FAR; lit |= a <= s - (five ? 56000 : 40000) && z >= e; } bool dark = night && !lit; auto& v = picture(B->id, dark ? "black" : night ? "night" : "day", dark ? 0 : s < sceneEnd ? scene : 0, B->hd, upside != B->flip); badFrames += 0; if (v.size() * detail * 10 / B->quality > (five ? 629145 : 384000)) { ++tooBig; if (B->clk < B->give) return grab(); spend(1); return nullptr; }      // too big for the driver's buffer: the picture is dropped, and after 4 seconds the driver gives up
  B->fb = {v.data(), v.size(), {(long)(s / 1000000), (long)(s % 1000000)}}; return &B->fb;
}
void esp_camera_fb_return(camera_fb_t*) { spend(5); }
// ---- one board, for ever
static void life(void* a) { Board& b = *(Board*)a; while (true) { try { SETUP[b.id](); while (true) LOOP[b.id](); } catch (Restart&) { say("board %d restarts", b.id + 1); FORGET[b.id](); if (b.id == LEADB) SD_MMC.mounted = false; account(b); b.trig = b.lamp = b.driveB = false; b.sensor = false; b.asleep = false; b.in.clear(); b.wdt = 0; b.clk += 350000; b.mark = b.clk; } } }
int main(int argc, char** argv) {
  bank = argv[1]; root = argv[2]; std::ifstream sc(argv[3]); std::string line; std::vector<int> late;
  for (int i = 0; i < N; ++i) { S[i].id = i; S[i].clk = S[i].mark = 1000 * (i * 7 % 5) + 1; }
  while (std::getline(sc, line)) { std::istringstream s(line); std::string w; double t = 0; int x = 0, y = 0, z = 0; double d = 0; s >> w; if (w == "night") night = true; else if (w == "ber") s >> ber; else if (w == "tilt") s >> tiltv[0] >> tiltv[1] >> tiltv[2]; else if (w == "nosd") noSd = true; else if (w == "ov5640") five = true; else if (w == "stuck") { s >> t; stuckAt = (int64_t)(t * 1e6); } else if (w == "upside") upside = true; else if (w == "pull") { double q; s >> t >> q; pullAt = (int64_t)(t * 1e6); backAt = (int64_t)(q * 1e6); } else if (w == "detail") s >> detail; else if (w == "notilt") noTilt = true; else if (w == "noclock") noClock = true; else if (w == "absent") { s >> x; S[x - 1].dead = true; } else if (w == "nocam") { s >> x; S[x - 1].noCam = true; } else if (w == "end") { s >> t; stopAt = (int64_t)(t * 1e6); }
    else if (w == "event") { s >> t >> x >> y >> z >> d; int64_t T = (int64_t)(t * 1e6); evs.push_back({T, 0, x - 1, y, 0}); evs.push_back({T, 1, z, 0, T + (int64_t)(d * 1e6)}); evs.push_back({T + 2000000, 2, x - 1, y, 0}); } else if (w == "kill") { s >> t >> x; evs.push_back({(int64_t)(t * 1e6), 3, x - 1, 0, 0}); } else if (w == "reboot") { s >> t >> x; evs.push_back({(int64_t)(t * 1e6), 4, x - 1, 0, 0}); } }
  std::stable_sort(evs.begin(), evs.end(), [](const Ev& a, const Ev& b) { return a.t < b.t; });
#ifdef _WIN32
  hub = ConvertThreadToFiber(nullptr);
#endif
  for (auto& b : S) b.f = make(life, &b);
  while (true) {
    Board* m = nullptr; for (auto& b : S) if (!b.dead && (!m || b.clk < m->clk)) m = &b; int64_t t = nextEv < evs.size() ? evs[nextEv].t : FAR; if (!m || std::min(t, m->clk) > stopAt) break;
    if (t <= m->clk) { const Ev& e = evs[nextEv++]; Board& b = S[e.x < N && e.x >= 0 ? e.x : 0]; if (e.kind == 0) { (e.y ? b.b : b.a) = true; if (e.y ? b.wB : b.wA) wake(b, t); char q[120]; snprintf(q, sizeof q, "%10.3f  motion sensor %c of board %d fires", t / 1e6, e.y ? 'B' : 'A', e.x + 1); trace.push_back(q); } else if (e.kind == 1) { scene = e.x; sceneEnd = e.z; } else if (e.kind == 2) (e.y ? b.b : b.a) = false; else if (e.kind == 3) { b.dead = true; b.trig = b.driveB = b.lamp = false; char q[80]; snprintf(q, sizeof q, "%10.3f  board %d dies", t / 1e6, e.x + 1); trace.push_back(q); } else { b.reboot = true; if (b.asleep) b.clk = t; } continue; }
    B = m; go(m->f); B = nullptr;
  }
  for (auto& b : S) { char q[160]; snprintf(q, sizeof q, "%10.3f  end: board %d %s, asleep %.1f s, working %.1f s, image sensor on %.1f s, lamp on %.2f s", b.clk / 1e6, b.id + 1, b.dead ? "dead" : b.asleep ? "asleep" : "awake", b.tSleep, b.tCpu, b.tSensor, b.tLamp); trace.push_back(q); }
  { std::ofstream o(root + "/sim_trace.txt"); for (auto& s : trace) o << s << "\n"; } double T = stopAt / 1e6; printf("{\"seconds\":%.1f,\"collisions\":%ld,\"overflow\":%ld,\"max_lamps\":%ld,\"peak_A\":%.2f,\"watchdog\":%ld,\"wire_bytes\":%ld,\"too_big\":%ld,\"boards\":[", T, collisions, overflow, maxLamps, peakA, watchdog, bytesOnWire, tooBig);
  for (int i = 0; i < N; ++i) { Board& b = S[i]; printf("%s{\"sleep\":%.2f,\"cpu\":%.2f,\"sensor\":%.2f,\"lamp\":%.2f}", i ? "," : "", b.tSleep, b.tCpu, b.tSensor, b.tLamp); } printf("]}\n"); fflush(stdout); _Exit(0);
}
