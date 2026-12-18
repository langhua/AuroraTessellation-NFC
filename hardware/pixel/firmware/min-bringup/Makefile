# CH32V003 最小固件 —— 一次编译，不要增量（两个文件，3 秒内跑完）
#
# 用法（Windows / cmd）：
#   build.bat                 ← 推荐：自动找工具链
#   make                      ← 工具链已在 PATH 时
#   make TC_DIR="D:/.../bin" PREFIX=riscv32-wch-elf-
#   make clean
#
# 产物：build/min-bringup.hex（WCH-LinkUtility 直接烧这个）
#       build/min-bringup.bin / .elf / .map

BUILD  := build
TARGET := min-bringup

# 本机装了 Git Bash ⇒ make 默认拿 bash 当 shell（`if not exist` 就废了）⇒ 显式指定
ifeq ($(OS),Windows_NT)
  SHELL := cmd.exe
  .SHELLFLAGS := /c
  MKDIR = if not exist "$(BUILD)" mkdir "$(BUILD)"
  RMDIR = if exist "$(BUILD)" rmdir /S /Q "$(BUILD)"
else
  MKDIR = mkdir -p $(BUILD)
  RMDIR = rm -rf $(BUILD)
endif

# MounRiver Studio 2 自带 RISC-V GCC（GCC12 的 prefix 是 riscv-wch-elf-）
TC_DIR ?= F:/MounRiver/MounRiver_Studio2/resources/app/resources/win32/components/WCH/Toolchain/RISC-V Embedded GCC12/bin
PREFIX ?= riscv-wch-elf-
EXE    ?= .exe

CC      := $(TC_DIR)/$(PREFIX)gcc$(EXE)
OBJCOPY := $(TC_DIR)/$(PREFIX)objcopy$(EXE)
SIZE    := $(TC_DIR)/$(PREFIX)size$(EXE)

# rv32ec = 只有 16 个寄存器 + 压缩指令（CH32V003 的核）；e 系列必须 ilp32e
ARCH := -march=rv32ec -mabi=ilp32e -msmall-data-limit=0 -mno-save-restore
CFLAGS  := $(ARCH) -Os -ffreestanding -fno-common -fno-builtin -Wall -Wextra -I src
LDFLAGS := $(ARCH) -T ld/ch32v003.ld -nostartfiles -nostdlib -Wl,--gc-sections

SRCS := src/startup.S src/main.c src/rc.c src/ws2812_gpio.c
HDRS := src/regs.h src/rc.h src/ws2812.h ld/ch32v003.ld

all: $(BUILD)/$(TARGET).hex

$(BUILD)/$(TARGET).hex: $(SRCS) $(HDRS)
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -Wl,-Map=$(BUILD)/$(TARGET).map -o $(BUILD)/$(TARGET).elf $(SRCS) -lgcc
	"$(OBJCOPY)" -O ihex   $(BUILD)/$(TARGET).elf $(BUILD)/$(TARGET).hex
	"$(OBJCOPY)" -O binary $(BUILD)/$(TARGET).elf $(BUILD)/$(TARGET).bin
	@"$(SIZE)" $(BUILD)/$(TARGET).elf

# ── 万用表探针版（2026-11-07 ✓）：PC6 当普通输出翻 1 Hz，完全不碰 SPI ──
# 用途：在“灯已经不可信”的时候，用表判断 MCU 到底有没有在跑 / 引脚能不能推挽输出。
# ✗ 会覆盖正常固件，测完请重新烧子 $(BUILD)/$(TARGET).hex ✗
probe: $(BUILD)/$(TARGET)-probe.hex

$(BUILD)/$(TARGET)-probe.hex: src/startup.S src/probe.c $(HDRS)
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -Wl,-Map=$(BUILD)/$(TARGET)-probe.map -o $(BUILD)/$(TARGET)-probe.elf src/startup.S src/probe.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/$(TARGET)-probe.elf $(BUILD)/$(TARGET)-probe.hex
	@"$(SIZE)" $(BUILD)/$(TARGET)-probe.elf

# ── 自检报告版（2026-11-07 ✓）：芯片自己试 SPI，再用 PC6 闪码报结论 ──
# 闪 1 下 = SPI1 寄存器写不进（没时钟/基址错）｜2 下 = 寄存器 OK 但引脚仍是高｜3 下 = 引脚被拉低（SPI 在驱动）
probe2: $(BUILD)/$(TARGET)-probe2.hex

