#include "oc_link.h"
#include <cstring>
namespace oc {
uint16_t crc16(const uint8_t* p, size_t n, uint16_t c) { static uint16_t T[256]; static bool ready = false; if (!ready) { for (int i = 0; i < 256; ++i) { uint16_t v = i << 8; for (int k = 0; k < 8; ++k) v = v & 0x8000 ? v << 1 ^ 0x1021 : v << 1; T[i] = v; } ready = true; } while (n--) c = c << 8 ^ T[(c >> 8 ^ *p++) & 0xFF]; return c; }
size_t pack(uint8_t* o, uint8_t dst, uint8_t type, uint8_t seq, const void* d, uint16_t n) {
  if (n > MAX_PAYLOAD) return 0; o[0] = 0xA5; o[1] = 0x5A; o[2] = dst; o[3] = type; o[4] = seq; o[5] = n; o[6] = n >> 8; if (n) memcpy(o + 7, d, n); uint16_t c = crc16(o + 2, 5 + n); o[7 + n] = c; o[8 + n] = c >> 8; return n + OVERHEAD;
}
bool Parser::push(uint8_t b) {
  if (n_ == 0) { if (b == 0xA5) { h_[0] = b; n_ = 1; } return false; }
  if (n_ == 1) { if (b == 0x5A) { h_[1] = b; n_ = 2; } else n_ = b == 0xA5 ? 1 : 0; return false; }
  if (n_ < 7) { h_[n_++] = b; if (n_ == 7) { p_.dst = h_[2]; p_.type = h_[3]; p_.seq = h_[4]; p_.len = h_[5] | h_[6] << 8; if (p_.len > MAX_PAYLOAD) { ++damaged; n_ = 0; } } return false; }
  int i = n_++ - 7; if (i < p_.len) { p_.data[i] = b; return false; } c_[i - p_.len] = b; if (i - p_.len == 0) return false; n_ = 0;
  uint16_t want = crc16(p_.data, p_.len, crc16(h_ + 2, 5)); if (want == (c_[0] | c_[1] << 8)) return true; ++damaged; return false;
}
bool Gather::add(const Packet& d) {
  if (d.type != DATA || d.len < 5) return false; uint32_t off; memcpy(&off, d.data, 4); uint32_t n = d.len - 4, k = off / 1024; if (off % 1024 || k >= pieces() || k >= 4096) return false; uint32_t want = total_ - off < 1024 ? total_ - off : 1024; if (n != want) return false;
  if (!(have_[k / 32] >> (k % 32) & 1)) { memcpy(dst_ + off, d.data + 4, n); have_[k / 32] |= 1u << (k % 32); ++got_; } return true;
}
bool Gather::missing(uint32_t& off, uint32_t& len, uint32_t most) const {
  uint32_t n = pieces(), k = 0; auto has = [&](uint32_t i) { return have_[i / 32] >> (i % 32) & 1; }; while (k < n && has(k)) ++k; if (k == n) return false; uint32_t e = k; while (e < n && !has(e) && (e - k + 1) * 1024 <= most) ++e;
  off = k * 1024; len = (e == n ? total_ : e * 1024) - off; return true;
}
}  // namespace oc
