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
#   u1-master.hex      ★ U1 主板固件（读数版）：链主控 ＋ USART1 给 U2 推 64 字节读数
#   chain-app.hex      应用，链接在 APP_BASE(0x2000) —— **不用烧**：它在 master 里，由 IAP 写进节点
#   chain-app.bin      上一条的二进制（tools/bin2h.py 拿它生成 build/app_img.h）
#   ★ 006 那一套（2026-12-29 加，和 003 同构、页大小不同）：
#   chain-node-006.hex 节点 bootloader（**16 KB**，`ld/ch32v006_boot.ld`）—— 用 WCH-LinkUtility 烧
#   chain-app-006.hex  006 的 app（链接在 0x4000，`ld/ch32v006_app.ld`）—— 不用烧，由 IAP 写进节点
#   chain-master-006.hex  006 主控（内嵌 app_img_006.h）—— 台架刷机版
#   u1-master-006.hex  主板 U1 固件（读数版，**不含 IAP**，62 K 全给自己 ⇒ `ld/ch32v006_node.ld`）
#   led-test-006.hex   1010 灯珠电流测试（白/红/绿/蓝 各 2 s 满亮循环）—— 只有 `make led-test` 才编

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

all: $(BUILD)/chain-node.hex $(BUILD)/chain-app.hex $(BUILD)/chain-master.hex $(BUILD)/u1-master.hex \
     $(BUILD)/chain-node-006.hex $(BUILD)/chain-app-006.hex $(BUILD)/chain-master-006.hex

# ── ① 节点 bootloader（0x0000，4 KB）──
# ★ 2026-12-20：加了 rc.c（读数的 ADC 采样：PD5 放电 / PD6 = A6）
$(BUILD)/chain-node.hex: src/startup.S src/node_boot.c src/link.c src/flashw.c src/chain.h $(WS) $(MB)/rc.c $(MB)/rc.h ld/ch32v003_node.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -T ld/ch32v003_node.ld -Wl,-Map=$(BUILD)/chain-node.map -o $(BUILD)/chain-node.elf src/startup.S src/node_boot.c src/link.c src/flashw.c $(WS) $(MB)/rc.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/chain-node.elf $(BUILD)/chain-node.hex
	"$(OBJCOPY)" -O binary $(BUILD)/chain-node.elf $(BUILD)/chain-node.bin
	@"$(SIZE)" $(BUILD)/chain-node.elf

# ── ② 应用（0x1800）—— 不直接烧，供 master 内嵌 ──
#   ★ 2027-01-02：app 现在要**转发帧**（否则刷成功的节点一跳进 app 就断链）⇒ 加 `src/link.c`
$(BUILD)/chain-app.hex: src/startup.S src/app.c src/link.c src/chain.h $(WS) ld/ch32v003_app.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -T ld/ch32v003_app.ld -Wl,-Map=$(BUILD)/chain-app.map -o $(BUILD)/chain-app.elf src/startup.S src/app.c src/link.c $(WS) -lgcc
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
	"$(OBJCOPY)" -O binary $(BUILD)/chain-master.elf $(BUILD)/chain-master.bin
	@"$(SIZE)" $(BUILD)/chain-master.elf

# ── ④ U1 主板固件（链主控 ＋ USART1 给 U2 供读数）──
# ★ 2026-12-20 新加：不刷机、只扫读数，每轮把 64 字节从 USART1 推给 U2（`AA 55 40 40 … CRC8`）
$(BUILD)/u1-master.hex: src/startup.S src/master_uart.c src/link.c src/chain.h ld/ch32v003_node.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -T ld/ch32v003_node.ld -Wl,-Map=$(BUILD)/u1-master.map -o $(BUILD)/u1-master.elf src/startup.S src/master_uart.c src/link.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/u1-master.elf $(BUILD)/u1-master.hex
	"$(OBJCOPY)" -O binary $(BUILD)/u1-master.elf $(BUILD)/u1-master.bin
	@"$(SIZE)" $(BUILD)/u1-master.elf

clean:
	$(RMDIR)

# ── ⑤ 节点固件 · **CH32V006**（2026-12-22 加；★ 2026-12-29 起 **能 IAP 了**）──
#   和 ① 是同一份源码（node_boot.c / link.c / flashw.c / ws2812_gpio.c / rc.c），只换：
#     · `-DCHIP_V006` ⇒ `min-bringup/src/regs.h` 转去 `src006/regs_v006.h`（寄存器几乎全同）
#     · 链接脚本 `ld/ch32v006_boot.ld`（**16 K** bootloader / 8 K RAM）
#     · Flash 页 **256 B**（V003 是 64 B）⇒ `CH_PAGE` 按芯片分档；链上仍按 64 B 一块、节点攒 4 块一页
#   ⚠ `TICKS_PER_MS` 还没在 V006 上实测（先照 V003 的 1000）——上机先量链上位宽（4/16/26 µs）
$(BUILD)/chain-node-006.hex: src/startup.S src/node_boot.c src/link.c src/flashw.c src/chain.h src006/regs_v006.h $(WS) $(MB)/rc.c $(MB)/rc.h ld/ch32v006_boot.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) -DCHIP_V006 -Isrc006 $(LDFLAGS) -T ld/ch32v006_boot.ld -Wl,-Map=$(BUILD)/chain-node-006.map -o $(BUILD)/chain-node-006.elf src/startup.S src/node_boot.c src/link.c src/flashw.c $(WS) $(MB)/rc.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/chain-node-006.elf $(BUILD)/chain-node-006.hex
	"$(OBJCOPY)" -O binary $(BUILD)/chain-node-006.elf $(BUILD)/chain-node-006.bin
	@"$(SIZE)" $(BUILD)/chain-node-006.elf

