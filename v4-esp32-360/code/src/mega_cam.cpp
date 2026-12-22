#include "mega_cam.h"
void MegaCam::wr(uint8_t reg, uint8_t v) { bus_->beginTransaction(spi_); digitalWrite(cs_, LOW); bus_->transfer(reg | 0x80); bus_->transfer(v); digitalWrite(cs_, HIGH); bus_->endTransaction(); delay(1); }
uint8_t MegaCam::rd(uint8_t reg) { bus_->beginTransaction(spi_); digitalWrite(cs_, LOW); bus_->transfer(reg & 0x7F); bus_->transfer(0); uint8_t v = bus_->transfer(0); digitalWrite(cs_, HIGH); bus_->endTransaction(); return v; }
bool MegaCam::idle(uint32_t t) { uint32_t s = millis(); while ((rd(0x44) & 0x03) != 0x02) { if (millis() - s > t) return false; delay(2); } return true; }
bool MegaCam::begin() {
  ok = false; mode_ = 0xFF; wr(0x07, 1 << 6); if (!idle(2000)) return false;
  id_ = rd(0x40); if (id_ == 0x00 || id_ == 0xFF) return false;   // nothing on the bus reads as all zeros or all ones
  wr(0x0A, 0x78); if (!idle()) return false;
  wr(0x20, 0x01); if (!idle()) return false;                      // JPEG
  return ok = set_mode(QXGA);
}
bool MegaCam::set_mode(Mode m) { if (mode_ == m) return true; wr(0x21, m); if (!idle()) return false; mode_ = m; return true; }
void MegaCam::trigger() { wr(0x04, 0x01); wr(0x04, 0x02); first_ = true; }
bool MegaCam::wait_done(uint32_t t) { uint32_t s = millis(); while (!(rd(0x44) & 0x04)) { if (millis() - s > t) return false; delay(1); } return true; }
uint32_t MegaCam::length() { return (uint32_t)rd(0x45) | (uint32_t)rd(0x46) << 8 | (uint32_t)rd(0x47) << 16; }
void MegaCam::read(uint8_t* d, uint32_t n) {
  bus_->beginTransaction(spi_); digitalWrite(cs_, LOW); bus_->transfer(0x3C); if (first_) { bus_->transfer(0); first_ = false; }
  bus_->transferBytes(nullptr, d, n); digitalWrite(cs_, HIGH); bus_->endTransaction();
}
