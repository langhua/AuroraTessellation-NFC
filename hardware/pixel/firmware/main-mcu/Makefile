# main-mcu —— 主板主控 U2（CH32V203C8T6）第一版固件：点亮 1.9" ST7789 屏
#
# 用法（Windows / cmd）：
#   build.bat          推荐：自动找工具链（MounRiver 自带 gcc + make）
#   make               工具链已在 PATH 时
#   make clean
#
# 产物（build/）：
#   main-mcu.hex   烧录用（WCHISPTool / WCH-LinkE）
#   main-mcu.bin   同一份二进制（wchisp 之类只吃 bin 的工具用）
#   main-mcu.map   链接图（查某个符号落在哪）
#
# 芯片：CH32V203C8T6（RV32IMAC，64 KB Flash @0x0000_0000 ＋ 20 KB RAM @0x2000_0000）
#   ★ 与 chain-iap（CH32V003，rv32ec/ilp32e）**不是同一个 -march / -mabi**，别混用 Makefile。

BUILD  := build

ifeq ($(OS),Windows_NT)
  SHELL := cmd.exe
  .SHELLFLAGS := /c
  MKDIR = if not exist "$(BUILD)" mkdir "$(BUILD)"
  RMDIR = if exist "$(BUILD)" rmdir /S /Q "$(BUILD)"
else
  MKDIR = mkdir -p $(BUILD)
  RMDIR = rm -rf $(BUILD)
endif

# MounRiver Studio 2 自带 RISC-V GCC（与 min-bringup / chain-iap 同一套）
TC_DIR ?= F:/MounRiver/MounRiver_Studio2/resources/app/resources/win32/components/WCH/Toolchain/RISC-V Embedded GCC12/bin
PREFIX ?= riscv-wch-elf-
EXE    ?= .exe

CC      := $(TC_DIR)/$(PREFIX)gcc$(EXE)
OBJCOPY := $(TC_DIR)/$(PREFIX)objcopy$(EXE)
SIZE    := $(TC_DIR)/$(PREFIX)size$(EXE)

ARCH := -march=rv32imac -mabi=ilp32 -msmall-data-limit=0 -mno-save-restore
CFLAGS  := $(ARCH) -Os -ffreestanding -fno-common -fno-builtin -fno-strict-aliasing -Wall -Wextra -Isrc
LDFLAGS := $(ARCH) -nostartfiles -nostdlib -Wl,--gc-sections

SRC := src/startup.S src/main.c src/st7789.c src/usb_cdc.c src/usart1.c src/pixlink.c src/font5x7.c

all: $(BUILD)/main-mcu.hex

# .hex 是"烧录用的那一个"；.bin 顺手一起出（同一条 recipe，省得为它再链一次）
$(BUILD)/main-mcu.hex: $(SRC) src/regs.h src/st7789.h src/usb_cdc.h src/usart1.h src/pixlink.h src/font5x7.h ld/ch32v203c8t6.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -T ld/ch32v203c8t6.ld -Wl,-Map=$(BUILD)/main-mcu.map -o $(BUILD)/main-mcu.elf $(SRC) -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/main-mcu.elf $(BUILD)/main-mcu.hex
	"$(OBJCOPY)" -O binary $(BUILD)/main-mcu.elf $(BUILD)/main-mcu.bin
	@"$(SIZE)" $(BUILD)/main-mcu.elf

clean:
	$(RMDIR)

.PHONY: all clean
