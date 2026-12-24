#pragma once
// Must match wiring/stripboard.py (checked by test/check_pins.py).  Board: ESP32-S3-CAM N16R8 with the ESP32-S3-EYE camera wiring.
constexpr int PIN_MOTION_A = 1, PIN_MOTION_B = 14;        // the two sensors 22.5 degrees either side of the camera; boards 5 and 6 have one, on MOTION_A
constexpr int PIN_TRIG = 21;                              // shared wake wire, pulled low by any board that senses motion
constexpr int PIN_LAMP = 47;
constexpr int PIN_BUS_A = 42, PIN_BUS_B = 41;             // the lead board (board 6) talks on A, the others answer on B
constexpr int PIN_SD_CLK = 39, PIN_SD_CMD = 38, PIN_SD_D0 = 40;      // board 6: wires to the card reader
constexpr int PIN_SDA = 19, PIN_SCL = 20;                 // clock and tilt sensor, board 6 only
constexpr int PIN_RGB = 48;                               // coloured light on the camera board, used in the first minute only
// camera ribbon on the board itself
constexpr int CAM_XCLK = 15, CAM_SDA = 4, CAM_SCL = 5, CAM_VSYNC = 6, CAM_HREF = 7, CAM_PCLK = 13, CAM_D[8] = {11, 9, 8, 10, 12, 18, 17, 16};
