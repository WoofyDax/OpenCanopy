#include "cam.h"
#include "pins.h"
bool cam_ok = false; static bool flipped = false; static constexpr int NIGHT_LINES = 984;       // 984 lines are about 56 ms at full size with a 20 MHz clock
bool cam_begin(bool upside) {
  camera_config_t c = {}; c.pin_pwdn = -1; c.pin_reset = -1; c.pin_xclk = CAM_XCLK; c.pin_sccb_sda = CAM_SDA; c.pin_sccb_scl = CAM_SCL; c.pin_vsync = CAM_VSYNC; c.pin_href = CAM_HREF; c.pin_pclk = CAM_PCLK;
  c.pin_d0 = CAM_D[0]; c.pin_d1 = CAM_D[1]; c.pin_d2 = CAM_D[2]; c.pin_d3 = CAM_D[3]; c.pin_d4 = CAM_D[4]; c.pin_d5 = CAM_D[5]; c.pin_d6 = CAM_D[6]; c.pin_d7 = CAM_D[7];
  c.xclk_freq_hz = 20000000; c.ledc_timer = LEDC_TIMER_0; c.ledc_channel = LEDC_CHANNEL_0; c.pixel_format = PIXFORMAT_JPEG; c.frame_size = FRAMESIZE_QXGA; c.jpeg_quality = 10; c.fb_count = 2; c.fb_location = CAMERA_FB_IN_PSRAM; c.grab_mode = CAMERA_GRAB_LATEST;
  if (cam_ok) esp_camera_deinit(); cam_ok = false; for (int i = 0; i < 3 && !cam_ok; ++i) { cam_ok = esp_camera_init(&c) == ESP_OK; if (!cam_ok) delay(150); } if (!cam_ok) return false;
  sensor_t* s = esp_camera_sensor_get(); if (s->id.PID != OV5640_PID) Serial.printf("camera is not an OV5640: %04X\n", s->id.PID);
  flipped = upside; s->set_vflip(s, upside); s->set_hmirror(s, upside); s->set_whitebal(s, 1); cam_day(); return true;
}
void cam_sleep() { if (cam_ok) { sensor_t* s = esp_camera_sensor_get(); s->set_reg(s, 0x3008, 0xFF, 0x42); } }
void cam_wake() { if (cam_ok) { sensor_t* s = esp_camera_sensor_get(); s->set_reg(s, 0x3008, 0xFF, 0x02); } }
void cam_day() { if (!cam_ok) return; sensor_t* s = esp_camera_sensor_get(); s->set_exposure_ctrl(s, 1); s->set_gain_ctrl(s, 1); }
void cam_night(float g) { if (!cam_ok) return; sensor_t* s = esp_camera_sensor_get(); s->set_exposure_ctrl(s, 0); s->set_gain_ctrl(s, 0); s->set_aec_value(s, NIGHT_LINES); s->set_agc_gain(s, (int)lroundf(g)); }
bool cam_dark() {                                         // 350A/350B = gain in sixteenths, 56A1 = the sensor's own average brightness
  if (!cam_ok) return false; sensor_t* s = esp_camera_sensor_get(); int gain = (s->get_reg(s, 0x350A, 0x03) << 8 | s->get_reg(s, 0x350B, 0xFF)) >> 4, mean = s->get_reg(s, 0x56A1, 0xFF); return gain >= 12 && mean < 40;
}
bool cam_small(bool hd) { if (!cam_ok) return false; sensor_t* s = esp_camera_sensor_get(); return s->set_framesize(s, hd ? FRAMESIZE_HD : FRAMESIZE_QXGA) == 0 && s->set_vflip(s, flipped) == 0 && s->set_hmirror(s, flipped) == 0; }
camera_fb_t* cam_frame_after(int64_t t0, uint32_t ms) {
  if (!cam_ok) return nullptr; int64_t end = esp_timer_get_time() + ms * 1000LL;
  while (esp_timer_get_time() < end) {
    camera_fb_t* f = esp_camera_fb_get(); if (!f) continue; int64_t t = f->timestamp.tv_sec * 1000000LL + f->timestamp.tv_usec;
    if (t >= t0 && f->len > 1000 && f->buf[0] == 0xFF && f->buf[1] == 0xD8) return f; esp_camera_fb_return(f);
  }
  return nullptr;
}
