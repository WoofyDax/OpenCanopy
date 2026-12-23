#include "oc_core.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <cstring>
namespace oc {
static constexpr float RAD = 0.01745329252f;

// ---------------------------------------------------------------- config
static bool num(const char* v, float lo, float hi, float& out) { char* e; float x = strtof(v, &e); if (e == v || !(x >= lo && x <= hi)) return false; while (*e == ' ' || *e == '\t' || *e == '\r') ++e; if (*e) return false; out = x; return true; }
int parse_config(const char* p, Config& c) {
  int bad = 0; char line[96];
  while (*p) {
    size_t n = strcspn(p, "\n"), m = n < sizeof line - 1 ? n : sizeof line - 1; memcpy(line, p, m); line[m] = 0; p += n; if (*p) ++p;
    if (char* h = strchr(line, '#')) *h = 0;
    char* k = line; while (*k == ' ' || *k == '\t') ++k;
    char* e = k + strlen(k); while (e > k && (e[-1] == ' ' || e[-1] == '\t' || e[-1] == '\r')) *--e = 0;
    if (!*k) continue;
    char* eq = strchr(k, '='); if (!eq) { ++bad; continue; }
    char* v = eq + 1; while (*v == ' ') ++v; *eq = 0; e = eq; while (e > k && e[-1] == ' ') *--e = 0;
    float f; bool ok = true; auto I = [&](int& d, float lo, float hi) { if (num(v, lo, hi, f) && f == std::floor(f)) d = (int)f; else ok = false; }; auto F = [&](float& d, float lo, float hi) { if (num(v, lo, hi, f)) d = f; else ok = false; };
    if (!strcmp(k, "lens_height_m")) F(c.lens_height_m, 0.05f, 10); else if (!strcmp(k, "min_range_m")) F(c.min_range_m, 0.2f, 10); else if (!strcmp(k, "max_range_m")) F(c.max_range_m, 0.5f, 20);
    else if (!strcmp(k, "min_cells")) I(c.min_cells, 1, 500); else if (!strcmp(k, "burst")) I(c.burst, 1, 5); else if (!strcmp(k, "clip_seconds")) I(c.clip_seconds, 0, 8);
    else if (!strcmp(k, "cooldown_s")) I(c.cooldown_s, 0, 3600); else if (!strcmp(k, "max_events_per_hour")) I(c.max_events_per_hour, 1, 120); else if (!strcmp(k, "quiet_from")) I(c.quiet_from, -1, 23); else if (!strcmp(k, "quiet_to")) I(c.quiet_to, -1, 23);
    else if (!strcmp(k, "lamps")) I(c.lamps, 0, 1); else if (!strcmp(k, "lamps_at_once")) I(c.lamps_at_once, 1, 2); else if (!strcmp(k, "check_min")) I(c.check_min, 1, 120); else if (!strcmp(k, "check_save")) I(c.check_save, 0, 2); else if (!strcmp(k, "keep_awake_s")) I(c.keep_awake_s, 0, 600); else if (!strcmp(k, "upside_down")) I(c.upside_down, 0, 1); else if (!strcmp(k, "keep_rejected")) I(c.keep_rejected, 0, 1); else if (!strcmp(k, "min_free_mb")) I(c.min_free_mb, 10, 10000);
    else if (!strcmp(k, "site")) { size_t L = strlen(v); ok = L >= 1 && L < sizeof c.site; for (size_t i = 0; ok && i < L; ++i) if (!((v[i] >= 'A' && v[i] <= 'Z') || (v[i] >= 'a' && v[i] <= 'z') || (v[i] >= '0' && v[i] <= '9') || v[i] == '-' || v[i] == '_')) ok = false; if (ok) memcpy(c.site, v, L + 1); }
    else ok = false;
    if (!ok) ++bad;
  }
  if (c.max_range_m <= c.min_range_m) { c.min_range_m = Config().min_range_m; c.max_range_m = Config().max_range_m; ++bad; }
  return bad;
}

// ---------------------------------------------------------------- range governor
float pixel_to_range(float px, float py, float h) {
  float x = px - TW / 2, y = TH / 2 - py, r = std::sqrt(x * x + y * y); if (r < 0.25f) return -1; float s = std::sin(r / FOCAL) * y / r;    // s = sine of the elevation of this sight line
  return s > -0.004f ? -1.0f : h * std::sqrt(1 - s * s) / -s;
}
void range_to_pixel(float d, float az, float h, float& px, float& py) {
  float f = d * std::cos(az * RAD), l = d * std::sin(az * RAD), n = std::sqrt(d * d + h * h), a = std::acos(f / n), q = std::sqrt(l * l + h * h), r = FOCAL * a; if (q < 1e-6f) q = 1e-6f; px = TW / 2 + r * l / q; py = TH / 2 + r * h / q;
}
const char* verdict_name(Verdict v) { static const char* n[] = {"OK", "NO_MOTION", "TOO_FAR", "TOO_NEAR", "VIEW_CHANGED"}; return n[(int)v]; }

Reading govern(const uint8_t* fr, const uint8_t* bg, bool side, const Config& c) {
  const float h = c.lens_height_m;
  static int16_t d[GH][GW]; static uint8_t mask[GH][GW]; static int16_t lab[GH * GW]; static int16_t stack[GH * GW];
  Reading r{Verdict::NO_MOTION, -1, 0, 0, 0, 0, 0, 0};
  // 1. cell means and an overall gain match, so a passing cloud or a different auto-exposure is not seen as motion
  static uint16_t a[GH][GW], b[GH][GW]; int32_t hist[512] = {};
  for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) { int s = 0, t = 0; for (int j = 0; j < 4; ++j) for (int i = 0; i < 4; ++i) { int k = (y * 4 + j) * TW + x * 4 + i; s += fr[k]; t += bg[k]; } a[y][x] = s; b[y][x] = t; }   // 0..4080
  auto median_ratio = [&]() { int32_t H[256] = {}; int n = 0; for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) if (b[y][x] > 160) { int q = (int)(64.0f * a[y][x] / b[y][x] + 0.5f); ++H[q > 255 ? 255 : q]; ++n; } if (n < 200) return 1.0f; int s = 0, q = 0; while (q < 255 && (s += H[q]) * 2 < n) ++q; return q / 64.0f; };
  float g = median_ratio(); if (g < 0.33f) g = 0.33f; if (g > 3.0f) g = 3.0f;
  for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) { int v = (int)std::lround((a[y][x] - g * b[y][x]) / 16.0f); d[y][x] = v; int u = v < 0 ? -v : v; ++hist[u > 511 ? 511 : u]; }
  // 2. threshold from the frame's own noise: 5 x median absolute difference, never below 6 grey levels (cell averaging leaves about 1-2.5)
  int s = 0, mad = 0; while (mad < 511 && (s += hist[mad]) * 2 < GH * GW) ++mad;
  int thr = 5 * mad; if (thr < 6) thr = 6; if (thr > 60) thr = 60;
  int on = 0; for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) { mask[y][x] = std::abs(d[y][x]) > thr; on += mask[y][x]; }
  if (on > GH * GW * 7 / 10) { r.verdict = Verdict::VIEW_CHANGED; r.cells = on; return r; }
  // ... or the whole scene stopped looking like the background: something is right against the window, or the camera was moved
  { double sa = 0, sb = 0, aa = 0, bb = 0, ab = 0; const double n = GH * GW; for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) { double u = a[y][x] / 16.0, v = b[y][x] / 16.0; sa += u; sb += v; aa += u * u; bb += v * v; ab += u * v; }
    double va = aa / n - sa * sa / n / n, vb = bb / n - sb * sb / n / n, cv = ab / n - sa * sb / n / n; if (vb > 36 && cv < 0.25 * std::sqrt((va > 0 ? va : 0) * vb)) { r.verdict = Verdict::VIEW_CHANGED; r.cells = on; return r; } }
  // 3. largest blob, joining cells up to two apart (legs, stripes, gaps in fur contrast)
  memset(lab, 0, sizeof lab); int best = 0;
  for (int k = 0; k < GH * GW; ++k) if (mask[k / GW][k % GW] && !lab[k]) {
    int sp = 0, n = 0, x0 = GW, x1 = 0, y0 = GH, y1 = 0; stack[sp++] = k; lab[k] = 1;
    while (sp) { int q = stack[--sp], x = q % GW, y = q / GW; ++n; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      for (int j = -2; j <= 2; ++j) for (int i = -2; i <= 2; ++i) { int X = x + i, Y = y + j; if (X < 0 || Y < 0 || X >= GW || Y >= GH) continue; int z = Y * GW + X; if (mask[Y][X] && !lab[z]) { lab[z] = 1; stack[sp++] = z; } } }
    if (n > best) { best = n; r.x0 = x0; r.x1 = x1; r.y0 = y0; r.y1 = y1; }
  }
  r.cells = best; if (best < c.min_cells) return r;
  // 4. the lowest changed pixel row inside the blob is where the animal meets the ground
  int X0 = r.x0 * 4, X1 = r.x1 * 4 + 4, foot = r.y1 * 4 + 3, need = (X1 - X0) / 12 + 1;
  for (int y = (r.y1 + 1) * 4 - 1; y >= r.y0 * 4; --y) { int n = 0; for (int x = X0; x < X1; ++x) { float v = fr[y * TW + x] - g * bg[y * TW + x]; if (std::fabs(v) > thr + 4) ++n; } if (n >= need) { foot = y; break; } }
  // 5. sharpness: mean absolute Laplacian inside the blob (a subject inside the 0.6 m focus limit is a smooth smear)
  long L = 0, N = 0; for (int y = r.y0 * 4 + 1; y < r.y1 * 4 + 3 && y < TH - 1; ++y) for (int x = X0 + 1; x < X1 - 1 && x < TW - 1; ++x) { int k = y * TW + x; L += std::abs(4 * fr[k] - fr[k - 1] - fr[k + 1] - fr[k - TW] - fr[k + TW]); ++N; }
  r.sharp = N ? (float)L / N : 0;
  if (!side) { r.verdict = r.cells > GH * GW * 6 / 10 ? Verdict::VIEW_CHANGED : Verdict::OK; return r; }                    // camera 5: motion is enough, distance is unknown
  // middle of the changed pixels in the foot row: in a fisheye picture the distance depends on the column as well as the row
  long sx = 0; int sn = 0; for (int y = foot; y > foot - 3 && y >= r.y0 * 4; --y) for (int x = X0; x < X1; ++x) { float v = fr[y * TW + x] - g * bg[y * TW + x]; if (std::fabs(v) > thr + 4) { sx += x; ++sn; } }
  float fx = sn ? (float)sx / sn : (X0 + X1) * 0.5f; r.range_m = pixel_to_range(fx, foot + 0.5f, h);
  if (foot >= TH - 3) { r.verdict = r.cells > GH * GW / 6 || r.range_m <= c.min_range_m ? Verdict::TOO_NEAR : Verdict::OK; return r; }                  // feet below the picture: nearer than r.range_m
  if (r.range_m < 0 || r.range_m > c.max_range_m) r.verdict = Verdict::TOO_FAR; else if (r.range_m < c.min_range_m) r.verdict = Verdict::TOO_NEAR; else r.verdict = Verdict::OK;
  return r;
}
int decide(const Reading r[NODES], uint8_t valid, uint8_t trig) {                                                           // accepted beats rejected, then the camera whose sensor fired, then the bigger blob
  int best = -1; long bs = -1; for (int k = 0; k < NODES; ++k) if (valid >> k & 1) { long s = (r[k].verdict == Verdict::OK ? 1000000L : 0) + (trig >> k & 1 ? 100000L : 0) + r[k].cells; if (s > bs) { bs = s; best = k; } } return best;
}

