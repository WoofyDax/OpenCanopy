// The talk between the six boards.  Two wires: the lead board speaks on A, the board it asks answers on B.  Every packet carries a checksum; whatever is damaged or missing is asked for again.
#pragma once
#include <cstddef>
#include <cstdint>
namespace oc {
enum Msg : uint8_t { POLL = 'P', STATE = 's', SETUP = 'T', GO = 'G', ASK = 'R', RESULT = 'r', DATA_REQ = 'D', DATA = 'd', SLEEP = 'Z', NAP = 'N', FW_BEGIN = 'U', FW_DATA = 'u', FW_END = 'V', ACK = 'k', NAK = 'n' };
constexpr int MAX_PAYLOAD = 1028, OVERHEAD = 9;             // A5 5A dst type seq len(2) payload crc(2); 1028 = 4 bytes of offset + 1024 bytes of picture
constexpr uint8_t ALL = 0xFF;
struct Packet { uint8_t dst, type, seq; uint16_t len; uint8_t data[MAX_PAYLOAD]; };
uint16_t crc16(const uint8_t* p, size_t n, uint16_t c = 0xFFFF);
size_t pack(uint8_t* out, uint8_t dst, uint8_t type, uint8_t seq, const void* data, uint16_t len);   // returns the number of bytes to send
class Parser {                                              // feed it bytes in any lumps; returns true when a complete, undamaged packet is ready
 public:
  bool push(uint8_t b); const Packet& packet() const { return p_; } uint32_t damaged = 0;
 private:
  Packet p_{}; uint8_t h_[7] = {}; int n_ = 0; uint8_t c_[2] = {};
};
class Gather {                                              // puts one picture back together from numbered 1 kB pieces and says what is still missing
 public:
  void begin(uint8_t* dst, uint32_t total) { dst_ = dst; total_ = total; got_ = 0; for (auto& w : have_) w = 0; }
  bool add(const Packet& d); bool done() const { return got_ >= pieces(); } uint32_t pieces() const { return (total_ + 1023) / 1024; }
  bool missing(uint32_t& offset, uint32_t& length, uint32_t most) const;   // first gap, at most 'most' bytes long
 private:
  uint8_t* dst_ = nullptr; uint32_t total_ = 0, got_ = 0, have_[128] = {};   // up to 4 MB
};
}  // namespace oc