$(BUILD)/$(TARGET)-probe2.hex: src/startup.S src/probe2.c $(HDRS)
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -Wl,-Map=$(BUILD)/$(TARGET)-probe2.map -o $(BUILD)/$(TARGET)-probe2.elf src/startup.S src/probe2.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/$(TARGET)-probe2.elf $(BUILD)/$(TARGET)-probe2.hex
	@"$(SIZE)" $(BUILD)/$(TARGET)-probe2.elf

# ── 逻辑分析仪探针（2026-11-07 ✓）：PC6 上**连续不停**发 0xA5 的 WS2812 位流 ──
# 正常固件 0.5 s 才发 32 µs，分析仪碰不上；这一版一直在发，随时采集都有波形。
probe3: $(BUILD)/$(TARGET)-probe3.hex

$(BUILD)/$(TARGET)-probe3.hex: src/startup.S src/probe3.c src/ws2812_gpio.c $(HDRS)
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -Wl,-Map=$(BUILD)/$(TARGET)-probe3.map -o $(BUILD)/$(TARGET)-probe3.elf src/startup.S src/probe3.c src/ws2812_gpio.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/$(TARGET)-probe3.elf $(BUILD)/$(TARGET)-probe3.hex
	@"$(SIZE)" $(BUILD)/$(TARGET)-probe3.elf

# ── ★ `PD5` 放电脚“看得见”版（2026-11-10 ✓）──
# 用途：读数在 0.1–2.5 V 之间大幅游走时，用万用表一次判死：
#   `PD5` 做 0.7 s 拉低 / 1.3 s 高阻的慢方波 ⇒ 表笔搭 `PD6`：
#   0 V ↔ 漂着的电平 交替 = 放电正常 ✓；一直不动 = `PD5` 没接到节点 ✗
probe4: $(BUILD)/$(TARGET)-probe4.hex

$(BUILD)/$(TARGET)-probe4.hex: src/startup.S src/probe4.c src/rc.c src/ws2812_gpio.c $(HDRS)
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -Wl,-Map=$(BUILD)/$(TARGET)-probe4.map -o $(BUILD)/$(TARGET)-probe4.elf src/startup.S src/probe4.c src/rc.c src/ws2812_gpio.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/$(TARGET)-probe4.elf $(BUILD)/$(TARGET)-probe4.hex
	@"$(SIZE)" $(BUILD)/$(TARGET)-probe4.elf

# ── ★ 逻辑分析仪「数据流」版（2026-11-26 ✓）──
# 把每次 `rc_read12()` 的 12-bit 码用 WS2812 帧连续送出去 ⇒ 分析仪当带时间戳的数据记录仪。
# 协议：R=0x5A, G=code>>4, B=(code&0x0F)<<4；最后一帧 R=0/G=0/B=8 是"在跑"的暗蓝。
stream: $(BUILD)/$(TARGET)-stream.hex

$(BUILD)/$(TARGET)-stream.hex: src/startup.S src/stream.c src/rc.c src/ws2812_gpio.c $(HDRS)
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -Wl,-Map=$(BUILD)/$(TARGET)-stream.map -o $(BUILD)/$(TARGET)-stream.elf src/startup.S src/stream.c src/rc.c src/ws2812_gpio.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/$(TARGET)-stream.elf $(BUILD)/$(TARGET)-stream.hex
	@"$(SIZE)" $(BUILD)/$(TARGET)-stream.elf

clean:
	$(RMDIR)
# 一次把正常固件 + 全部探针都编出来（★ `make clean` 会删掉整个 build/，
# 包括探针 hex —— 所以清过之后请用 make probes 重编）
probes: all probe probe2 probe3 probe4 stream two

# ── ★ 「两段式」启动（2026-12-18 ✓）──
# 无源（能量采集，VDD < ~4 V）⇒ 只闪一下；有源（5 V 供电）⇒ = `main.c` 全流程。
# 判据：ADC ch8 = Vrefint（码 ∝ 1.2/VDD）⇒ 见 `src/two.c` 顶部。
two: $(BUILD)/$(TARGET)-two.hex

$(BUILD)/$(TARGET)-two.hex: src/startup.S src/two.c src/rc.c src/ws2812_gpio.c $(HDRS)
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -Wl,-Map=$(BUILD)/$(TARGET)-two.map -o $(BUILD)/$(TARGET)-two.elf src/startup.S src/two.c src/rc.c src/ws2812_gpio.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/$(TARGET)-two.elf $(BUILD)/$(TARGET)-two.hex
	@"$(SIZE)" $(BUILD)/$(TARGET)-two.elf

.PHONY: all clean probe probe2 probe3 probe4 stream two probes