// ---------------------------------------------------------------- capture plan and gates
int plan(int first, bool night, int at_once, uint8_t p[NODES]) {
  if (first < 0 || first >= NODES) first = 0; if (!night) { p[0] = 0x1F; return 1; }                                       // daylight: all five shutters together
  int n = 0; if (first == 4) p[n++] = 1 << 4; int s = first == 4 ? 0 : first;
  if (at_once >= 2) { p[n++] = 1 << s | 1 << ((s + 2) % 4); p[n++] = 1 << ((s + 1) % 4) | 1 << ((s + 3) % 4); } else for (int i : {0, 1, 3, 2}) p[n++] = 1 << ((s + i) % 4);   // neighbours before the far side
  if (first != 4) p[n++] = 1 << 4; return n;
}
int pick_camera(const uint8_t pir[NODES], uint8_t alive, int last) {
  int score[NODES] = {}; for (int k = 0; k < 4; ++k) { if (pir[k] & 1) score[k] += 3; if (pir[k] & 2) { score[k] += 2; score[(k + 1) % 4] += 2; } } if (pir[4] & 1) score[4] += 3;
  int best = -1; for (int k = 0; k < NODES; ++k) if ((alive >> k & 1) && score[k] && (best < 0 || score[k] > score[best] || (score[k] == score[best] && k == last))) best = k; return best;
}
float next_gain(float g, int mean) { float q = g * 90.0f / (mean < 8 ? 8 : mean); if (q > g * 3) q = g * 3; if (q < g / 3) q = g / 3; return q < 1 ? 1 : q > 31 ? 31 : q; }
int EventGate::in_last_hour(uint32_t now) const { int c = 0; for (int i = 0; i < n_; ++i) if (now - t_[i] < 3600) ++c; return c; }
bool EventGate::allow(uint32_t now, int hour, const Config& c) {
  if (c.quiet_from >= 0 && c.quiet_to >= 0 && c.quiet_from != c.quiet_to) { bool q = c.quiet_from < c.quiet_to ? hour >= c.quiet_from && hour < c.quiet_to : hour >= c.quiet_from || hour < c.quiet_to; if (q) return false; }
  if (any_ && now - last_ < (uint32_t)c.cooldown_s) return false;
  if (in_last_hour(now) >= c.max_events_per_hour) return false;
  int k = 0; for (int i = 0; i < n_; ++i) if (now - t_[i] < 3600) t_[k++] = t_[i]; n_ = k; if (n_ < 128) t_[n_++] = now;
  last_ = now; any_ = true; return true;
}

