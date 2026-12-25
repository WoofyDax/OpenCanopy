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
    else if (!strcmp(k, "lamps")) I(c.lamps, 0, 1); else if (!strcmp(k, "lamps_at_once")) I(c.lamps_at_once, 1, 2); else if (!strcmp(k, "accept_above")) I(c.accept_above, 0, 1); else if (!strcmp(k, "canopy")) I(c.canopy, 0, 1); else if (!strcmp(k, "steady")) I(c.steady, 0, 1); else if (!strcmp(k, "camera_flip")) I(c.camera_flip, 0, 1); else if (!strcmp(k, "tilt_turn")) { I(c.tilt_turn, 0, 270); if (ok && c.tilt_turn % 90) { c.tilt_turn = 0; ok = false; } } else if (!strcmp(k, "check_min")) I(c.check_min, 1, 120); else if (!strcmp(k, "check_save")) I(c.check_save, 0, 2); else if (!strcmp(k, "keep_awake_s")) I(c.keep_awake_s, 0, 600); else if (!strcmp(k, "upside_down")) I(c.upside_down, 0, 1); else if (!strcmp(k, "keep_rejected")) I(c.keep_rejected, 0, 1); else if (!strcmp(k, "min_free_mb")) I(c.min_free_mb, 10, 10000);
    else if (!strcmp(k, "site")) { size_t L = strlen(v); ok = L >= 1 && L < sizeof c.site; for (size_t i = 0; ok && i < L; ++i) if (!((v[i] >= 'A' && v[i] <= 'Z') || (v[i] >= 'a' && v[i] <= 'z') || (v[i] >= '0' && v[i] <= '9') || v[i] == '-' || v[i] == '_')) ok = false; if (ok) memcpy(c.site, v, L + 1); }
    else ok = false;
    if (!ok) ++bad;
  }
  if (c.max_range_m <= c.min_range_m) { c.min_range_m = Config().min_range_m; c.max_range_m = Config().max_range_m; ++bad; }
  return bad;
}

