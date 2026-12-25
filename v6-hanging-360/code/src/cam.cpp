#include "cam.h"
#include "pins.h"
bool cam_ok = false; static bool five = false, turned = false;    // five: an OV5640 is plugged in, otherwise an OV2640
static sensor_t* sen() { return esp_camera_sensor_get(); }
static constexpr int LINES_5640 = 984, LINES_2640 = 416;          // OV5640: 984 of 57 us = 56 ms.  OV2640: 416 of 96.1 us = 40 ms, its pixels are 2.5 times bigger and need less time
static bool start(framesize_t size) {
  camera_config_t c = {}; c.pin_pwdn = -1; c.pin_reset = -1; c.pin_xclk = CAM_XCLK; c.pin_sccb_sda = CAM_SDA; c.pin_sccb_scl = CAM_SCL; c.pin_vsync = CAM_VSYNC; c.pin_href = CAM_HREF; c.pin_pclk = CAM_PCLK;
  c.pin_d0 = CAM_D[0]; c.pin_d1 = CAM_D[1]; c.pin_d2 = CAM_D[2]; c.pin_d3 = CAM_D[3]; c.pin_d4 = CAM_D[4]; c.pin_d5 = CAM_D[5]; c.pin_d6 = CAM_D[6]; c.pin_d7 = CAM_D[7];
  c.xclk_freq_hz = 20000000; c.ledc_timer = LEDC_TIMER_0; c.ledc_channel = LEDC_CHANNEL_0; c.pixel_format = PIXFORMAT_JPEG; c.frame_size = size; c.jpeg_quality = 10; c.fb_count = 2; c.fb_location = CAMERA_FB_IN_PSRAM; c.grab_mode = CAMERA_GRAB_LATEST;
  for (int i = 0; i < 3; ++i) { if (esp_camera_init(&c) == ESP_OK) return true; delay(150); } return false;
}
bool cam_begin() {
  if (cam_ok) esp_camera_deinit(); cam_ok = start(FRAMESIZE_UXGA); if (!cam_ok) return false; five = sen()->id.PID == OV5640_PID;
  if (five) { esp_camera_deinit(); cam_ok = start(FRAMESIZE_QXGA); if (!cam_ok) return false; }
  if (!five && sen()->id.PID != OV2640_PID) Serial.printf("unknown camera: %04X\n", sen()->id.PID);
  cam_flip(turned); sen()->set_whitebal(sen(), 1); cam_day(); return true;
}
const char* cam_name() { return !cam_ok ? "none" : five ? "OV5640" : "OV2640"; }
void cam_flip(bool t) { turned = t; if (cam_ok) { sen()->set_vflip(sen(), t); sen()->set_hmirror(sen(), t); } }
void cam_sleep() { if (cam_ok) five ? sen()->set_reg(sen(), 0x3008, 0xFF, 0x42) : sen()->set_reg(sen(), 0x109, 0x10, 0x10); }      // OV2640: register 09 of the sensor bank, bit 4 = standby
void cam_wake() { if (cam_ok) five ? sen()->set_reg(sen(), 0x3008, 0xFF, 0x02) : sen()->set_reg(sen(), 0x109, 0x10, 0x00); }
void cam_day() { if (!cam_ok) return; sen()->set_exposure_ctrl(sen(), 1); sen()->set_gain_ctrl(sen(), 1); }
void cam_night(float g) { if (!cam_ok) return; sensor_t* s = sen(); s->set_exposure_ctrl(s, 0); s->set_gain_ctrl(s, 0); s->set_aec_value(s, five ? LINES_5640 : LINES_2640); s->set_agc_gain(s, (int)lroundf(g) - !five); }      // the OV2640 driver counts gains from 0 = once
uint32_t cam_night_us() { return five ? 57000 : 41000; }
bool cam_dark(int mean) {                                 // the gain that the sensor has chosen for itself.  OV5640: 350A/350B in sixteenths.  OV2640: register 00, the upper four bits double it, the lower four are sixteenths; its ceiling is 8
  if (!cam_ok) return false; int g; if (five) g = (sen()->get_reg(sen(), 0x350A, 0x03) << 8 | sen()->get_reg(sen(), 0x350B, 0xFF)) >> 4; else { int r = sen()->get_reg(sen(), 0x100, 0xFF); g = 16 + (r & 15); for (int b = 4; b < 8; ++b) if (r >> b & 1) g *= 2; g >>= 4; }
  return g >= (five ? 12 : 7) && mean < 40;
}
bool cam_fit(size_t n) {
  static int q = 10; const size_t room = five ? 629000 : 384000; int w = !n ? q + 8 : n > room / 5 * 4 ? q + 3 : n < room / 2 ? q - 1 : q; w = w < 10 ? 10 : w > 34 ? 34 : w; bool changed = w > q; if (cam_ok && w != q) sen()->set_quality(sen(), w); q = w; return !changed;
}
bool cam_small(bool hd) { if (!cam_ok) return false; bool ok = sen()->set_framesize(sen(), hd ? FRAMESIZE_HD : five ? FRAMESIZE_QXGA : FRAMESIZE_UXGA) == 0; cam_flip(turned); return ok; }
camera_fb_t* cam_frame_after(int64_t t0, uint32_t ms) {
  if (!cam_ok) return nullptr; int64_t end = esp_timer_get_time() + ms * 1000LL;
  while (esp_timer_get_time() < end) {
    camera_fb_t* f = esp_camera_fb_get(); if (!f) continue; int64_t t = f->timestamp.tv_sec * 1000000LL + f->timestamp.tv_usec;
    if (t >= t0 && f->len > 1000 && f->buf[0] == 0xFF && f->buf[1] == 0xD8) return f; esp_camera_fb_return(f);
  }
  return nullptr;
}
