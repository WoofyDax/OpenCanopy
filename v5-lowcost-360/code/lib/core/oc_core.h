// OpenCanopy v5 decision logic.  Plain C++ with no Arduino calls, so the same file runs on the five ESP32 boards and in the PC tests.
#pragma once
#include <cstddef>
#include <cstdint>
namespace oc {
constexpr int NODES = 5;                            // camera k (0..3) looks towards 90*k degrees, camera 4 looks straight up
constexpr int TW = 512, TH = 384;                   // the governor works on the 1/4-scale luminance of a 2048 x 1536 JPEG
constexpr int GW = 128, GH = 96;                    // ... averaged again into 4 x 4 pixel cells
constexpr float FOCAL = 229.18f;                    // thumbnail pixels per radian of an even fisheye whose picture diagonal is 160 degrees (seller figure; replace after calibration)

struct Config {
  float lens_height_m = 0.60f;                      // ground to the middle of the side windows
  float min_range_m = 0.50f, max_range_m = 5.0f;    // the "governing" window
  int   min_cells = 14;                             // smallest moving blob, in 4x4 cells (rejects leaves, insects, noise)
  int   burst = 3;                                  // 360 degree sets per accepted event
  int   clip_seconds = 0;                           // extra 720p clip from the camera that triggered
  int   cooldown_s = 10, max_events_per_hour = 25;
  int   quiet_from = -1, quiet_to = -1;             // hours; -1 = always on
  int   lamps = 1;                                  // 1 = infrared lamps on during night exposures
  int   lamps_at_once = 1;                          // 1 = gentle on small power banks, 2 = opposite pairs, faster
  int   check_min = 5;                              // every so many minutes compare the view with the last one, even if nothing warm moved
  int   check_save = 1;                             // 0 = never save what a check finds, 1 = at night only, 2 = always
  int   keep_awake_s = 15;                          // short load pulse that stops a power bank from switching itself off; 0 = off
  int   keep_rejected = 1;                          // keep the first frame of a rejected trigger, marked R
  int   upside_down = 0;                            // 1 = hung with the battery bay on top, so camera 5 looks down
  int   min_free_mb = 200;
  char  site[17] = "SITE01";
};
// returns number of lines that were not understood or out of range (those keep their previous value)
int parse_config(const char* text, Config& c);

enum class Verdict : uint8_t { OK, NO_MOTION, TOO_FAR, TOO_NEAR, VIEW_CHANGED };
const char* verdict_name(Verdict v);
struct Reading { Verdict verdict; float range_m; int cells, x0, y0, x1, y1; float sharp; };   // range_m = -1 when unknown
// Compare a frame with the stored background and place the moving blob on the ground.  Side cameras judge distance; camera 5 only judges motion.
Reading govern(const uint8_t* frame, const uint8_t* background, bool side, const Config& c);
float pixel_to_range(float x, float y, float lens_height_m); // thumbnail pixel -> distance along the ground, -1 at or above the horizon
void  range_to_pixel(float range_m, float azimuth_deg, float lens_height_m, float& x, float& y);
int   decide(const Reading r[NODES], uint8_t valid, uint8_t triggered);    // which camera's verdict speaks for the event

int  plan(int first, bool night, int lamps_at_once, uint8_t phase[NODES]);  // phase[i] = bit mask of cameras exposed together; the camera that triggered goes first
int  pick_camera(const uint8_t pir[NODES], uint8_t alive, int last);        // pir bit 0 = sensor facing the same way, bit 1 = sensor on the corner 45 degrees further round

class EventGate {                                           // cooldown, hourly cap, quiet hours
 public:
  bool allow(uint32_t now_s, int hour, const Config& c);
  int  in_last_hour(uint32_t now_s) const;
 private:
  uint32_t t_[128] = {}; int n_ = 0; bool any_ = false; uint32_t last_ = 0;
};

struct Clock { int y, mo, d, h, mi, s; };
bool valid(const Clock& k);
bool parse_clock(const char* s, Clock& k);                  // "2027-05-14 18:30:00"
// /SITE01/20270514/183000_B1_A_C3.jpg   A = accepted, R = rejected; the last number is the camera (the stitching tool relies on this order)
int  image_path(char* out, size_t n, const char* site, const Clock& k, int cam, int burst, bool accepted);
int  log_line(char* out, size_t n, const Clock& k, const char* source, uint16_t pir_mask, int cam, const Reading& r, int files, uint32_t first_ms, uint32_t cycle_ms, float temp_c);
constexpr const char* LOG_HEADER = "date,time,source,motion_mask,camera,verdict,range_m,blob_cells,sharpness,files,first_frame_ms,cycle_ms,temp_c\n";
float next_gain(float gain, int mean);                      // night exposure control: scale the gain so the next lit photo averages about 90 of 255

// Minimal MJPEG-in-AVI writer: header, frames, index.  Write order: header(0 frames) -> chunks -> index -> rewind -> header(final).
constexpr size_t AVI_HEADER = 224;
size_t avi_header(uint8_t* out, int w, int h, float fps, uint32_t frames, uint32_t movi_bytes, uint32_t max_chunk);
size_t avi_chunk_head(uint8_t* out, uint32_t len);          // 8 bytes; pad the data to an even length
size_t avi_index_entry(uint8_t* out, uint32_t offset, uint32_t len);   // 16 bytes each, after an "idx1" chunk head
}  // namespace oc
