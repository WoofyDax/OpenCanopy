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
    if (!strcmp(k, "mount_height_m")) F(c.mount_height_m, 0, 5); else if (!strcmp(k, "min_range_m")) F(c.min_range_m, 0.2f, 10); else if (!strcmp(k, "max_range_m")) F(c.max_range_m, 0.5f, 20);
    else if (!strcmp(k, "min_cells")) I(c.min_cells, 1, 500); else if (!strcmp(k, "burst")) I(c.burst, 1, 10); else if (!strcmp(k, "clip_seconds")) I(c.clip_seconds, 0, 60);
    else if (!strcmp(k, "cooldown_s")) I(c.cooldown_s, 0, 3600); else if (!strcmp(k, "max_events_per_hour")) I(c.max_events_per_hour, 1, 120); else if (!strcmp(k, "quiet_from")) I(c.quiet_from, -1, 23); else if (!strcmp(k, "quiet_to")) I(c.quiet_to, -1, 23);
    else if (!strcmp(k, "lamps")) I(c.lamps, 0, 1); else if (!strcmp(k, "lamp_lead_ms")) I(c.lamp_lead_ms, 0, 2000); else if (!strcmp(k, "long_run")) I(c.long_run, 0, 1); else if (!strcmp(k, "keep_rejected")) I(c.keep_rejected, 0, 1); else if (!strcmp(k, "min_free_mb")) I(c.min_free_mb, 10, 10000); else if (!strcmp(k, "background_min")) I(c.background_min, 1, 120);
    else if (!strcmp(k, "site")) { size_t L = strlen(v); ok = L >= 1 && L < sizeof c.site; for (size_t i = 0; ok && i < L; ++i) if (!((v[i] >= 'A' && v[i] <= 'Z') || (v[i] >= 'a' && v[i] <= 'z') || (v[i] >= '0' && v[i] <= '9') || v[i] == '-' || v[i] == '_')) ok = false; if (ok) memcpy(c.site, v, L + 1); }
    else ok = false;
    if (!ok) ++bad;
  }
  if (c.max_range_m <= c.min_range_m) { c.min_range_m = Config().min_range_m; c.max_range_m = Config().max_range_m; ++bad; }
  return bad;
}

// ---------------------------------------------------------------- range governor
static float focal_rows() { static const float f = (TH / 2) / std::tan(HALF_V_DEG * RAD); return f; }
float row_to_range(float row, float h) { float dy = row - TH / 2; return dy <= 0.5f ? -1.0f : h * focal_rows() / dy; }
float range_to_row(float d, float h) { return TH / 2 + h * focal_rows() / d; }
const char* verdict_name(Verdict v) { static const char* n[] = {"OK", "NO_MOTION", "TOO_FAR", "TOO_NEAR", "VIEW_CHANGED"}; return n[(int)v]; }

Reading govern(const uint8_t* fr, const uint8_t* bg, float h, const Config& c) {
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
  if (foot >= TH - 3) { r.range_m = h * focal_rows() / (TH / 2); r.verdict = r.cells > GH * GW / 3 ? Verdict::TOO_NEAR : Verdict::OK; if (r.range_m < c.min_range_m && r.cells > GH * GW / 5) r.verdict = Verdict::TOO_NEAR; return r; }   // feet below the picture: nearer than r.range_m
  r.range_m = row_to_range(foot + 0.5f, h);
  if (r.range_m < 0 || r.range_m > c.max_range_m) r.verdict = Verdict::TOO_FAR; else if (r.range_m < c.min_range_m) r.verdict = Verdict::TOO_NEAR; else r.verdict = Verdict::OK;
  return r;
}

// ---------------------------------------------------------------- capture plan and gates
int plan_sweep(int f, Step o[3]) { for (int i = 0; i < 3; ++i) { int k = (f + i) % 3; int p = k, q = k + 3; o[i] = Step{(int8_t)(p % 2 ? q : p), (int8_t)(p % 2 ? p : q), (uint8_t)k}; } return 3; }
int pick_sector(uint8_t m, int last) {
  m &= 0x3F; if (!m) return -1; int best = -1, bl = 0;
  for (int s = 0; s < SECTORS; ++s) if ((m >> s & 1) && !(m >> ((s + 5) % 6) & 1)) { int n = 0; while (n < 6 && (m >> ((s + n) % 6) & 1)) ++n; int mid = (s + (n - 1) / 2) % 6; if (n > bl || (n == bl && mid == last)) { bl = n; best = mid; } }
  return best < 0 ? (last >= 0 ? last : 0) : best;         // all six at once
}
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
int image_path(char* o, size_t n, const char* site, const Clock& k, int s, int b, bool ok) { return snprintf(o, n, "/%s/%04d%02d%02d/%02d%02d%02d_S%d_B%d_%c.jpg", site, k.y, k.mo, k.d, k.h, k.mi, k.s, s, b, ok ? 'A' : 'R'); }
int log_line(char* o, size_t n, const Clock& k, uint8_t m, int s, const Reading& r, int files, uint32_t f, uint32_t cy, float t) { return snprintf(o, n, "%04d-%02d-%02d,%02d:%02d:%02d,%u,%d,%s,%.2f,%d,%.1f,%d,%lu,%lu,%.1f\n", k.y, k.mo, k.d, k.h, k.mi, k.s, m, s, verdict_name(r.verdict), r.range_m, r.cells, r.sharp, files, (unsigned long)f, (unsigned long)cy, t); }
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