# ── ⑤b **006 的 app**（链接在 APP_BASE = 0x4000）＋ 006 的 IAP 主控（2026-12-29 加）──
#   和 ②/②b/③ 一模一样，只换 `-DCHIP_V006` / `ld/ch32v006_app.ld` / 补齐按 **256 B**（页大小）
$(BUILD)/chain-app-006.hex: src/startup.S src/app.c src/link.c src/chain.h src006/regs_v006.h $(WS) ld/ch32v006_app.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) -DCHIP_V006 -Isrc006 $(LDFLAGS) -T ld/ch32v006_app.ld -Wl,-Map=$(BUILD)/chain-app-006.map -o $(BUILD)/chain-app-006.elf src/startup.S src/app.c src/link.c $(WS) -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/chain-app-006.elf $(BUILD)/chain-app-006.hex
	"$(OBJCOPY)" -O binary $(BUILD)/chain-app-006.elf $(BUILD)/chain-app-006.bin
	@"$(SIZE)" $(BUILD)/chain-app-006.elf

$(BUILD)/app_img_006.h: $(BUILD)/chain-app-006.hex tools/bin2h.py
	$(PY) tools/bin2h.py $(BUILD)/chain-app-006.bin $(BUILD)/app_img_006.h 256

$(BUILD)/chain-master-006.hex: src/startup.S src/master.c src/link.c src/chain.h src006/regs_v006.h $(BUILD)/app_img_006.h ld/ch32v006_node.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) -DCHIP_V006 -Isrc006 -I$(BUILD) $(LDFLAGS) -T ld/ch32v006_node.ld -Wl,-Map=$(BUILD)/chain-master-006.map -o $(BUILD)/chain-master-006.elf src/startup.S src/master.c src/link.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/chain-master-006.elf $(BUILD)/chain-master-006.hex
	"$(OBJCOPY)" -O binary $(BUILD)/chain-master-006.elf $(BUILD)/chain-master-006.bin
	@"$(SIZE)" $(BUILD)/chain-master-006.elf

# ── ⑥ 1010 灯珠电流测试固件（白/红/绿/蓝 各 2 s 满亮循环）──
#   用途：确认新买的 WS2812C-1010「5 mA 版」（白 ≈15 mA vs 普通 ≈60 mA）
#     · `led-test-003.hex` = **CH32V003**（4 块老的 003 转接板）→ WCH-LinkUtility 目标 CH32V003
#     · `led-test-006.hex` = **CH32V006**（节点板）   → 目标 CH32V002/4/5/6/7
#   ⚠ 会顶掉板上的原固件 ⇒ 测完重烧 build/chain-node.hex / chain-node-006.hex
led-test: $(BUILD)/led-test-003.hex $(BUILD)/led-test-006.hex

$(BUILD)/led-test-003.hex: src/startup.S src/led_test.c $(WS) $(MB)/ws2812.h ld/ch32v003_node.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) $(LDFLAGS) -T ld/ch32v003_node.ld -Wl,-Map=$(BUILD)/led-test-003.map -o $(BUILD)/led-test-003.elf src/startup.S src/led_test.c $(WS) -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/led-test-003.elf $(BUILD)/led-test-003.hex
	@"$(SIZE)" $(BUILD)/led-test-003.elf

$(BUILD)/led-test-006.hex: src/startup.S src/led_test.c src006/regs_v006.h $(WS) $(MB)/ws2812.h ld/ch32v006_node.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) -DCHIP_V006 -Isrc006 $(LDFLAGS) -T ld/ch32v006_node.ld -Wl,-Map=$(BUILD)/led-test-006.map -o $(BUILD)/led-test-006.elf src/startup.S src/led_test.c $(WS) -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/led-test-006.elf $(BUILD)/led-test-006.hex
	@"$(SIZE)" $(BUILD)/led-test-006.elf

# ── ⑦ U1 主控固件 · **CH32V006F8U7**（2026-12-25：主控也换成 006 ⇒ 烧录只认 CH32V002/4/5/6/7 一档）──
#   与 `u1-master.hex` 同一份源码（`master_uart.c`），只换：`-DCHIP_V006` / `-Isrc006` / `ld/ch32v006_node.ld`
#   外形/脚序与 `CH32V003F4U6` **逐脚相同**（QFN20 drop-in）⇒ 主板图与接线一个字不用改 ✓
#   ⚠ 上机先验 UART：`PD5`(TX) 115 200 8N1 的位宽应 ≈ 8.68 µs（BRR=69 @8 MHz）；
#     若量到 ≈2.9 µs（= 24 MHz）⇒ 把 `master_uart.c` 的 `USART1_BRR` 改成 `24000000/115200`
$(BUILD)/u1-master-006.hex: src/startup.S src/master_uart.c src/link.c src/chain.h src006/regs_v006.h ld/ch32v006_node.ld
	$(MKDIR)
	"$(CC)" $(CFLAGS) -DCHIP_V006 -Isrc006 $(LDFLAGS) -T ld/ch32v006_node.ld -Wl,-Map=$(BUILD)/u1-master-006.map -o $(BUILD)/u1-master-006.elf src/startup.S src/master_uart.c src/link.c -lgcc
	"$(OBJCOPY)" -O ihex $(BUILD)/u1-master-006.elf $(BUILD)/u1-master-006.hex
	@"$(SIZE)" $(BUILD)/u1-master-006.elf

.PHONY: all clean led-test
