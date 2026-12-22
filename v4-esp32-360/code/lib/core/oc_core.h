// OpenCanopy v4 decision logic.  Plain C++ with no Arduino calls, so the same file runs on the ESP32 and in the PC tests.
#pragma once
#include <cstddef>
#include <cstdint>
namespace oc {
constexpr int SECTORS = 6;                          // sector k looks towards 60*k degrees; even = lower tier / SPI bus A, odd = upper tier / bus B
constexpr int TW = 256, TH = 192;                   // governor works on the 1/8-scale luminance of a 2048 x 1536 JPEG
constexpr int GW = 64, GH = 48;                     // ... averaged again into 4 x 4 pixel cells
constexpr float HALF_V_DEG = 28.2f, HALF_H_DEG = 37.5f;   // Arducam B0435: 75 deg H x 56.4 deg V
constexpr float LENS_Z_LOW = 0.092f, LENS_Z_HIGH = 0.130f; // lens height above the bottom of the camera, metres (from the CAD report)

struct Config {
  float mount_height_m = 0.50f;                     // ground to the bottom of the camera
  float min_range_m = 0.60f, max_range_m = 5.0f;    // the "governing" window
  int   min_cells = 6;                              // smallest moving blob, in 4x4 cells (rejects leaves, insects, noise)
  int   burst = 3;                                  // 360 sweeps per accepted event
  int   clip_seconds = 0;                           // extra 720p clip from the triggering sector
  int   cooldown_s = 10, max_events_per_hour = 30;
  int   quiet_from = -1, quiet_to = -1;             // hours; -1 = always on
  int   lamps = 1;                                  // 1 = rail on during exposure (each lamp board's own light sensor keeps it dark by day)
  int   lamp_lead_ms = 60;                          // lamps on this long before each exposure, so auto-exposure can settle
  int   long_run = 0;                               // 1 = cameras powered off and ESP32 in deep sleep between events
  int   keep_rejected = 1;                          // keep the first frame of a rejected trigger, marked R
  int   min_free_mb = 200;
  int   background_min = 10;                        // minutes between background refreshes
  char  site[17] = "SITE01";
};
// returns number of lines that were not understood or out of range (those keep their previous value)
int parse_config(const char* text, Config& c);

enum class Verdict : uint8_t { OK, NO_MOTION, TOO_FAR, TOO_NEAR, VIEW_CHANGED };
const char* verdict_name(Verdict v);
struct Reading { Verdict verdict; float range_m; int cells, x0, y0, x1, y1; float sharp; };   // range_m = -1 when unknown
// Compare the trigger frame with the stored background and place the moving blob on the ground plane.
Reading govern(const uint8_t* frame, const uint8_t* background, float lens_height_m, const Config& c);
float row_to_range(float row_px, float lens_height_m);      // thumbnail row -> ground distance, -1 at or above the horizon
float range_to_row(float range_m, float lens_height_m);

struct Step { int8_t cam_a, cam_b; uint8_t lamp_pair; };    // one exposure: one camera on each SPI bus, opposite sectors, one lamp pair
int  plan_sweep(int first_sector, Step out[3]);             // the triggering pair is always exposed first
int  pick_sector(uint8_t pir_mask, int last);               // lowest-latency choice; for several PIRs prefer the middle of the run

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
// /SITE01/20270514/183000_S2_B1_A.jpg   A = accepted, R = rejected
int  image_path(char* out, size_t n, const char* site, const Clock& k, int sector, int burst, bool accepted);
int  log_line(char* out, size_t n, const Clock& k, uint8_t pir_mask, int sector, const Reading& r, int files, uint32_t first_ms, uint32_t cycle_ms, float temp_c);
constexpr const char* LOG_HEADER = "date,time,pir_mask,sector,verdict,range_m,blob_cells,sharpness,files,first_frame_ms,cycle_ms,temp_c\n";

// Minimal MJPEG-in-AVI writer: header, frames, index.  Write order: header(0 frames) -> chunks -> index -> rewind -> header(final).
constexpr size_t AVI_HEADER = 224;
size_t avi_header(uint8_t* out, int w, int h, float fps, uint32_t frames, uint32_t movi_bytes, uint32_t max_chunk);
size_t avi_chunk_head(uint8_t* out, uint32_t len);          // 8 bytes; pad the data to an even length
size_t avi_index_entry(uint8_t* out, uint32_t offset, uint32_t len);   // 16 bytes each, after an "idx1" chunk head
}  // namespace oc
