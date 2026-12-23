// OV5640 helpers on top of Espressif's esp32-camera driver: standby, a night preset, and "give me a frame that started after this moment".
#pragma once
#include <Arduino.h>
#include <esp_camera.h>
bool cam_begin(bool upside_down);
void cam_sleep(); void cam_wake();                        // about 1.4 mA in standby against about 100 mA when left running [forum measurement]
void cam_day(); void cam_night(float gain);               // automatic exposure / fixed 56 ms with the given gain
bool cam_dark();                                          // call after a few frames in cam_day(): true when even a high gain leaves the picture dark
bool cam_small(bool hd);                                  // 1280 x 720 for clips, back to 2048 x 1536 afterwards
camera_fb_t* cam_frame_after(int64_t start_us, uint32_t timeout_ms);   // hand it back with esp_camera_fb_return
extern bool cam_ok;
