// PC tests for the decision logic.   build: python -m ziglang c++ -std=c++17 -O2 -Ilib/core test/test_core.cpp lib/core/oc_core.cpp -o test/test_core
#include "oc_core.h"
#include <cmath>
#include <cstdio>
#include <cstring>
#include <random>
#include <string>
#include <vector>
using namespace oc;
static int pass = 0, fail = 0; static const char* group = "";
#define CHECK(x) do { if (x) ++pass; else { ++fail; printf("  FAIL [%s] line %d: %s\n", group, __LINE__, #x); } } while (0)
static std::mt19937 rng(20261222);
static float U(float a, float b) { return std::uniform_real_distribution<float>(a, b)(rng); }

// ---- synthetic scene: textured ground, an animal-sized textured box standing on it, sensor noise, moving leaves, day or IR-lit night
struct Scene { float h, d, tall, wide, az, contrast, noise; bool night; bool animal; int leaves; float gain; bool blur; float tilt; };
static float tex(int x, int y, unsigned s) { unsigned n = x * 374761393u + y * 668265263u + s * 2246822519u; n = (n ^ (n >> 13)) * 1274126177u; return ((n ^ (n >> 16)) & 1023) / 1023.0f; }
static void render(const Scene& q, uint8_t* o, bool withAnimal, unsigned) {
  std::normal_distribution<float> N(0, q.noise); const float fv = (TH / 2) / std::tan(HALF_V_DEG * 0.0174533f), fh = (TW / 2) / std::tan(HALF_H_DEG * 0.0174533f);
  float shift = fv * std::tan(q.tilt * 0.0174533f);                       // camera not quite level
  float foot = TH / 2 + shift + q.h * fv / q.d, top = foot - q.tall * fv / q.d, cx = TW / 2 + fh * std::tan(q.az * 0.0174533f), hw = q.wide * 0.5f * fh / q.d;
  auto lit = [&](float d) { return q.night ? std::min(1.0f, 4.0f / (d * d)) : 1.0f; };   // IR falls with distance squared; exposure set for 2 m
  std::vector<float> f(TW * TH);
  for (int y = 0; y < TH; ++y) for (int x = 0; x < TW; ++x) {
    float dy = y - TH / 2 - shift, d = dy > 0.5f ? q.h * fv / dy : 60.0f, base = q.night ? 12.0f : 55.0f, refl = 70.0f + 60.0f * tex(x / 3, y / 3, 7);
    float v = base + refl * lit(d) * (q.night ? 1.0f : 0.8f);
    if (withAnimal && y <= foot && y >= top && std::fabs(x - cx) <= hw) { bool leg = y > foot - 0.35f * (foot - top); float u = (x - cx) / hw; if (!leg || std::fabs(std::fabs(u) - 0.75f) < 0.16f) v = base * 0.6f + (100 + q.contrast + 45 * tex(x / 2, y / 2, 99)) * lit(q.d); }
    f[y * TW + x] = v * q.gain; }
  for (int k = 0; k < q.leaves; ++k) { int lx = rng() % (TW - 8), ly = rng() % (TH - 8), r = 2 + rng() % 3; for (int j = 0; j < r; ++j) for (int i = 0; i < r; ++i) f[(ly + j) * TW + lx + i] += 45; }
  if (q.blur) { std::vector<float> g = f; for (int p = 0; p < 3; ++p) { for (int y = 4; y < TH - 4; ++y) for (int x = 4; x < TW - 4; ++x) { float s = 0; for (int j = -4; j <= 4; ++j) s += f[y * TW + x + j]; g[y * TW + x] = s / 9; } f = g; } }
  for (int i = 0; i < TW * TH; ++i) { float v = f[i] + N(rng); o[i] = v < 0 ? 0 : v > 255 ? 255 : (uint8_t)v; }
}
int main(int argc, char** argv) {
  { group = "config"; Config c; int bad = parse_config("# comment\nsite=RIVER-01\r\nmount_height_m = 0.8\nmin_range_m=0.7\nmax_range_m=4.5 # metres\nburst=5\nlamps=0\n\nquiet_from=9\nquiet_to=16\n", c);
    CHECK(bad == 0); CHECK(!strcmp(c.site, "RIVER-01")); CHECK(std::fabs(c.mount_height_m - 0.8f) < 1e-6); CHECK(c.burst == 5); CHECK(c.lamps == 0); CHECK(c.quiet_from == 9);
    if (argc > 2) { FILE* f = fopen("sd_card/config.txt", "rb"); CHECK(f != nullptr); if (f) { std::string t(8192, 0); t.resize(fread(&t[0], 1, t.size(), f)); fclose(f); Config k; CHECK(parse_config(t.c_str(), k) == 0); CHECK(k.max_events_per_hour == 30 && k.lamp_lead_ms == 60 && k.burst == 3); } }
    Config d; CHECK(parse_config("burst=99\nnonsense\nsite=a/../b\nburst=2.5\nburst=\nburst=4x\n", d) == 6); CHECK(d.burst == 3); CHECK(!strcmp(d.site, "SITE01"));
    Config e; CHECK(parse_config("min_range_m=5\nmax_range_m=2", e) == 1); CHECK(e.min_range_m == 0.6f && e.max_range_m == 5.0f);
    Config f; std::string longline(5000, 'x'); CHECK(parse_config(longline.c_str(), f) == 1); CHECK(parse_config("", f) == 0); }
  { group = "geometry"; for (float h : {0.3f, 0.592f, 1.13f}) for (float d = 0.6f; d < 9; d += 0.37f) CHECK(std::fabs(row_to_range(range_to_row(d, h), h) - d) < 0.02f * d); CHECK(row_to_range(96, 0.6f) < 0); CHECK(row_to_range(10, 0.6f) < 0); }
  { group = "sweep plan"; for (int f = 0; f < 6; ++f) { Step s[3]; CHECK(plan_sweep(f, s) == 3); int seen = 0; CHECK(s[0].cam_a == f || s[0].cam_b == f); for (auto& q : s) { CHECK(q.cam_a % 2 == 0); CHECK(q.cam_b % 2 == 1); CHECK((q.cam_a + 3) % 6 == q.cam_b); CHECK(q.cam_a % 3 == q.lamp_pair); seen |= 1 << q.cam_a | 1 << q.cam_b; } CHECK(seen == 63); } }
  { group = "sector choice"; for (int s = 0; s < 6; ++s) CHECK(pick_sector(1 << s, -1) == s); CHECK(pick_sector(0, 3) == -1); CHECK(pick_sector(0b000111, -1) == 1); CHECK(pick_sector(0b100011, -1) == 0); CHECK(pick_sector(63, 4) == 4); CHECK(pick_sector(63, -1) == 0); for (int m = 1; m < 64; ++m) { int p = pick_sector(m, 2); CHECK(p >= 0 && p < 6 && (m >> p & 1)); } }
  { group = "event gate"; Config c; c.cooldown_s = 10; c.max_events_per_hour = 5; EventGate g; CHECK(g.allow(0, 12, c)); CHECK(!g.allow(9, 12, c)); CHECK(g.allow(10, 12, c)); CHECK(g.allow(20, 12, c)); CHECK(g.allow(30, 12, c)); CHECK(g.allow(40, 12, c)); CHECK(!g.allow(50, 12, c)); CHECK(!g.allow(3599, 12, c)); CHECK(g.allow(3600, 13, c));
    Config q; q.quiet_from = 22; q.quiet_to = 5; EventGate h; CHECK(!h.allow(0, 23, q)); CHECK(!h.allow(0, 2, q)); CHECK(h.allow(0, 5, q)); q.quiet_from = 9; q.quiet_to = 16; EventGate i; CHECK(!i.allow(0, 9, q)); CHECK(i.allow(0, 16, q));
    Config m; m.cooldown_s = 0; m.max_events_per_hour = 120; EventGate j; int n = 0; for (uint32_t t = 0; t < 7200; ++t) n += j.allow(t, 1, m); CHECK(n == 240); }
  { group = "clock and names"; Clock k; CHECK(parse_clock("2027-05-14 18:30:00", k) && k.h == 18); CHECK(!parse_clock("2027-02-29 10:00:00", k)); CHECK(parse_clock("2028-02-29 10:00:00", k)); CHECK(!parse_clock("2027-13-01 10:00:00", k)); CHECK(!parse_clock("garbage", k));
    parse_clock("2027-05-14 18:30:05", k); char b[128]; image_path(b, sizeof b, "SITE01", k, 2, 1, true); CHECK(!strcmp(b, "/SITE01/20270514/183005_S2_B1_A.jpg")); Reading r{Verdict::OK, 2.41f, 40, 0, 0, 5, 5, 11.2f}; int n = log_line(b, sizeof b, k, 5, 2, r, 18, 210, 4100, 31.5f); CHECK(n > 0 && n < 128); int commas = 0; for (char* p = b; *p; ++p) commas += *p == ','; int hc = 0; for (const char* p = LOG_HEADER; *p; ++p) hc += *p == ','; CHECK(commas == hc); }
  { group = "video container"; uint8_t h[AVI_HEADER]; CHECK(avi_header(h, 1280, 720, 4.0f, 0, 0, 0) == AVI_HEADER); CHECK(!memcmp(h, "RIFF", 4) && !memcmp(h + AVI_HEADER - 4, "movi", 4));
    if (argc > 2) { std::vector<std::vector<uint8_t>> fr; for (int i = 1; i <= 8; ++i) { std::string p = std::string(argv[2]) + "/f" + std::to_string(i) + ".jpg"; FILE* f = fopen(p.c_str(), "rb"); if (!f) break; std::vector<uint8_t> v(1 << 20); v.resize(fread(v.data(), 1, v.size(), f)); fclose(f); fr.push_back(v); } CHECK(fr.size() == 8);
      FILE* o = fopen((std::string(argv[2]) + "/out.avi").c_str(), "wb"); fwrite(h, 1, AVI_HEADER, o); std::vector<uint8_t> idx; uint32_t off = 4, mx = 0; uint8_t t[16]; for (auto& v : fr) { avi_chunk_head(t, v.size()); fwrite(t, 1, 8, o); fwrite(v.data(), 1, v.size(), o); if (v.size() & 1) fputc(0, o); avi_index_entry(t, off, v.size()); idx.insert(idx.end(), t, t + 16); off += 8 + v.size() + (v.size() & 1); if (v.size() > mx) mx = v.size(); }
      memcpy(t, "idx1", 4); uint32_t L = idx.size(); memcpy(t + 4, &L, 4); fwrite(t, 1, 8, o); fwrite(idx.data(), 1, idx.size(), o); avi_header(h, 1280, 720, 4.0f, fr.size(), off - 4, mx); fseek(o, 0, SEEK_SET); fwrite(h, 1, AVI_HEADER, o); fclose(o); } }
  // ---- governor: fixed cases
  static uint8_t A[TW * TH], B[TW * TH];
  { group = "governor fixed cases"; Config c; float h = 0.592f; Scene s{h, 2.0f, 0.35f, 0.6f, 0, 40, 3, false, true, 0, 1, false, 0};
    render(s, B, false, 1); render(s, A, true, 1); Reading r = govern(A, B, h, c); CHECK(r.verdict == Verdict::OK); CHECK(std::fabs(r.range_m - 2.0f) < 0.15f);
    render(s, A, false, 1); CHECK(govern(A, B, h, c).verdict == Verdict::NO_MOTION);
    s.gain = 1.35f; render(s, A, false, 1); CHECK(govern(A, B, h, c).verdict == Verdict::NO_MOTION); s.gain = 1; s.d = 8.5f; s.tall = 0.9f; s.wide = 1.2f; render(s, A, true, 1); CHECK(govern(A, B, h, c).verdict == Verdict::TOO_FAR);
    s.d = 0.35f; s.tall = 0.8f; s.wide = 0.9f; render(s, A, true, 1); { Reading q = govern(A, B, h, c); Verdict v = q.verdict; if (argc > 3) printf("near: %s cells %d range %.2f box %d-%d %d-%d\n", verdict_name(v), q.cells, q.range_m, q.x0, q.x1, q.y0, q.y1); CHECK(v == Verdict::TOO_NEAR || v == Verdict::VIEW_CHANGED); }   // fills the picture: either name, but never accepted
    memset(A, 0, sizeof A); memset(B, 0, sizeof B); CHECK(govern(A, B, h, c).verdict == Verdict::NO_MOTION);
    for (int i = 0; i < TW * TH; ++i) { A[i] = rng(); B[i] = rng(); } govern(A, B, h, c); CHECK(true); }
  // ---- governor: 4000-scene simulation
  { group = "governor simulation"; Config c; FILE* o = fopen(argc > 1 ? argv[1] : "sim.csv", "w"); fprintf(o, "kind,night,tilt,true_m,est_m,verdict\n"); int in = 0, inok = 0, far = 0, farno = 0, empty = 0, emptyok = 0; double se = 0; int ne = 0;
    for (int i = 0; i < 4000; ++i) { bool night = (i / 4) & 1; int kind = i % 4 == 3 ? 2 : i % 4 == 2 ? 1 : 0;   // 0 in range, 1 beyond range, 2 nothing there
      Scene s; s.h = 0.5f + (i % 2 ? LENS_Z_LOW : LENS_Z_HIGH); s.d = kind == 1 ? U(6.5f, 12) : U(0.9f, 5.0f); s.tall = U(0.18f, 0.6f); s.wide = s.tall * U(1.2f, 2.0f); s.az = U(-28, 28); s.contrast = U(-55, 70); s.noise = night ? U(3, 7) : U(1.5f, 4); s.night = night; s.animal = kind != 2; s.leaves = rng() % 6; s.gain = 1; s.blur = false; s.tilt = std::normal_distribution<float>(0, 0.5f)(rng);
      render(s, B, false, i); s.gain = U(0.85f, 1.2f); render(s, A, s.animal, i); Reading r = govern(A, B, s.h, c); fprintf(o, "%d,%d,%.2f,%.2f,%.2f,%s\n", kind, night, s.tilt, s.d, r.range_m, verdict_name(r.verdict));
      if (kind == 0) { ++in; if (r.verdict == Verdict::OK) { ++inok; if (r.range_m > 0) { double e = (r.range_m - s.d) / s.d; se += e * e; ++ne; } } } else if (kind == 1) { ++far; farno += r.verdict != Verdict::OK; } else { ++empty; emptyok += r.verdict != Verdict::OK; } }
    fclose(o); printf("SIM in-range accepted %d/%d = %.1f%%, beyond range rejected %d/%d = %.1f%%, empty rejected %d/%d = %.1f%%, range error RMS %.1f%%\n", inok, in, 100.0 * inok / in, farno, far, 100.0 * farno / far, emptyok, empty, 100.0 * emptyok / empty, 100 * std::sqrt(se / ne)); CHECK(inok > in * 0.85); CHECK(farno > far * 0.85); CHECK(emptyok > empty * 0.95); }
  printf("%d checks passed, %d failed\n", pass, fail); return fail != 0;
}
