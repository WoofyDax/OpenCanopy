#pragma once
// Must match pcb/carrier/pinmap.json (checked by test/check_pins.py)
constexpr int PIN_PIR[6] = {1, 2, 3, 4, 5, 6};            // RTC pins, so they can wake the chip from deep sleep
constexpr int PIN_CS[6]  = {10, 39, 14, 21, 9, 47};
constexpr int PIN_SCK_A = 12, PIN_MOSI_A = 11, PIN_MISO_A = 13;   // cameras 0, 2, 4
constexpr int PIN_SCK_B = 40, PIN_MOSI_B = 41, PIN_MISO_B = 42;   // cameras 1, 3, 5
constexpr int PIN_LAMP[3] = {18, 8, 7};                   // sectors 0+3, 1+4, 2+5
constexpr int PIN_CAM_EN = 46;                            // camera and lamp 3.3 V supply; 10 k pull-down on the board keeps it off at boot
constexpr int PIN_SD_CLK = 15, PIN_SD_CMD = 16, PIN_SD_D0 = 17;
constexpr int PIN_SCL = 0, PIN_SDA = 48;
constexpr int PIN_RGB = 38;                               // DevKitC-1 v1.1 status LED, used only in the first minute
