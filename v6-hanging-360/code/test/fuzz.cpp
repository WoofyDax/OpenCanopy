#include "oc_core.h"
#include "oc_link.h"
#include <cstdio>
#include <cstring>
#include <random>
#include <vector>
using namespace oc;
int main() {
  std::mt19937 r(5); Parser p; long ok = 0, cfgs = 0, frames = 0;
  std::vector<uint8_t> img(1 << 20), out(1 << 20); for (auto& b : img) b = r();
  for (int k = 0; k < 400000; ++k) {                          // random junk mixed with damaged real packets
    uint8_t buf[MAX_PAYLOAD + OVERHEAD]; size_t n; if (r() % 3) { uint16_t len = r() % (MAX_PAYLOAD + 1); std::vector<uint8_t> d(len ? len : 1); for (auto& b : d) b = r(); n = pack(buf, r(), r(), r(), d.data(), len); if (r() % 2) buf[r() % n] ^= 1 << r() % 8; } else { n = r() % sizeof buf; for (size_t i = 0; i < n; ++i) buf[i] = r() % 4 ? r() : 0xA5; }
    static Gather g; if (k % 50 == 0) g.begin(out.data(), 1 + r() % out.size());
    for (size_t i = 0; i < n; ++i) if (p.push(buf[i])) { ++ok; Packet q = p.packet(); q.type = DATA; g.add(q); uint32_t o, l; if (g.missing(o, l, 16384) && (o + l > out.size() || l > 16384 || !l)) return printf("bad gap\n"), 1; }
  }
  const char* keys[] = {"site", "burst", "max_range_m", "min_range_m", "lens_height_m", "tilt_turn", "check_min", "junk", "cooldown_s", "=", "#", "\n\n", "min_cells"}; const char* vals[] = {"=1", "=", "=nan", "=inf", "=-1e99", "= 5 ", "=0x10", "=99999999999", "=abcdefghijklmnopqrstuvwxyz", "==3", "=1\r", "=3.5", "=270"};
  for (int k = 0; k < 200000; ++k) { std::string s; for (int i = r() % 9; i >= 0; --i) { s += keys[r() % 13]; s += vals[r() % 13]; if (r() % 5) s += "\n"; if (r() % 40 == 0) s += std::string(r() % 300, 'x'); } Config c; parse_config(s.c_str(), c); ++cfgs; if (!(c.max_range_m > c.min_range_m) || c.burst < 1 || c.burst > 5 || c.min_cells < 1 || strlen(c.site) > 16 || !c.site[0] || c.check_min < 1 || c.tilt_turn % 90) return printf("bad config from:\n%s\n", s.c_str()), 1; }
  std::vector<uint8_t> a(TW * TH), b(TW * TH), sc(SCRATCH + 64, 0x77); Config c;
  for (int k = 0; k < 400; ++k) { int m = r() % 5; for (int i = 0; i < TW * TH; ++i) { a[i] = m == 0 ? 0 : m == 1 ? 255 : m == 2 ? r() : (i / 7 + k) % 256; b[i] = m == 3 ? 255 : m == 4 ? r() : (i / 5) % 256; } std::normal_distribution<float> G; Vec u = unit({G(r), G(r), G(r)}); c.canopy = r() % 2; c.lens_height_m = .05f + r() % 100 / 10.f; float t[3]; Reading q = govern_steady(a.data(), b.data(), u, c, sc.data(), t); if (!(q.sharp >= 0) || q.cells < 0 || q.cells > GW * GH || !(t[0] == t[0])) return printf("bad reading\n"), 1; for (int i = 0; i < 64; ++i) if (sc[SCRATCH + i] != 0x77) return printf("wrote past the scratch memory\n"), 1; ++frames; }
  for (uint32_t k = 0; k < 200000; ++k) if (!valid(later({2025, 1, 1, 0, 0, 0}, r() % (3650u * 86400)))) return printf("bad date\n"), 1;
  printf("junk on the wire: %ld undamaged packets understood, %u rejected; %ld junk settings files; %ld extreme picture pairs; no undefined behaviour, nothing out of range\n", ok, p.damaged, cfgs, frames);
}
