// Camera helpers on top of Espressif's esp32-camera driver: standby, a night preset, and "give me a frame that started after this moment".
// Works with two cameras and finds out by itself which one is plugged in:  OV2640 (1600 x 1200, the one in the parts list)  and  OV5640 (used at 2048 x 1536).
#pragma once
#include <Arduino.h>
#include <esp_camera.h>
bool cam_begin(); const char* cam_name(); void cam_flip(bool upside_down);
void cam_sleep(); void cam_wake();                        // about 1 mA in standby against about 100 mA when left running
void cam_day(); void cam_night(float gain);               // automatic exposure / fixed exposure with the given gain
uint32_t cam_night_us();                                  // how long the lamp must have been on before a night photo may start: the fixed exposure plus a millisecond
bool cam_dark(int mean);                                  // mean = average brightness of a picture taken in cam_day().  True when even a high gain leaves it dark
bool cam_small(bool hd);                                  // 1280 x 720 for clips, back to full size afterwards
bool cam_fit(size_t bytes);                               // tell it how big the last full-size photo was (0 = none arrived).  Compresses harder before photos outgrow the driver's buffer, which would lose them.  false = changed, look again
camera_fb_t* cam_frame_after(int64_t start_us, uint32_t timeout_ms);   // hand it back with esp_camera_fb_return
extern bool cam_ok;