// ---------------------------------------------------------------- which way is up
static float dot(Vec a, Vec b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
Vec unit(Vec v) { float n = std::sqrt(dot(v, v)); return n < 1e-6f ? Vec{0, 0, 1} : Vec{v.x / n, v.y / n, v.z / n}; }
Vec body_up(Vec a, Vec level, int turn) {
  auto map = [&](Vec v) { Vec q = v; switch (((turn / 90) % 4 + 4) % 4) { case 1: q = Vec{-v.y, v.x, v.z}; break; case 2: q = Vec{-v.x, -v.y, v.z}; break; case 3: q = Vec{v.y, -v.x, v.z}; break; default: break; } return Vec{q.z, q.x, q.y}; };
  Vec u = unit(map(a)); if (dot(level, level) < 0.01f) return u;
  Vec n = unit(map(level)); if (n.z < 0) { n = Vec{n.x, -n.y, -n.z}; u = Vec{u.x, -u.y, -u.z}; }                         // sensor board the other way up
  float c = n.z, s2 = n.x * n.x + n.y * n.y; if (s2 < 1e-9f) return u; Vec k{n.y, -n.x, 0}; float kd = dot(k, u) * (1 - c) / s2;   // turn n onto straight up, and u with it
  Vec x{k.y * u.z, -k.x * u.z, k.x * u.y - k.y * u.x}; return unit(Vec{u.x * c + x.x + k.x * kd, u.y * c + x.y + k.y * kd, u.z * c + x.z});
}
static const Vec AXES[NODES][3] = {{{0, -1, 0}, {0, 0, 1}, {1, 0, 0}}, {{0, 0, 1}, {-1, 0, 0}, {0, 1, 0}}, {{0, 1, 0}, {0, 0, 1}, {-1, 0, 0}}, {{0, 0, 1}, {1, 0, 0}, {0, -1, 0}}, {{1, 0, 0}, {0, -1, 0}, {0, 0, 1}}, {{1, 0, 0}, {0, 1, 0}, {0, 0, -1}}};   // right, up, forward of each camera, from cad/dims.json (compared by test/check_pins.py)
Vec camera_up(int k, Vec u) { const Vec* a = AXES[k < 0 || k >= NODES ? 0 : k]; return Vec{dot(a[0], u), dot(a[1], u), dot(a[2], u)}; }
void tilt_of(Vec u, float& deg, float& to) { deg = std::acos(u.z > 1 ? 1 : u.z < -1 ? -1 : u.z) / RAD; to = std::atan2(-u.y, -u.x) / RAD; if (to < 0) to += 360; }
int picture_turn(Vec u) { if (std::fabs(u.z) > 0.9f) return 1; if (std::fabs(u.y) >= std::fabs(u.x)) return u.y >= 0 ? 1 : 3; return u.x > 0 ? 8 : 6; }
void exif_segment(uint8_t o[EXIF_LEN], int turn) { static const uint8_t T[EXIF_LEN] = {0xFF, 0xE1, 0, 34, 'E', 'x', 'i', 'f', 0, 0, 'I', 'I', 42, 0, 8, 0, 0, 0, 1, 0, 0x12, 0x01, 3, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0}; memcpy(o, T, EXIF_LEN); o[28] = turn; }

// ---------------------------------------------------------------- range governor
static uint16_t cellA[GH][GW], cellB[GH][GW]; static uint8_t burnt[GH][GW];   // burnt: bit 0 = frame, bit 1 = background has burnt-out pixels here
                // 4 x 4 pixel sums of the frame and of the background
float sine_of_elevation(float px, float py, Vec u) { float x = px - TW / 2, y = TH / 2 - py, r = std::sqrt(x * x + y * y), a = r / FOCAL, k = r > 1e-3f ? std::sin(a) / r : 1 / FOCAL; return k * (x * u.x + y * u.y) + std::cos(a) * u.z; }
float ground_range(float s, float h) { return s > -0.004f ? -1.0f : h * std::sqrt(s < -1 ? 0 : 1 - s * s) / -s; }
void fit_picture(const uint8_t* in, int w, int h, uint8_t* out) {
  for (int y = 0; y < TH; ++y) {
    int v = (int)(((2 * y + 1) * (int64_t)h * 128) / TH) - 128, j = v < 0 ? 0 : v >> 8, t = v < 0 ? 0 : v & 255; if (j > h - 2) { j = h - 2; t = 256; } const uint8_t *a = in + j * w, *b = a + w;
    for (int x = 0; x < TW; ++x) { int u = (int)(((2 * x + 1) * (int64_t)w * 128) / TW) - 128, i = u < 0 ? 0 : u >> 8, s = u < 0 ? 0 : u & 255; if (i > w - 2) { i = w - 2; s = 256; } *out++ = ((a[i] * (256 - s) + a[i + 1] * s) * (256 - t) + (b[i] * (256 - s) + b[i + 1] * s) * t + 32768) >> 16; }
  }
}
const char* verdict_name(Verdict v) { static const char* n[] = {"OK", "NO_MOTION", "TOO_FAR", "TOO_NEAR", "VIEW_CHANGED", "ABOVE"}; return n[(int)v]; }

static void cells(const uint8_t* fr, const uint8_t* bg) {
  for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) { int s = 0, t = 0, p = 0, q = 0; for (int j = 0; j < 4; ++j) for (int i = 0; i < 4; ++i) { int k = (y * 4 + j) * TW + x * 4 + i, u = fr[k], v = bg[k]; s += u; t += v; if (u > p) p = u; if (v > q) q = v; } cellA[y][x] = s; cellB[y][x] = t; burnt[y][x] = (p > 251) | (q > 251) << 1; }
}
Reading govern(const uint8_t* fr, const uint8_t* bg, Vec up, const Config& c, bool loose) {
  static int16_t d[GH][GW]; static uint8_t mask[GH][GW]; static int16_t lab[GH * GW]; static int16_t stack[GH * GW];
  Reading r{Verdict::NO_MOTION, -1, 0, 0, 0, 0, 0, 0};
  // 1. cell means and an overall gain match, so a passing cloud or a different auto-exposure is not seen as motion
  int32_t hist[512] = {};
  cells(fr, bg); auto &a = cellA, &b = cellB;   // 0..4080
  auto median_ratio = [&]() { int32_t H[256] = {}; int n = 0; for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) if (b[y][x] > 160 && !burnt[y][x]) { int q = (int)(64.0f * a[y][x] / b[y][x] + 0.5f); ++H[q > 255 ? 255 : q]; ++n; } if (n < 200) return 1.0f; int s = 0, q = 0; while (q < 255 && (s += H[q]) * 2 < n) ++q; float m = q / 64.0f, A = 0, B = 0; for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) if (b[y][x] > 160 && !burnt[y][x] && std::fabs(a[y][x] - m * b[y][x]) < 0.05f * a[y][x]) { A += a[y][x]; B += b[y][x]; } return B > 0 ? A / B : m; };
  float g = median_ratio(); if (g < 0.33f) g = 0.33f; if (g > 3.0f) g = 3.0f;
  for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) {
    int lo = b[y][x], hi = lo; bool white = burnt[y][x] & 2; if (loose) for (int j = y ? y - 1 : 0; j <= y + 1 && j < GH; ++j) for (int i = x ? x - 1 : 0; i <= x + 1 && i < GW; ++i) if (i == x || j == y) { if (b[j][i] < lo) lo = b[j][i]; if (b[j][i] > hi) hi = b[j][i]; white |= burnt[j][i] & 2; }
    lo = (lo + b[y][x]) / 2; hi = (hi + b[y][x]) / 2;                                                                          // half way to the neighbour: half a cell, about half a degree
    float L = 0.98f * g * lo, U = white ? 4080.0f : 1.02f * g * hi; if (white || burnt[y][x]) L *= 0.65f; float w = a[y][x] > U ? a[y][x] - U : a[y][x] < L ? a[y][x] - L : 0;      // burnt-out white says little about how bright a spot really is
    int v = (int)std::lround(w / 16.0f); d[y][x] = v; int u = v < 0 ? -v : v; ++hist[u > 511 ? 511 : u]; }
  // 2. threshold from the frame's own noise: 5 x median absolute difference, never below 6 grey levels (cell averaging leaves about 1-2.5)
  int s = 0, mad = 0; while (mad < 511 && (s += hist[mad]) * 2 < GH * GW) ++mad;
  int thr = 5 * mad; if (thr < 6) thr = 6; if (thr > 60) thr = 60;
  int on = 0; for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) { mask[y][x] = std::abs(d[y][x]) > thr; on += mask[y][x]; }
  if (on > GH * GW * 7 / 10) { r.verdict = Verdict::VIEW_CHANGED; r.cells = on; return r; }
  // ... or the whole scene stopped looking like the background: something is right against the window, or the camera was moved
  { double sa = 0, sb = 0, aa = 0, bb = 0, ab = 0; const double n = GH * GW; for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) { double u = a[y][x] / 16.0, v = b[y][x] / 16.0; sa += u; sb += v; aa += u * u; bb += v * v; ab += u * v; }
    double va = aa / n - sa * sa / n / n, vb = bb / n - sb * sb / n / n, cv = ab / n - sa * sb / n / n; if (vb > 36 && cv < 0.25 * std::sqrt((va > 0 ? va : 0) * vb)) { r.verdict = Verdict::VIEW_CHANGED; r.cells = on; return r; } }
  // 3. largest blob, joining cells up to two apart (legs, stripes, gaps in fur contrast)
  memset(lab, 0, sizeof lab); int best = 0, tag = 0, bestTag = 0;
  for (int k = 0; k < GH * GW; ++k) if (mask[k / GW][k % GW] && !lab[k]) {
    int sp = 0, n = 0, x0 = GW, x1 = 0, y0 = GH, y1 = 0; stack[sp++] = k; lab[k] = ++tag;
    while (sp) { int q = stack[--sp], x = q % GW, y = q / GW; ++n; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      for (int j = -2; j <= 2; ++j) for (int i = -2; i <= 2; ++i) { int X = x + i, Y = y + j; if (X < 0 || Y < 0 || X >= GW || Y >= GH) continue; int z = Y * GW + X; if (mask[Y][X] && !lab[z]) { lab[z] = tag; stack[sp++] = z; } } }
    if (n > best) { best = n; bestTag = tag; r.x0 = x0; r.x1 = x1; r.y0 = y0; r.y1 = y1; }
  }
  r.cells = best; if (best < c.min_cells) return r;
  // 4. sharpness: mean absolute Laplacian inside the blob (a subject inside the focus limit is a smooth smear)
  int X0 = r.x0 * 4, X1 = r.x1 * 4 + 4, Y0 = r.y0 * 4, Y1 = r.y1 * 4 + 4; long L = 0, N = 0;
  for (int y = Y0 + 1; y < Y1 - 1 && y < TH - 1; ++y) for (int x = X0 + 1; x < X1 - 1 && x < TW - 1; ++x) { int k = y * TW + x; L += std::abs(4 * fr[k] - fr[k - 1] - fr[k + 1] - fr[k - TW] - fr[k + TW]); ++N; }
  r.sharp = N ? (float)L / N : 0;
  if (up.z > 0.7f || c.canopy) { r.verdict = r.cells > GH * GW * 6 / 10 ? Verdict::VIEW_CHANGED : Verdict::OK; return r; }              // a camera that looks up: motion is enough, there is no ground to measure from
  // 5. where does it touch the ground?  The changed pixel that points down most steeply is where the animal meets the ground, whichever way the picture is turned
  static uint16_t low[361]; memset(low, 0, sizeof low); int below = 0, edge = 0;
  for (int y = Y0; y < Y1; ++y) for (int x = X0; x < X1; ++x) {
    if (lab[(y / 4) * GW + x / 4] != bestTag) continue; float v = fr[y * TW + x] - g * bg[y * TW + x]; if (std::fabs(v) <= thr + 4) continue;
    float e = sine_of_elevation(x + 0.5f, y + 0.5f, up); if (e > -0.004f) continue; ++below; int q = (int)((std::asin(e < -1 ? -1 : e) / RAD + 90) * 4); ++low[q < 0 ? 0 : q > 360 ? 360 : q];                                 // quarter-degree steps, 0 = straight down
    if (x < 3 || y < 3 || x >= TW - 3 || y >= TH - 3) ++edge;
  }
  int need = (int)(std::sqrt((float)best) * 4 / 12) + 1, q = 0; if (below < need * 2) { r.verdict = Verdict::ABOVE; return r; } while (q < 360 && low[q] + low[q + 1] < need) ++q;
  float e = std::sin((q * 0.25f + 0.125f - 90) * RAD), far = ground_range(e, c.lens_height_m); r.range_m = far;
  if (r.cells > GH * GW / 6 && edge > need) r.verdict = Verdict::TOO_NEAR;                                                   // fills a sixth of the picture and runs out of it: right in front of the window
  else if (far < 0 || far > c.max_range_m) r.verdict = Verdict::TOO_FAR; else if (c.lens_height_m / -e < c.min_range_m) r.verdict = Verdict::TOO_NEAR; else r.verdict = Verdict::OK;
  return r;
}

