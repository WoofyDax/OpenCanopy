// PC tests for the decision logic.   build: python -m ziglang c++ -std=c++17 -O2 -Ilib/core test/test_core.cpp lib/core/oc_core.cpp lib/core/oc_link.cpp -o test/test_core
#include "oc_core.h"
#include "oc_link.h"
#include <cmath>
#include <cstddef>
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

// ---- synthetic scene seen through a 160 degree fisheye: textured ground, an animal-sized textured board standing on it, sensor noise, moving leaves, day or lamp-lit night
struct Scene { float h, d, tall, wide, az, contrast, noise; bool night; bool animal; int leaves; float gain; float tilt; };
static float tex(int x, int y, unsigned s) { unsigned n = x * 374761393u + y * 668265263u + s * 2246822519u; n = (n ^ (n >> 13)) * 1274126177u; return ((n ^ (n >> 16)) & 1023) / 1023.0f; }
static void render(const Scene& q, uint8_t* o, bool withAnimal) {
  std::normal_distribution<float> N(0, q.noise); const float K = 0.0174532925f, ct = std::cos(q.tilt * K), st = std::sin(q.tilt * K), ca = std::cos(q.az * K), sa = std::sin(q.az * K); std::vector<float> f(TW * TH);
  auto lit = [&](float d, float a) { return q.night ? std::min(1.0f, 4.0f / (d * d) * std::pow(std::max(0.02f, std::cos(a)), 1.57f)) : 1.0f; };   // lamp: half strength 50 degrees off its axis, exposure set for 2 m
  for (int y = 0; y < TH; ++y) for (int x = 0; x < TW; ++x) {
    float px = x + 0.5f - TW / 2, py = TH / 2 - y - 0.5f, r = std::sqrt(px * px + py * py), a = r / FOCAL, k = r > 0 ? std::sin(a) / r : 0, F0 = std::cos(a), L = px * k, U0 = py * k, F = F0 * ct - U0 * st, V = F0 * st + U0 * ct;   // F forward, L right, V up; tilt = nose up
    float base = q.night ? 12.0f : 55.0f, v = base * 0.9f, d = 60; if (V < -1e-4f) { d = q.h / -V * std::sqrt(F * F + L * L); float gx = q.h / -V * F, gy = q.h / -V * L; v = base + (70 + 60 * tex((int)std::floor(gx * 14), (int)std::floor(gy * 14), 7)) * lit(std::max(d, 0.3f), a) * (q.night ? 1.0f : 0.8f); } else v = base + 20 * tex(x / 5, y / 5, 5) * (q.night ? 0.3f : 1.0f);
    if (withAnimal) { float n = F * ca + L * sa; if (n > 0.05f) { float t = q.d / n, side = t * (L * ca - F * sa), z = q.h + t * V, hw = q.wide / 2; if (std::fabs(side) <= hw && z >= 0 && z <= q.tall && t * std::sqrt(F * F + L * L) < d + 0.02f) { float u = side / hw; bool leg = z < 0.35f * q.tall; if (!leg || std::fabs(std::fabs(u) - 0.75f) < 0.16f) v = base * 0.6f + (100 + q.contrast + 45 * tex((int)(side * 40 + 99), (int)(z * 40), 99)) * lit(q.d, a); } } }
    f[y * TW + x] = v * q.gain; }
  for (int k = 0; k < q.leaves; ++k) { int lx = rng() % (TW - 12), ly = rng() % (TH - 12), r = 4 + rng() % 5; for (int j = 0; j < r; ++j) for (int i = 0; i < r; ++i) f[(ly + j) * TW + lx + i] += 45; }
  for (int i = 0; i < TW * TH; ++i) { float v = f[i] + N(rng); o[i] = v < 0 ? 0 : v > 255 ? 255 : (uint8_t)v; }
}
int main(int argc, char** argv) {
  { group = "config"; Config c; int bad = parse_config("# comment\nsite=RIVER-01\r\nlens_height_m = 0.8\nmin_range_m=0.7\nmax_range_m=4.5 # metres\nburst=5\nlamps=0\n\nquiet_from=9\nquiet_to=16\n", c);
    CHECK(bad == 0); CHECK(!strcmp(c.site, "RIVER-01")); CHECK(std::fabs(c.lens_height_m - 0.8f) < 1e-6); CHECK(c.burst == 5); CHECK(c.lamps == 0); CHECK(c.quiet_from == 9);
    if (argc > 2) { FILE* f = fopen("sd_card/config.txt", "rb"); CHECK(f != nullptr); if (f) { std::string t(8192, 0); t.resize(fread(&t[0], 1, t.size(), f)); fclose(f); Config k, d; CHECK(parse_config(t.c_str(), k) == 0); CHECK(!memcmp(&k, &d, offsetof(Config, site)) && !strcmp(k.site, d.site)); } }      // the file on the card and the built-in defaults agree
    Config d; CHECK(parse_config("burst=99\nnonsense\nsite=a/../b\nburst=2.5\nburst=\nburst=4x\n", d) == 6); CHECK(d.burst == 3); CHECK(!strcmp(d.site, "SITE01"));
    Config e; CHECK(parse_config("min_range_m=5\nmax_range_m=2", e) == 1); CHECK(e.min_range_m == 0.5f && e.max_range_m == 5.0f);
    Config f; std::string longline(5000, 'x'); CHECK(parse_config(longline.c_str(), f) == 1); CHECK(parse_config("", f) == 0); }
  { group = "geometry"; for (float h : {0.3f, 0.6f, 1.2f}) for (float d = 0.6f; d < 9; d += 0.37f) for (float az : {-55.0f, -20.0f, 0.0f, 40.0f, 60.0f}) { float x, y; range_to_pixel(d, az, h, x, y); if (y < TH && x > 0 && x < TW) CHECK(std::fabs(pixel_to_range(x, y, h) - d) < 0.02f * d); } CHECK(pixel_to_range(256, 180, 0.6f) < 0); CHECK(pixel_to_range(80, 190, 0.6f) < 0); CHECK(pixel_to_range(256, 192, 0.6f) < 0); }
  { group = "exposure plan"; uint8_t p[NODES]; for (int f = 0; f < 5; ++f) { CHECK(plan(f, false, 1, p) == 1 && p[0] == 0x1F); for (int at = 1; at <= 2; ++at) { int n = plan(f, true, at, p), all = 0, sum = 0; CHECK(n == (at == 1 ? 5 : 3)); CHECK(p[0] >> f & 1); for (int i = 0; i < n; ++i) { CHECK(!(all & p[i])); all |= p[i]; int c = 0; for (int k = 0; k < 5; ++k) c += p[i] >> k & 1; CHECK(c <= at); sum += c; } CHECK(all == 0x1F && sum == 5); } } CHECK(plan(9, true, 1, p) == 5); }
  { group = "camera choice"; uint8_t z[5] = {}; CHECK(pick_camera(z, 31, 2) == -1); for (int k = 0; k < 5; ++k) { uint8_t m[5] = {}; m[k] = 1; CHECK(pick_camera(m, 31, -1) == k); } uint8_t c[5] = {0, 2, 1, 0, 0}; CHECK(pick_camera(c, 31, -1) == 2); uint8_t d[5] = {2, 0, 0, 0, 0}; CHECK(pick_camera(d, 31, 1) == 1); CHECK(pick_camera(d, 31, 0) == 0); uint8_t e[5] = {0, 0, 0, 2, 0}; int q = pick_camera(e, 31, -1); CHECK(q == 0 || q == 3); uint8_t dead[5] = {1, 0, 0, 0, 0}; CHECK(pick_camera(dead, 30, -1) == -1); }
  { group = "deciding"; Reading r[5]; for (auto& q : r) q = Reading{Verdict::NO_MOTION, -1, 0, 0, 0, 0, 0, 0}; CHECK(decide(r, 0, 0) == -1); CHECK(decide(r, 31, 4) == 2); r[4].verdict = Verdict::OK; r[4].cells = 9; CHECK(decide(r, 31, 4) == 4); r[1].verdict = Verdict::OK; r[1].cells = 40; CHECK(decide(r, 31, 4) == 1); CHECK(decide(r, 31, 16) == 4); CHECK(decide(r, 0x0D, 4) == 2); }
  { group = "night exposure"; float g = 4; for (int i = 0; i < 8; ++i) g = next_gain(g, (int)(g * 6)); CHECK(std::fabs(g * 6 - 90) < 12); CHECK(next_gain(1, 255) == 1); CHECK(next_gain(30, 1) == 31); }
  { group = "event gate"; Config c; c.cooldown_s = 10; c.max_events_per_hour = 5; EventGate g; CHECK(g.allow(0, 12, c)); CHECK(!g.allow(9, 12, c)); CHECK(g.allow(10, 12, c)); CHECK(g.allow(20, 12, c)); CHECK(g.allow(30, 12, c)); CHECK(g.allow(40, 12, c)); CHECK(!g.allow(50, 12, c)); CHECK(!g.allow(3599, 12, c)); CHECK(g.allow(3600, 13, c));
    Config q; q.quiet_from = 22; q.quiet_to = 5; EventGate h; CHECK(!h.allow(0, 23, q)); CHECK(!h.allow(0, 2, q)); CHECK(h.allow(0, 5, q)); q.quiet_from = 9; q.quiet_to = 16; EventGate i; CHECK(!i.allow(0, 9, q)); CHECK(i.allow(0, 16, q));
    Config m; m.cooldown_s = 0; m.max_events_per_hour = 120; EventGate j; int n = 0; for (uint32_t t = 0; t < 7200; ++t) n += j.allow(t, 1, m); CHECK(n == 240); }
  { group = "clock and names"; Clock k; CHECK(parse_clock("2027-05-14 18:30:00", k) && k.h == 18); CHECK(!parse_clock("2027-02-29 10:00:00", k)); CHECK(parse_clock("2028-02-29 10:00:00", k)); CHECK(!parse_clock("2027-13-01 10:00:00", k)); CHECK(!parse_clock("garbage", k));
    parse_clock("2027-05-14 18:30:05", k); char b[160]; image_path(b, sizeof b, "SITE01", k, 2, 1, true); CHECK(!strcmp(b, "/SITE01/20270514/183005_B1_A_C3.jpg")); Reading r{Verdict::OK, 2.41f, 40, 0, 0, 5, 5, 11.2f}; int n = log_line(b, sizeof b, k, "CHECK", 511, 2, r, 18, 210, 4100, 31.5f); CHECK(n > 0 && n < 128); int commas = 0; for (char* p = b; *p; ++p) commas += *p == ','; int hc = 0; for (const char* p = LOG_HEADER; *p; ++p) hc += *p == ','; CHECK(commas == hc); }
  { group = "video container"; uint8_t h[AVI_HEADER]; CHECK(avi_header(h, 1280, 720, 4.0f, 0, 0, 0) == AVI_HEADER); CHECK(!memcmp(h, "RIFF", 4) && !memcmp(h + AVI_HEADER - 4, "movi", 4));
    if (argc > 2) { std::vector<std::vector<uint8_t>> fr; for (int i = 1; i <= 8; ++i) { std::string p = std::string(argv[2]) + "/f" + std::to_string(i) + ".jpg"; FILE* f = fopen(p.c_str(), "rb"); if (!f) break; std::vector<uint8_t> v(1 << 20); v.resize(fread(v.data(), 1, v.size(), f)); fclose(f); fr.push_back(v); } CHECK(fr.size() == 8);
      FILE* o = fopen((std::string(argv[2]) + "/out.avi").c_str(), "wb"); fwrite(h, 1, AVI_HEADER, o); std::vector<uint8_t> idx; uint32_t off = 4, mx = 0; uint8_t t[16]; for (auto& v : fr) { avi_chunk_head(t, v.size()); fwrite(t, 1, 8, o); fwrite(v.data(), 1, v.size(), o); if (v.size() & 1) fputc(0, o); avi_index_entry(t, off, v.size()); idx.insert(idx.end(), t, t + 16); off += 8 + v.size() + (v.size() & 1); if (v.size() > mx) mx = v.size(); }
      memcpy(t, "idx1", 4); uint32_t L = idx.size(); memcpy(t + 4, &L, 4); fwrite(t, 1, 8, o); fwrite(idx.data(), 1, idx.size(), o); avi_header(h, 1280, 720, 4.0f, fr.size(), off - 4, mx); fseek(o, 0, SEEK_SET); fwrite(h, 1, AVI_HEADER, o); fclose(o); } }
  // ---- the ribbon: a whole picture must arrive intact over a bad wire
  { group = "ribbon"; CHECK(crc16((const uint8_t*)"123456789", 9) == 0x29B1); uint8_t w[MAX_PAYLOAD + OVERHEAD], big[2000] = {}; CHECK(pack(w, 1, DATA, 0, big, 1029) == 0); int worst = 0; double clean = 0, dirty = 0;
    for (int run = 0; run < 60; ++run) { uint32_t N = run < 6 ? (const uint32_t[]){1, 1023, 1024, 1025, 4096, 700000}[run] : 1 + rng() % 600000; double ber = run % 3 == 0 ? 0 : run % 3 == 1 ? 1e-6 : 2e-5; std::vector<uint8_t> a(N), b(N, 0xEE); for (auto& v : a) v = rng(); Gather g; g.begin(b.data(), N); Parser ps; uint32_t off, len; int rounds = 0; double wire = 0;
      while (g.missing(off, len, 32768) && rounds < 4000) { ++rounds; for (uint32_t o = off; o < off + len; o += 1024) { uint8_t pl[1028]; uint32_t m = std::min<uint32_t>(1024, N - o); memcpy(pl, &o, 4); memcpy(pl + 4, &a[o], m); size_t n = pack(w, 0, DATA, rounds, pl, m + 4); wire += n; if (ber > 0 && U(0, 1) < 0.002f) continue;                 // a packet lost completely
          for (size_t i = 0; i < n; ++i) { uint8_t v = w[i]; if (ber > 0 && U(0, 1) < ber * 8) v ^= 1 << (rng() & 7); if (ps.push(v)) g.add(ps.packet()); } } }
      CHECK(g.done()); CHECK(a == b); worst = std::max(worst, rounds); if (N > 100000) (ber == 0 ? clean : dirty) = std::max(ber == 0 ? clean : dirty, wire / N); }
    printf("RIBBON 60 pictures arrived intact; bytes sent per picture byte: %.3f on a clean wire, %.3f on the worst wire tried\n", clean, dirty); CHECK(clean < 1.02);
    Parser p; for (int i = 0; i < 300000; ++i) { if (p.push(rng())) CHECK(p.packet().len <= MAX_PAYLOAD); } size_t n = pack(w, 3, GO, 9, big, 20); bool got = false; for (int t = 0; t < 3; ++t) for (size_t i = 0; i < n; ++i) got |= p.push(w[i]); CHECK(got); }          // garbage first, then it must find its feet again
  // ---- governor: fixed cases
  static uint8_t A[TW * TH], B[TW * TH];
  { group = "governor fixed cases"; Config c; Scene s{0.6f, 2.0f, 0.35f, 0.6f, 0, 40, 3, false, true, 0, 1, 0};
    for (float az : {0.0f, 35.0f, -50.0f}) { s.az = az; render(s, B, false); render(s, A, true); Reading r = govern(A, B, true, c); CHECK(r.verdict == Verdict::OK); CHECK(std::fabs(r.range_m - 2.0f) < 0.25f); } s.az = 0;
    render(s, B, false); render(s, A, false); CHECK(govern(A, B, true, c).verdict == Verdict::NO_MOTION); render(s, A, true); { Reading r = govern(A, B, false, c); CHECK(r.verdict == Verdict::OK && r.range_m < 0); }
    s.gain = 1.35f; render(s, A, false); CHECK(govern(A, B, true, c).verdict == Verdict::NO_MOTION); s.gain = 1; s.d = 9; s.tall = 0.9f; s.wide = 1.2f; render(s, A, true); CHECK(govern(A, B, true, c).verdict == Verdict::TOO_FAR);
    s.d = 0.28f; s.tall = 0.5f; s.wide = 0.5f; render(s, A, true); { Reading q = govern(A, B, true, c); Verdict v = q.verdict; if (argc > 3) printf("near: %s %d cells %.2f m\n", verdict_name(v), q.cells, q.range_m); CHECK(v == Verdict::TOO_NEAR || v == Verdict::VIEW_CHANGED); }
    memset(A, 0, sizeof A); memset(B, 0, sizeof B); CHECK(govern(A, B, true, c).verdict == Verdict::NO_MOTION); for (int i = 0; i < TW * TH; ++i) { A[i] = rng(); B[i] = rng(); } govern(A, B, true, c); CHECK(true); }
  // ---- governor: 4000-scene simulation
  { group = "governor simulation"; Config c; FILE* o = fopen(argc > 1 ? argv[1] : "sim.csv", "w"); fprintf(o, "kind,night,tilt,true_m,est_m,verdict\n"); int in = 0, inok = 0, far = 0, farno = 0, empty = 0, emptyok = 0; double se = 0; int ne = 0;
    for (int i = 0; i < 4000; ++i) { bool night = (i / 4) & 1; int kind = i % 4 == 3 ? 2 : i % 4 == 2 ? 1 : 0;   // 0 in range, 1 beyond range, 2 nothing there
      Scene s; s.h = 0.6f; s.d = kind == 1 ? U(6.5f, 12) : U(0.7f, 5.0f); s.tall = U(0.18f, 0.6f); s.wide = s.tall * U(1.2f, 2.0f); s.az = U(-45, 45); s.contrast = U(-55, 70); s.noise = night ? U(3, 7) : U(1.5f, 4); s.night = night; s.animal = kind != 2; s.leaves = rng() % 6; s.gain = 1; s.tilt = std::normal_distribution<float>(0, 0.5f)(rng);
      render(s, B, false); s.gain = U(0.85f, 1.2f); render(s, A, s.animal); Reading r = govern(A, B, true, c); fprintf(o, "%d,%d,%.2f,%.2f,%.2f,%s\n", kind, night, s.tilt, s.d, r.range_m, verdict_name(r.verdict));
      if (kind == 0) { ++in; if (r.verdict == Verdict::OK) { ++inok; if (r.range_m > 0) { double e = (r.range_m - s.d) / s.d; se += e * e; ++ne; } } } else if (kind == 1) { ++far; farno += r.verdict != Verdict::OK; } else { ++empty; emptyok += r.verdict != Verdict::OK; } }
    fclose(o); printf("SIM in-range accepted %d/%d = %.1f%%, beyond range rejected %d/%d = %.1f%%, empty rejected %d/%d = %.1f%%, range error RMS %.1f%%\n", inok, in, 100.0 * inok / in, farno, far, 100.0 * farno / far, emptyok, empty, 100.0 * emptyok / empty, 100 * std::sqrt(se / ne)); CHECK(inok > in * 0.75); CHECK(farno > far * 0.95); CHECK(emptyok > empty * 0.95); }
  printf("%d checks passed, %d failed\n", pass, fail); return fail != 0;
}
