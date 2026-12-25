// OpenCanopy v6 decision logic.  Plain C++ with no Arduino calls, so the same file runs on the six ESP32 boards and in the PC tests.
#pragma once
#include <cstddef>
#include <cstdint>
namespace oc {
constexpr int NODES = 6;                            // camera k (0..3) looks towards 90*k degrees, 4 looks straight up, 5 straight down.  Cameras 1 and 3 are turned on edge.
constexpr int LEAD = 5;                             // the board that looks down also holds the card, the clock and the tilt sensor, and leads the others
constexpr int TW = 512, TH = 384;                   // the governor works on the 1/4-scale luminance of a 2048 x 1536 JPEG; the 400 x 300 of a 1600 x 1200 one are stretched to the same size by fit_picture()
constexpr int GW = 128, GH = 96;                    // ... averaged again into 4 x 4 pixel cells
constexpr float FOCAL = 229.18f;                    // thumbnail pixels per radian of an even fisheye whose picture diagonal is 160 degrees (seller figure; replace after calibration)

struct Config {
  float lens_height_m = 1.20f;                      // ground to the middle of the side cameras
  float min_range_m = 0.50f, max_range_m = 5.0f;    // the "governing" window: nearest distance from the lens, farthest distance along the ground
  int   min_cells = 14;                             // smallest moving blob, in 4x4 cells (rejects leaves, insects, noise)
  int   burst = 3;                                  // 360 degree sets per accepted event
  int   clip_seconds = 0;                           // extra 720p clip from the camera that triggered
  int   cooldown_s = 10, max_events_per_hour = 25;
  int   quiet_from = -1, quiet_to = -1;             // hours; -1 = always on
  int   lamps = 1;                                  // 1 = infrared lamps on during night exposures
  int   lamps_at_once = 1;                          // 1 = gentle on small power banks, 2 = pairs, twice as fast
  int   check_min = 5;                              // every so many minutes compare the view with the last one, even if nothing warm moved
  int   check_save = 1;                             // 0 = never save what a check finds, 1 = at night only, 2 = always
  int   keep_awake_s = 15;                          // short load pulse that stops a power bank from switching itself off; 0 = off
  int   keep_rejected = 1;                          // keep the first frame of a rejected trigger, marked R
  int   canopy = 0;                                 // 1 = hung high in a tree: no ground in reach, so motion alone decides and nothing is rejected for its distance
  int   steady = 1;                                 // 1 = undo sway and twist of the hanging camera before looking for motion
  int   accept_above = 1;                           // 1 = also keep moving things above the horizon (climbing and flying animals), whose distance cannot be judged
  int   upside_down = 0;                            // only used when the tilt sensor is missing
  int   camera_flip = 0;                            // 1 = this kind of camera delivers its pictures upside down (test TC-07 tells you)
  int   tilt_turn = 0;                              // how the tilt sensor board is turned: 0, 90, 180 or 270
  int   min_free_mb = 200;
  char  site[17] = "SITE01";
};
// returns number of lines that were not understood or out of range (those keep their previous value)
int parse_config(const char* text, Config& c);

// Which way is up?  One arrow is all the governor needs to know about how a camera is mounted and how crooked the stand is.
struct Vec { float x, y, z; };
Vec  unit(Vec v);
Vec  body_up(Vec raw, Vec level, int turn);         // tilt sensor reading -> "up" in the camera trap's own axes (x = camera 1, z = top cap).  The sensor stands upright on its board, its face towards camera 1.  level = reading taken once on a flat table, {0,0,0} if never taken
Vec  camera_up(int cam, Vec up);                    // ... -> "up" in the axes of one camera: x = right in its picture, y = up in its picture, z = away from the lens
void tilt_of(Vec up, float& degrees, float& towards);   // how far the stand leans, and towards which direction (0 = camera 1, 90 = camera 2)
int  picture_turn(Vec cam_up);                      // EXIF orientation that makes a photo open the right way up: 1, 3, 6 or 8
constexpr size_t EXIF_LEN = 36;
void exif_segment(uint8_t out[EXIF_LEN], int turn); // goes right after the first two bytes of a JPEG

enum class Verdict : uint8_t { OK, NO_MOTION, TOO_FAR, TOO_NEAR, VIEW_CHANGED, ABOVE };
const char* verdict_name(Verdict v);
struct Reading { Verdict verdict; float range_m; int cells, x0, y0, x1, y1; float sharp; };   // range_m = -1 when unknown
// Compare a frame with the stored background and place the moving blob on the ground.  Works for any camera direction; a camera that looks up only judges motion.
// loose = true: every cell may also look like one of its eight neighbours in the background, which forgives the small shifts that are left after undoing the sway.
Reading govern(const uint8_t* frame, const uint8_t* background, Vec cam_up, const Config& c, bool loose = false);
// The camera hangs on cords.  When the wind has turned or swung it since the background was taken, find that small turn and sideways shift from the two pictures and write the background as it would look now.
// out needs SCRATCH bytes: the picture and some working space behind it.  turn[3] = the turn in degrees about the picture axes right, up, forward.  Returns false (and leaves out untouched) when nothing better than "it did not move" was found.
constexpr size_t SCRATCH = TW * TH + 4 * GW * GH;
bool steady(const uint8_t* frame, const uint8_t* background, Vec cam_up, float lens_height_m, uint8_t* out, float turn[3]);
Reading govern_steady(const uint8_t* frame, const uint8_t* background, Vec cam_up, const Config& c, uint8_t* scratch, float turn[3]);   // steady() first if anything seems to have moved, then govern()
void  fit_picture(const uint8_t* in, int w, int h, uint8_t* out);    // stretch a grey picture to TW x TH
float sine_of_elevation(float px, float py, Vec cam_up);     // thumbnail pixel -> sine of the angle above the horizon
float ground_range(float sine, float lens_height_m);         // distance along the ground, -1 at or above the horizon
bool  accepted(const Reading& r, int cam, uint8_t triggered, const Config& c);
int   decide(const Reading r[NODES], uint8_t valid, uint8_t triggered, const Config& c);   // which camera's verdict speaks for the event

int  plan(int first, bool night, int lamps_at_once, uint8_t phase[NODES]);  // phase[i] = bit mask of cameras exposed together; the camera that triggered goes first
int  pick_camera(const uint8_t pir[NODES], uint8_t alive, int last);        // pir bits 0 and 1 = the two sensors 22.5 degrees left and right of that camera; the lids have one each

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
Clock later(Clock k, uint32_t seconds);                     // used when the clock chip is missing or not set, so that no two events ever get the same file name
// /SITE01/20270514/183000_B1_A_C3.jpg   A = accepted, R = rejected; the last number is the camera (the stitching tool relies on this order)
int  image_path(char* out, size_t n, const char* site, const Clock& k, int cam, int burst, bool accepted);
int  log_line(char* out, size_t n, const Clock& k, const char* source, uint16_t pir_mask, int cam, const Reading& r, int files, uint32_t first_ms, uint32_t cycle_ms, float temp_c, Vec up, float sway_deg);
constexpr const char* LOG_HEADER = "date,time,source,motion_mask,camera,verdict,range_m,blob_cells,sharpness,files,first_set_ms,cycle_ms,temp_c,up_x,up_y,up_z,sway_deg\n";
float next_gain(float gain, int mean);                      // night exposure control: scale the gain so the next lit photo averages about 90 of 255

// Minimal MJPEG-in-AVI writer: header, frames, index.  Write order: header(0 frames) -> chunks -> index -> rewind -> header(final).
constexpr size_t AVI_HEADER = 224;
size_t avi_header(uint8_t* out, int w, int h, float fps, uint32_t frames, uint32_t movi_bytes, uint32_t max_chunk);
size_t avi_chunk_head(uint8_t* out, uint32_t len);          // 8 bytes; pad the data to an even length
size_t avi_index_entry(uint8_t* out, uint32_t offset, uint32_t len);   // 16 bytes each, after an "idx1" chunk head
}  // namespace oc
