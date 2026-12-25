// Just enough of the Arduino and ESP-IDF world to run the real firmware on a PC: six virtual boards, one shared clock, two talk wires, one wake wire, motion sensors,
// cameras, lamps, a memory card (a folder), a DS3231 clock and an MMA8452Q tilt sensor.  Every call takes virtual time, so timing mistakes show up.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <map>
#include <string>
#include <vector>
using std::max; using std::min;
struct Board; extern Board* B;                                       // the board that is running right now
int64_t now_us(); void spend(int64_t us);                            // read / use up virtual time
#define HIGH 1
#define LOW 0
#define INPUT 1
#define OUTPUT 3
#define INPUT_PULLUP 5
#define INPUT_PULLDOWN 9
#define OUTPUT_OPEN_DRAIN 0x13
#define IRAM_ATTR
void digitalWrite(int p, int v); int digitalRead(int p); void pinMode(int p, int m); void neopixelWrite(uint8_t, uint8_t r, uint8_t g, uint8_t b);
inline uint32_t millis() { spend(1); return (uint32_t)(now_us() / 1000); } void delay(uint32_t ms);
void* ps_malloc(size_t n);
#define MALLOC_CAP_DMA 0
void* heap_caps_malloc(size_t n, int);
struct String { std::string s; String() {} String(const char* c) : s(c) {} String(const std::string& c) : s(c) {} explicit String(int v) : s(std::to_string(v)) {} const char* c_str() const { return s.c_str(); } String& operator+=(const String& o) { s += o.s; return *this; } };
inline String operator+(const String& a, const String& b) { return String(a.s + b.s); }
struct Console { void begin(int) {} int available(); int read(); size_t printf(const char* f, ...); void print(const char* s) { printf("%s", s); } void println(const char* s) { printf("%s\n", s); } }; extern Console Serial;
#define SERIAL_8N1 0
struct Uart { void setRxBufferSize(size_t) {} bool setRxFIFOFull(uint8_t) { return true; } void begin(uint32_t baud, int, int rx, int tx); size_t write(const uint8_t* d, size_t n); int available(); int read(uint8_t* d, size_t n); void flush(); }; extern Uart Serial1;
#define UART_NUM_1 1
#define UART_PIN_NO_CHANGE (-1)
typedef int gpio_num_t; typedef int gpio_int_type_t;
#define GPIO_INTR_LOW_LEVEL 4
#define GPIO_INTR_HIGH_LEVEL 5
void uart_set_pin(int, int tx, int, int, int); void gpio_reset_pin(gpio_num_t p); void gpio_wakeup_enable(gpio_num_t p, gpio_int_type_t l); void gpio_wakeup_disable(gpio_num_t p); inline void gpio_sleep_sel_dis(gpio_num_t) {}
inline void esp_sleep_enable_gpio_wakeup() {} void esp_sleep_enable_timer_wakeup(uint64_t us); void esp_light_sleep_start();
void esp_task_wdt_init(int s, bool); void esp_task_wdt_add(void*); void esp_task_wdt_reset(); inline int64_t esp_timer_get_time() { spend(1); return now_us(); } uint64_t esp_rtc_get_time_us(); inline int esp_reset_reason() { return 1; }
#define SET_LOOP_TASK_STACK_SIZE(n) static constexpr int stack_bytes = n
struct Restart {}; struct Chip { void restart() { throw Restart(); } }; extern Chip ESP;
struct Wire { uint8_t adr = 0; std::vector<uint8_t> tx; std::deque<uint8_t> rx; void begin(int, int, int) {} void beginTransmission(int a) { adr = a; tx.clear(); } void write(uint8_t v) { tx.push_back(v); } int endTransmission(bool stop = true); int requestFrom(int a, int n); int read() { int v = rx.empty() ? -1 : rx.front(); if (!rx.empty()) rx.pop_front(); return v; } }; extern Wire Wire1;
#define FILE_READ "r"
#define FILE_WRITE "w"
#define FILE_APPEND "a"
struct File { std::string path; FILE* f = nullptr; File() {} File(const std::string& p, FILE* h) : path(p), f(h) {} operator bool() const { return f != nullptr; } size_t write(const uint8_t* d, size_t n); size_t write(uint8_t v) { return write(&v, 1); } int read(uint8_t* d, size_t n); void print(const char* s) { write((const uint8_t*)s, strlen(s)); } void close() { if (f) fclose(f); f = nullptr; } void seek(long p) { fseek(f, p, SEEK_SET); } size_t size(); String readString(); String readStringUntil(char c); };
struct Card { bool mounted = false; int64_t since = 0; bool setPins(int, int, int) { return true; } bool begin(const char*, bool, bool, int); void end() { mounted = false; } File open(const char* p, const char* mode = "r", bool make = false); bool exists(const char* p); bool remove(const char* p); bool rename(const char* a, const char* b); uint64_t totalBytes() { return 32000000000ull; } uint64_t usedBytes() { return 1000000000ull; } }; extern Card SD_MMC;
struct Preferences { bool begin(const char*) { return true; } void end() {} uint8_t getUChar(const char* k, uint8_t d); void putUChar(const char* k, uint8_t v); uint32_t getUInt(const char* k, uint32_t d) { uint32_t v = d; if (getBytesLength(k) == 4) getBytes(k, &v, 4); return v; } void putUInt(const char* k, uint32_t v) { putBytes(k, &v, 4); } size_t getBytesLength(const char* k); size_t getBytes(const char* k, void* d, size_t n); void putBytes(const char* k, const void* d, size_t n); };
struct Updater { bool begin(size_t n); size_t write(uint8_t* d, size_t n); size_t writeStream(File& f); bool end(bool); }; extern Updater Update;
// ---- camera driver
#define ESP_OK 0
#define OV5640_PID 0x5640
#define OV2640_PID 0x26
typedef int framesize_t;
enum { LEDC_TIMER_0, LEDC_CHANNEL_0 }; enum { PIXFORMAT_JPEG }; enum { FRAMESIZE_HD, FRAMESIZE_UXGA, FRAMESIZE_QXGA }; enum { CAMERA_FB_IN_PSRAM }; enum { CAMERA_GRAB_LATEST };
struct camera_config_t { int pin_pwdn, pin_reset, pin_xclk, pin_sccb_sda, pin_sccb_scl, pin_vsync, pin_href, pin_pclk, pin_d0, pin_d1, pin_d2, pin_d3, pin_d4, pin_d5, pin_d6, pin_d7, xclk_freq_hz, ledc_timer, ledc_channel, pixel_format, frame_size, jpeg_quality, fb_count, fb_location, grab_mode; };
struct camera_fb_t { uint8_t* buf; size_t len; struct { long tv_sec, tv_usec; } timestamp; };
struct sensor_t { struct { int PID; } id; int (*set_reg)(sensor_t*, int, int, int); int (*get_reg)(sensor_t*, int, int); int (*set_exposure_ctrl)(sensor_t*, int); int (*set_gain_ctrl)(sensor_t*, int); int (*set_aec_value)(sensor_t*, int); int (*set_agc_gain)(sensor_t*, int); int (*set_whitebal)(sensor_t*, int); int (*set_quality)(sensor_t*, int); int (*set_vflip)(sensor_t*, int); int (*set_hmirror)(sensor_t*, int); int (*set_framesize)(sensor_t*, int); };
int esp_camera_init(camera_config_t*); int esp_camera_deinit(); sensor_t* esp_camera_sensor_get(); camera_fb_t* esp_camera_fb_get(); void esp_camera_fb_return(camera_fb_t*);
// ---- photo decoder: the real library, plus the time it takes on the chip
#ifndef __LINUX__
#define __LINUX__
#endif
#include "JPEGDEC.h"
extern int64_t DECODE_US, JUDGE_US; struct SlowJpeg : JPEGDEC { int decode(int x, int y, int o) { spend(DECODE_US + JUDGE_US); return JPEGDEC::decode(x, y, o); } };
