# Build with the ARM GNU toolchain 13.2.Rel1 and ST CMSIS headers (cloned under tools_ext/, see docs/00).
#   make CUBE_ROOT=../../tools_ext   (default)  ->  opencanopy_mcu.elf / .bin / .map
# Verified: it compiles and links (see docs/07). NOT verified: runtime behaviour, current draw, STOP-mode wake, timing.
TOOLS  ?= ../../tools_ext
GCCBIN ?= $(TOOLS)/armgcc/arm-gnu-toolchain-13.2.Rel1-mingw-w64-i686-arm-none-eabi/bin
DEV    ?= $(TOOLS)/cmsis/cmsis_device_l0
CORE   ?= $(TOOLS)/cmsis/cmsis_core
CC      = $(GCCBIN)/arm-none-eabi-gcc
OBJCOPY = $(GCCBIN)/arm-none-eabi-objcopy
SIZE    = $(GCCBIN)/arm-none-eabi-size
CFLAGS  = -mcpu=cortex-m0plus -mthumb -Os -Wall -Wextra -ffunction-sections -fdata-sections -DSTM32L051xx \
          -I$(DEV)/Include -I$(CORE)/CMSIS/Core/Include
LDFLAGS = -mcpu=cortex-m0plus -mthumb -TSTM32L051K8_FLASH.ld -Wl,--gc-sections -Wl,-Map=opencanopy_mcu.map -nostartfiles --specs=nano.specs

all: opencanopy_mcu.elf opencanopy_mcu.bin
	$(SIZE) opencanopy_mcu.elf

opencanopy_mcu.elf: main.c crt_stubs.c $(DEV)/Source/Templates/system_stm32l0xx.c $(DEV)/Source/Templates/gcc/startup_stm32l051xx.s
	$(CC) $(CFLAGS) $(LDFLAGS) $^ -o $@

opencanopy_mcu.bin: opencanopy_mcu.elf
	$(OBJCOPY) -O binary $< $@

clean:
	rm -f *.elf *.bin *.map
# Flash via SWD header J6 (3V3, SWDIO, SWCLK, NRST, GND), e.g.:
#   openocd -f interface/stlink.cfg -f target/stm32l0.cfg -c "program opencanopy_mcu.elf verify reset exit"
