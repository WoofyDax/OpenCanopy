# Version 3 circuit boards

Both pass KiCad's electrical and design rule checks. **Neither has been manufactured or powered**, and the layouts were auto-routed and not reviewed by a second person. Check them (and the part rotations in the JLCPCB preview) before paying for them.

## Trigger / power board (4 layers, 56 × 63 mm)

Sleeps until a PIR fires, switches on the Pi's power, tells it which side saw something, and cuts power afterwards.

Files: [`trigger_power_board/`](trigger_power_board/) · [schematic PDF](images/trigger_power_board_schematic.pdf)

<img src="images/trigger_power_board_top.svg" width="450">

## IR light belt (2 layer flex, 240 × 12 mm)

18 infrared (850 nm) LEDs for night recording. Don't look into it at close range for long.

Files: [`ir_belt_board/`](ir_belt_board/) · [schematic PDF](images/ir_belt_board_schematic.pdf)

<img src="images/ir_belt_board_top.svg" width="700">
