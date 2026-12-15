# chain-iap —— 链上 IAP 台架最小验证（2 颗 CH32V003）的三个固件
#
# 用法（Windows / cmd）：
#   build.bat          ← 推荐：自动找工具链（MounRiver 自带 gcc + make）
#   make               ← 工具链已在 PATH 时
#   make clean
#
# 产物（build/）：
#   chain-node.hex     bootloader，链接在 0x0000（限 2 KB）—— 用 WCH-LinkUtility 烧
#   chain-master.hex   主控，链接在 0x0000 —— 用 WCH-LinkUtility 烧（内嵌 app 镜像）
#   chain-app.hex      应用，链接在 0x800 —— **不用烧**：它在 master 里，由 IAP 写进节点
#   chain-app.bin      上一条的二进制（tools/bin2h.py 拿它生成 build/app_img.h）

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

# MounRiver Studio 2 自带 RISC-V GCC（与 min-bringup 同一套）
TC_DIR ?= F:/MounRiver/MounRiver_Studio2/resources/app/resources/win32/components/WCH/Toolchain/RISC-V Embedded GCC12/bin
PREFIX ?= riscv-wch-elf-
EXE    ?= .exe
PY     ?= python

CC      := $(TC_DIR)/$(PREFIX)gcc$(EXE)
OBJCOPY := $(TC_DIR)/$(PREFIX)objcopy$(EXE)
SIZE    := $(TC_DIR)/$(PREFIX)size$(EXE)

ARCH := -march=rv32ec -mabi=ilp32e -msmall-data-limit=0 -mno-save-restore
CFLAGS  := $(ARCH) -Os -ffreestanding -fno-common -fno-builtin -fno-strict-aliasing -Wall -Wextra -Isrc -I../min-bringup/src
LDFLAGS := $(ARCH) -nostartfiles -nostdlib -Wl,--gc-sections

MB := ../min-bringup/src
WS := $(MB)/ws2812_gpio.c

all: $(BUILD)/chain-node.hex $(BUILD)/chain-app.hex $(BUILD)/chain-master.hex

# ── ① 节点 bootloader（0x0000，2 KB）──
$(BUILD)/chain-node.hex: src/startup.S src/node_boot.c src/link.c src/flashw.c src/chain.h $(WS) ld/ch32v003_node.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -T ld/ch32v003_node.ld -Wl,-Map=$(BUILD)/chain-node.map -o $(BUILD)/chain-node.elf src/startup.S src/node_boot.c src/link.c src/flashw.c $(WS) -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/chain-node.elf $(BUILD)/chain-node.hex
	@"$(SIZE)" $(BUILD)/chain-node.elf

# ── ② 应用（0x800）—— 不直接烧，供 master 内嵌 ──
$(BUILD)/chain-app.hex: src/startup.S src/app.c src/chain.h $(WS) ld/ch32v003_app.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -T ld/ch32v003_app.ld -Wl,-Map=$(BUILD)/chain-app.map -o $(BUILD)/chain-app.elf src/startup.S src/app.c $(WS) -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/chain-app.elf $(BUILD)/chain-app.hex
	"$(OBJCOPY)" -O binary $(BUILD)/chain-app.elf $(BUILD)/chain-app.bin
	@"$(SIZE)" $(BUILD)/chain-app.elf

# ── ②b app.bin → build/app_img.h（master 的 C 数组）──
$(BUILD)/app_img.h: $(BUILD)/chain-app.hex tools/bin2h.py
	$(PY) tools/bin2h.py $(BUILD)/chain-app.bin $(BUILD)/app_img.h

# ── ③ 主控（0x0000，内嵌 app 镜像）──
$(BUILD)/chain-master.hex: src/startup.S src/master.c src/link.c src/chain.h $(BUILD)/app_img.h ld/ch32v003_node.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) -I$(BUILD) $(LDFLAGS) -T ld/ch32v003_node.ld -Wl,-Map=$(BUILD)/chain-master.map -o $(BUILD)/chain-master.elf src/startup.S src/master.c src/link.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/chain-master.elf $(BUILD)/chain-master.hex
	@"$(SIZE)" $(BUILD)/chain-master.elf

clean:
	$(RMDIR)

.PHONY: all clean