// ---------------------------------------------------------------- sway and twist
struct Turn { float m[3][3]; };
static Turn times(const Turn& a, const Turn& b) { Turn r; for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) r.m[i][j] = a.m[i][0] * b.m[0][j] + a.m[i][1] * b.m[1][j] + a.m[i][2] * b.m[2][j]; return r; }
static Turn about(Vec w) {                                    // rotation vector -> matrix
  float a = std::sqrt(w.x * w.x + w.y * w.y + w.z * w.z), s = a > 1e-6f ? std::sin(a) / a : 1, c = a > 1e-6f ? (1 - std::cos(a)) / (a * a) : 0.5f;
  return Turn{{{1 - c * (w.y * w.y + w.z * w.z), c * w.x * w.y - s * w.z, c * w.x * w.z + s * w.y}, {c * w.x * w.y + s * w.z, 1 - c * (w.x * w.x + w.z * w.z), c * w.y * w.z - s * w.x}, {c * w.x * w.z - s * w.y, c * w.y * w.z + s * w.x, 1 - c * (w.x * w.x + w.y * w.y)}}};
}
static struct Tables { float k[332], c[332], q[513]; bool ready = false; } T;      // by pixel radius: sin(a)/radius and cos(a);  by cosine: radius per unit of sideways direction
static void tables() {
  if (T.ready) return; for (int i = 0; i < 332; ++i) { float a = i / FOCAL; T.k[i] = i ? std::sin(a) / i : 1 / FOCAL; T.c[i] = std::cos(a); }
  for (int i = 0; i <= 512; ++i) { float c = -0.28f + 1.28f * i / 512, s = std::sqrt(1 - c * c); T.q[i] = s > 1e-3f ? FOCAL * std::acos(c) / s : FOCAL; } T.ready = true;
}
struct Move { Turn turn; float a, b; };                        // the turn, and how many metres the camera moved sideways along the two level directions e1 and e2
static Vec Up, E1, E2; static float Height;
static inline bool look(const Move& R, float x, float y, float& X, float& Y) {     // thumbnail pixel (from the middle, y up) now -> where the same thing was in the background
  float r = std::sqrt(x * x + y * y); int i = (int)r; if (i > 330) return false; float f = r - i, k = T.k[i] + f * (T.k[i + 1] - T.k[i]), z = T.c[i] + f * (T.c[i + 1] - T.c[i]), vx = x * k, vy = y * k, down = -(vx * Up.x + vy * Up.y + z * Up.z);
  if (down > 0.05f) { float m = down / Height, p = R.a * m, q = R.b * m; vx += p * E1.x + q * E2.x; vy += p * E1.y + q * E2.y; z += p * E1.z + q * E2.z; m = 1 / std::sqrt(vx * vx + vy * vy + z * z); vx *= m; vy *= m; z *= m; }   // the ground is taken to be flat, 'Height' below the lens
  const auto& M = R.turn.m; float c = M[2][0] * vx + M[2][1] * vy + M[2][2] * z, t = (c + 0.28f) * 400; int j = (int)t; if (t < 0 || j > 511) { if (c < 0.99f) return false; j = 511; t = 512; } float q = T.q[j] + (t - j) * (T.q[j + 1] - T.q[j]);
  X = q * (M[0][0] * vx + M[0][1] * vy + M[0][2] * z); Y = q * (M[1][0] * vx + M[1][1] * vy + M[1][2] * z); return true;
}
static uint16_t *evenA, *evenB;                               // the same cells with slow brightness changes taken out, because the lamp turns with the camera
static void even(const uint16_t c[GH][GW], uint16_t* out) {
  for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) { int s = 0, n = 0; for (int j = y - 6; j <= y + 6; j += 3) for (int i = x - 6; i <= x + 6; i += 3) if (i >= 0 && j >= 0 && i < GW && j < GH) { s += c[j][i]; ++n; } int v = 1600 * c[y][x] / (s / n + 200); out[y * GW + x] = v > 4080 ? 4080 : v; }
}
static bool find(const Move& R, int x, int y, int& i, int& j, float& u, float& v) {
  float X, Y; if (!look(R, x * 4 + 2 - TW / 2, TH / 2 - y * 4 - 2, X, Y)) return false; X = (X + TW / 2 - 2) / 4; Y = (TH / 2 - Y - 2) / 4; if (X < 0 || Y < 0) return false; i = (int)X; j = (int)Y; u = X - i; v = Y - j; return i < GW - 1 && j < GH - 1 && !(burnt[y][x] & 1) && !((burnt[j][i] | burnt[j + 1][i + 1]) & 2);
}
static float mix(const uint16_t* b, float u, float v) { return (b[0] * (1 - u) + b[1] * u) * (1 - v) + (b[GW] * (1 - u) + b[GW + 1] * u) * v; }
static bool difference(const Move& R, int x, int y, float& d) { int i, j; float u, v; if (!find(R, x, y, i, j, u, v)) return false; d = (evenA[y * GW + x] - mix(evenB + j * GW + i, u, v)) / 16; return true; }      // cell of the frame minus the turned background, in grey levels
static float misfit(const Move& R, int step) { float s = 0; int n = 0; for (int y = 1; y < GH; y += step) for (int x = 1; x < GW; x += step) { float d; if (difference(R, x, y, d)) { d = std::fabs(d); s += d / (1 + d / 12); ++n; } } return n > 400 ? s / n : 1e9f; }      // big differences count little: that may be the animal
static bool solve(float* H, int n) {                          // n equations with the right-hand side in column n; the answer ends up in column n
  for (int i = 0; i < n; ++i) { float v = H[i * (n + 1) + i]; if (std::fabs(v) < 1e-9f) return false; for (int j = i; j <= n; ++j) H[i * (n + 1) + j] /= v; for (int k = 0; k < n; ++k) if (k != i) { v = H[k * (n + 1) + i]; for (int j = i; j <= n; ++j) H[k * (n + 1) + j] -= v * H[i * (n + 1) + j]; } } return true;
}
constexpr int TERMS = 10;
static void terms(float u, float v, float f[TERMS]) { f[0] = 1; f[1] = u; f[2] = v; f[3] = u * u; f[4] = u * v; f[5] = v * v; f[6] = u * f[3]; f[7] = v * f[3]; f[8] = u * f[5]; f[9] = v * f[5]; }
static void shade(const Move& R, float g, float q[TERMS]) {       // the lamp turns with the camera, so the light on the ground has shifted: fit a smooth brightness change over the picture, ignoring what does not fit (the animal)
  q[0] = g; for (int i = 1; i < TERMS; ++i) q[i] = 0; static float H[TERMS][TERMS + 1];
  for (int round = 0; round < 4; ++round) {
    memset(H, 0, sizeof H); for (int y = 1; y < GH; y += 2) for (int x = 1; x < GW; x += 2) {
      int i0, j0; float s, t; if (!find(R, x, y, i0, j0, s, t)) continue; float a = cellA[y][x] / 16.0f, b = mix(&cellB[j0][i0], s, t) / 16, f[TERMS], e = a; terms((x - GW / 2) / 64.0f, (y - GH / 2) / 64.0f, f); for (int i = 0; i < TERMS; ++i) e -= q[i] * f[i] * b;
      float w = 1 / (1 + e * e / (round < 2 ? 200 : 60)); for (int i = 0; i < TERMS; ++i) { for (int j = 0; j < TERMS; ++j) H[i][j] += w * f[i] * f[j] * b * b; H[i][TERMS] += w * f[i] * b * a; } }
    for (int i = 0; i < TERMS; ++i) H[i][i] = H[i][i] * 1.0005f + 1; if (!solve(&H[0][0], TERMS)) return; for (int i = 0; i < TERMS; ++i) q[i] = H[i][TERMS];
  }
}
bool steady(const uint8_t* fr, const uint8_t* bg, Vec up, float height, uint8_t* out, float turn[3]) {
  tables(); turn[0] = turn[1] = turn[2] = 0; double sa = 0, sb = 0; cells(fr, bg); evenA = (uint16_t*)(out + TW * TH); evenB = evenA + GW * GH; even(cellA, evenA); even(cellB, evenB); for (int y = 0; y < GH; ++y) for (int x = 0; x < GW; ++x) if (!burnt[y][x]) { sa += cellA[y][x]; sb += cellB[y][x]; }
  float g = sb > 0 ? (float)(sa / sb) : 1; if (g < 0.33f) g = 0.33f; if (g > 3) g = 3;
  Up = up; Height = height; E1 = std::fabs(up.x) < 0.6f ? unit({0, up.z, -up.y}) : unit({-up.z, 0, up.x}); E2 = {up.y * E1.z - up.z * E1.y, up.z * E1.x - up.x * E1.z, up.x * E1.y - up.y * E1.x};
  Move R{about({0, 0, 0}), 0, 0}; const float still = misfit(R, 2); if (still > 1e8f) return false; float best = misfit(R, 3); Move first = R;
  for (int a = -14; a <= 14; ++a) {                           // a hanging camera mostly twists about its cord and swings a little
    Turn twist = about({up.x * a * RAD, up.y * a * RAD, up.z * a * RAD}); for (int i = -1; i <= 1; ++i) for (int j = -1; j <= 1; ++j) { float u = i * 2 * RAD, v = j * 2 * RAD; Move q{times(twist, about({E1.x * u + E2.x * v, E1.y * u + E2.y * v, E1.z * u + E2.z * v})), 0, 0}; float m = misfit(q, 3); if (m < best) { best = m; first = q; } }
  }
  R = first; best = misfit(R, 2);
  for (int round = 0; round < 10; ++round) {                  // then everything together, by least squares
    constexpr float e = 0.008f; const Move P[5] = {{times(about({e, 0, 0}), R.turn), R.a, R.b}, {times(about({0, e, 0}), R.turn), R.a, R.b}, {times(about({0, 0, e}), R.turn), R.a, R.b}, {R.turn, R.a + e, R.b}, {R.turn, R.a, R.b + e}}; static float H[5][6]; memset(H, 0, sizeof H);
    for (int y = 1; y < GH; y += 2) for (int x = 1; x < GW; x += 2) {
      float d, p[5]; if (!difference(R, x, y, d)) continue; bool in = true; for (int i = 0; i < 5 && in; ++i) in = difference(P[i], x, y, p[i]); if (!in) continue;
      float w = 1 / (1 + d * d / 100); for (float& q : p) q = (q - d) / e; for (int i = 0; i < 5; ++i) { for (int j = 0; j < 5; ++j) H[i][j] += w * p[i] * p[j]; H[i][5] -= w * p[i] * d; } }
    for (int i = 0; i < 5; ++i) H[i][i] = H[i][i] * 1.01f + 1; if (!solve(&H[0][0], 5)) break;
    Vec w{H[0][5], H[1][5], H[2][5]}; float n = std::sqrt(w.x * w.x + w.y * w.y + w.z * w.z); if (n > 0.05f) { w.x *= 0.05f / n; w.y *= 0.05f / n; w.z *= 0.05f / n; } auto lim = [](float v, float m) { return v < -m ? -m : v > m ? m : v; };
    Move q{times(about(w), R.turn), lim(R.a + lim(H[3][5], 0.05f), 0.3f), lim(R.b + lim(H[4][5], 0.05f), 0.3f)}; float m = misfit(q, 2); if (m >= best) break; bool done = best - m < 0.004f * best; best = m; R = q; if (done) break;
  }
  if (best > still * 0.97f) return false;
  const auto& M = R.turn.m; turn[0] = 0.5f * (M[2][1] - M[1][2]) / RAD; turn[1] = 0.5f * (M[0][2] - M[2][0]) / RAD; turn[2] = 0.5f * (M[1][0] - M[0][1]) / RAD;
  float q[TERMS]; shade(R, g, q);
  for (int y = 0; y < TH; ++y) for (int x = 0; x < TW; ++x) {
    float u = (x - TW / 2) / 256.0f, v = (y - TH / 2) / 256.0f, m = q[0] + u * (q[1] + u * (q[3] + q[6] * u + q[7] * v) + v * (q[4] + q[8] * v)) + v * (q[2] + v * (q[5] + q[9] * v)); if (m < 0.2f) m = 0.2f; if (m > 5) m = 5;
    float X, Y; int k = y * TW + x; if (look(R, x + 0.5f - TW / 2, TH / 2 - y - 0.5f, X, Y)) { X += TW / 2 - 0.5f; Y = TH / 2 - Y - 0.5f; int i = (int)X, j = (int)Y; if (X >= 0 && Y >= 0 && i < TW - 1 && j < TH - 1) { int s = (int)((X - i) * 256), t = (int)((Y - j) * 256); const uint8_t* b = bg + j * TW + i; if (b[0] > 246 && fr[k] > 160) { out[k] = fr[k]; continue; } float n = m * ((b[0] * (256 - s) + b[1] * s) * (256 - t) + (b[TW] * (256 - s) + b[TW + 1] * s) * t) / 65536 + 0.5f; out[k] = n > 255 ? 255 : (uint8_t)n; continue; } }
    out[k] = fr[k];                                           // this strip was outside the old picture: nothing to compare with
  }
  return true;
}
Reading govern_steady(const uint8_t* fr, const uint8_t* bg, Vec up, const Config& c, uint8_t* scratch, float turn[3]) {
  turn[0] = turn[1] = turn[2] = 0; Reading r = govern(fr, bg, up, c); if (!c.steady || (r.cells < c.min_cells && r.verdict != Verdict::VIEW_CHANGED) || !steady(fr, bg, up, c.canopy ? 1000 : c.lens_height_m, scratch, turn)) return r; return govern(fr, scratch, up, c, true);
}
bool accepted(const Reading& r, int cam, uint8_t trig, const Config& c) { return r.verdict == Verdict::OK || (r.verdict == Verdict::ABOVE && c.accept_above && (trig >> cam & 1) && r.cells >= 2 * c.min_cells); }
int decide(const Reading r[NODES], uint8_t valid, uint8_t trig, const Config& c) {                                          // accepted beats rejected, then the camera whose sensor fired, then the bigger blob
  int best = -1; long bs = -1; for (int k = 0; k < NODES; ++k) if (valid >> k & 1) { long s = (accepted(r[k], k, trig, c) ? 1000000L : 0) + (trig >> k & 1 ? 100000L : 0) + r[k].cells; if (s > bs) { bs = s; best = k; } } return best;
}