// ---------------------------------------------------------------- names, log, video container
bool valid(const Clock& k) { static const int D[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31}; if (k.y < 2025 || k.y > 2099 || k.mo < 1 || k.mo > 12 || k.h < 0 || k.h > 23 || k.mi < 0 || k.mi > 59 || k.s < 0 || k.s > 59) return false; int d = D[k.mo - 1] + (k.mo == 2 && k.y % 4 == 0); return k.d >= 1 && k.d <= d; }
bool parse_clock(const char* s, Clock& k) { Clock c{}; if (sscanf(s, "%d-%d-%d %d:%d:%d", &c.y, &c.mo, &c.d, &c.h, &c.mi, &c.s) != 6 || !valid(c)) return false; k = c; return true; }
int image_path(char* o, size_t n, const char* site, const Clock& k, int cam, int b, bool ok) { return snprintf(o, n, "/%s/%04d%02d%02d/%02d%02d%02d_B%d_%c_C%d.jpg", site, k.y, k.mo, k.d, k.h, k.mi, k.s, b, ok ? 'A' : 'R', cam + 1); }
int log_line(char* o, size_t n, const Clock& k, const char* src, uint16_t m, int cam, const Reading& r, int files, uint32_t f, uint32_t cy, float t) { return snprintf(o, n, "%04d-%02d-%02d,%02d:%02d:%02d,%s,%u,C%d,%s,%.2f,%d,%.1f,%d,%lu,%lu,%.1f\n", k.y, k.mo, k.d, k.h, k.mi, k.s, src, m, cam + 1, verdict_name(r.verdict), r.range_m, r.cells, r.sharp, files, (unsigned long)f, (unsigned long)cy, t); }
static uint8_t* w4(uint8_t* p, uint32_t v) { p[0] = v; p[1] = v >> 8; p[2] = v >> 16; p[3] = v >> 24; return p + 4; }
static uint8_t* cc(uint8_t* p, const char* s) { memcpy(p, s, 4); return p + 4; }
size_t avi_header(uint8_t* o, int w, int h, float fps, uint32_t nf, uint32_t movi, uint32_t mx) {
  uint8_t* p = o; uint32_t us = (uint32_t)(1e6f / fps + 0.5f), idx = nf ? 8 + nf * 16 : 0;
  p = w4(cc(p, "RIFF"), AVI_HEADER - 8 + movi + idx); p = cc(p, "AVI "); p = w4(cc(p, "LIST"), 4 + 64 + 12 + 64 + 48); p = cc(p, "hdrl");
  p = w4(cc(p, "avih"), 56); for (uint32_t v : {us, mx * (uint32_t)(fps + 1), 0u, 0x10u, nf, 0u, 1u, mx, (uint32_t)w, (uint32_t)h, 0u, 0u, 0u, 0u}) p = w4(p, v);
  p = w4(cc(p, "LIST"), 4 + 64 + 48); p = cc(p, "strl"); p = w4(cc(p, "strh"), 56); p = cc(p, "vids"); p = cc(p, "MJPG");
  for (uint32_t v : {0u, 0u, 0u, us, 1000000u, 0u, nf, mx, 0xFFFFFFFFu, 0u, 0u, (uint32_t)w | (uint32_t)h << 16}) p = w4(p, v);
  p = w4(cc(p, "strf"), 40); for (uint32_t v : {40u, (uint32_t)w, (uint32_t)h, 1u | 24u << 16}) p = w4(p, v); p = cc(p, "MJPG"); for (uint32_t v : {(uint32_t)(w * h * 3), 0u, 0u, 0u, 0u}) p = w4(p, v);
  p = w4(cc(p, "LIST"), 4 + movi); p = cc(p, "movi"); return p - o;
}
size_t avi_chunk_head(uint8_t* o, uint32_t n) { w4(cc(o, "00dc"), n); return 8; }
size_t avi_index_entry(uint8_t* o, uint32_t off, uint32_t n) { w4(w4(w4(cc(o, "00dc"), 0x10), off), n); return 16; }
}  // namespace oc
