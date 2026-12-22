#pragma once
// Small driver for the Arducam Mega SPI camera.  Register map and command sequence follow Arducam's MIT-licensed Arducam_Mega library
// (https://github.com/ArduCAM/Arducam_Mega).  Differences: works on any SPI bus, trigger and read-out are separate calls, every wait has a timeout.
#include <Arduino.h>
#include <SPI.h>
class MegaCam {
 public:
  enum Mode : uint8_t { HD = 0x04, QXGA = 0x08 };                 // 1280x720, 2048x1536
  void attach(SPIClass* bus, int cs) { bus_ = bus; cs_ = cs; pinMode(cs, OUTPUT); digitalWrite(cs, HIGH); }
  bool begin();                                                   // reset, check the sensor answers, JPEG at full resolution
  bool set_mode(Mode m);
  void trigger();                                                 // clears the frame buffer and starts one exposure
  bool wait_done(uint32_t timeout_ms);
  uint32_t length();                                              // bytes of the frame held inside the camera
  void read(uint8_t* dst, uint32_t n);                            // next n bytes
  void low_power(bool on) { wr(0x02, on ? 0x07 : 0x05); }
  uint8_t sensor_id() const { return id_; }
  bool ok = false;
 private:
  void wr(uint8_t reg, uint8_t v); uint8_t rd(uint8_t reg); bool idle(uint32_t timeout_ms = 1500);
  SPIClass* bus_ = nullptr; int cs_ = -1; uint8_t id_ = 0, mode_ = 0xFF; bool first_ = true;
  SPISettings spi_{8000000, MSBFIRST, SPI_MODE0};                 // 8 MHz is the maker's limit
};