// ---------------------------------------------------------------- capture plan and gates
int plan(int first, bool night, int at_once, uint8_t p[NODES]) {
  if (first < 0 || first >= NODES) first = 0; if (!night) { p[0] = (1 << NODES) - 1; return 1; }                           // daylight: all six shutters together
  int seq[NODES] = {first}, n = 1; if (first < 4) for (int k : {(first + 1) % 4, (first + 3) % 4, 5, (first + 2) % 4, 4}) seq[n++] = k; else for (int k : {0, 1, 2, 3, 9 - first}) seq[n++] = k;   // its neighbours next, then below, far side and above
  if (at_once < 2) { for (int i = 0; i < NODES; ++i) p[i] = 1 << seq[i]; return NODES; }
  auto pair = [](int k) { return k < 4 ? (1 << k | 1 << ((k + 2) % 4)) : 0x30; }; int m = 0, seen = 0; for (int i = 0; i < NODES; ++i) if (!(seen >> seq[i] & 1)) { p[m++] = pair(seq[i]); seen |= pair(seq[i]); } return m;   // opposite cameras together, their lamps do not disturb each other
}
int pick_camera(const uint8_t pir[NODES], uint8_t alive, int last) {
  int best = -1, bs = 0; for (int k = 0; k < NODES; ++k) { if (!(alive >> k & 1)) continue; int s = 2 * ((pir[k] & 1) + (pir[k] >> 1 & 1)); if (k < 4 && s) for (int n : {(k + 1) % 4, (k + 3) % 4}) s += pir[n] ? 1 : 0; if (s > bs || (s && s == bs && k == last)) { bs = s; best = k; } } return best;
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
static int month_days(int y, int m) { static const int D[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31}; return D[m - 1] + (m == 2 && y % 4 == 0); }
Clock later(Clock k, uint32_t n) { n += k.h * 3600 + k.mi * 60 + k.s; k.h = n / 3600 % 24; k.mi = n / 60 % 60; k.s = n % 60; for (n /= 86400; n; --n) if (++k.d > month_days(k.y, k.mo)) { k.d = 1; if (++k.mo > 12) { k.mo = 1; ++k.y; } } return k; }
bool valid(const Clock& k) { if (k.y < 2025 || k.y > 2099 || k.mo < 1 || k.mo > 12 || k.h < 0 || k.h > 23 || k.mi < 0 || k.mi > 59 || k.s < 0 || k.s > 59) return false; return k.d >= 1 && k.d <= month_days(k.y, k.mo); }
bool parse_clock(const char* s, Clock& k) { Clock c{}; if (sscanf(s, "%d-%d-%d %d:%d:%d", &c.y, &c.mo, &c.d, &c.h, &c.mi, &c.s) != 6 || !valid(c)) return false; k = c; return true; }
int image_path(char* o, size_t n, const char* site, const Clock& k, int cam, int b, bool ok) { return snprintf(o, n, "/%s/%04d%02d%02d/%02d%02d%02d_B%d_%c_C%d.jpg", site, k.y, k.mo, k.d, k.h, k.mi, k.s, b, ok ? 'A' : 'R', cam + 1); }
int log_line(char* o, size_t n, const Clock& k, const char* src, uint16_t m, int cam, const Reading& r, int files, uint32_t f, uint32_t cy, float t, Vec u, float sway) { return snprintf(o, n, "%04d-%02d-%02d,%02d:%02d:%02d,%s,%u,C%d,%s,%.2f,%d,%.1f,%d,%lu,%lu,%.1f,%.3f,%.3f,%.3f,%.1f\n", k.y, k.mo, k.d, k.h, k.mi, k.s, src, m, cam + 1, verdict_name(r.verdict), r.range_m, r.cells, r.sharp, files, (unsigned long)f, (unsigned long)cy, t, u.x, u.y, u.z, sway); }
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
