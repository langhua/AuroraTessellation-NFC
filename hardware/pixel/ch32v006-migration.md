# CH32V003 → CH32V006 迁移方案（2026-12-18 草案 ／ ★ 2026-12-21 已定型号 `CH32V006F8U7`）

> ★★ **2026-12-20 用户明确**：「**这个无源功能是必须有的，换低压芯片就是要这个闪灯啊**」
> ⇒ **无源闪灯（手机贴上 ≈0.7–1 cm 闪一下）＝ 硬需求**，不是副产品；
> 换 CH32V006 的唯一目的就是它 ⇒ **W5 的验收以「无源下灯真的会闪」为准** ✓
> （同日的实测：4 颗 `PESD5V0S1BA` 全装上，无源**照样能闪** ✓ —— 见 `README.md` §9g）

> 起因：无源（能量采集）下 `BR+` 只在 **2.4–2.76 V** 晃，而 CH32V003 的
> **VDD min 2.7 V / POR 上限 2.68 V** ⇒ MCU 在门限上「起—塌—起」打嗝/复位。
> 已经试过固件侧的办法（两段式 + WFI 睡眠 + 先睡 20 ms + 快速读），**还是点不亮** ⇒ 换芯片。

> ★★ **2026-12-21 23:5x 用户定型号：`CH32V006F8U7`**（`CH32V006DS0` 型号表）——
> **QFN20 3×3 / 0.4 mm ｜ 62 K Code Flash ＋ 8 K RAM ｜ 18 I/O ｜ 2 串口 / 1 I2C / 1 SPI ｜
> ADC 8+2 ｜ OPA×1（3 路轮询）｜ 105 °C** ⇒ 不是 §2 里「好焊」的 TSSOP20 `F8P7`，而是
> **和 `CH32V003F4U6` 逐脚 pin-compatible 的 QFN20**（脚序 1 PD7 / 2 PA1 / 3 PA2 / 4 VSS / 5 PD0 /
> 6 VDD / 7 PC0 / 8 PC1 / 9 PC2 / 10 PC3 / 11 PC4 / 12 PC5 / 13 PC6 / 14 PC7 / 15 PD1 / 16 PD2 /
> 17 PD3 / 18 PD4 / 19 PD5 / 20 PD6 ＋ EPAD=VSS —— 见库件 `svg/CH32V006F8U7/gen_part.py` 头注释
> 「*pin compatible with CH32V003F4U6 — drop-in*」）
> ⇒ 转接板 ＋ 台架图 117 的 20 个孔位**不用重排**（W3 从「重排」降级成「换件 ＋ 逐脚复核」✓）。
> ⚠ **别买错**：同一个 QFN20 封装的 **`CH32V006F4U6` 只有 16 K / 4 K**（型号表里那行）—— `F8` 才是 62 K。
> ★ **存储不再紧**：CH32V003 那套「6 KB 只剩 52 B」（`APP_BASE` 0x1800 → 0x2000 那次）在 V006 上
> 没意义了 ⇒ 当初为省 B 砍掉/推迟的功能（ENUM 持久化、点阵字库、CDC 命令、800 kbit/s 缓冲）
> 都可以重新排进来 ✓
> ⚠ 内核从青稞 **V2A（RV32EC）→ V2C（RV32EmC）** ⇒ 编译选项 `-march=rv32ec` → **`-march=rv32emc`**
> （带 M：硬件乘除），`regs.h` 要按 CH32V006 重写（W2），`delay_ms` / `SysTick` / 45 kbit/s 位时序
> 全要重新标定 ⚠

## 1. 为什么是 CH32V006

| 项 | CH32V003（现在）| **CH32V006**（候选）| 出处 |
|---|---|---|---|
| VDD | 2.7–5.5 V | **2.0–5.5 V** | CH32V003DS0 / CH32V006DS0 §1.4.3 |
| POR/PDR 阈值（上升）| 2.32 / 2.50 / **2.68 V** | 1.7 / 1.85 / **2.0 V** | 两张 DS 的电气特性表 |
| POR/PDR 阈值（下降）| — | 1.6 / 1.75 / 1.9 V | CH32V006DS0 表 3 |
| 内核 | 青稞 RISC-V2A（RV32EC）| 青稞 **RISC-V2C（RV32EmC）** | DS 概述 |
| 主频 | 48 MHz | 48 MHz（HSI 24 MHz，可 PLL）| DS 概述 |
| Flash / RAM | 16 K / 2 K | **62 K / 8 K**（F8x7）| DS 型号表 |
| ADC | 12-bit，10 通道 | 12-bit，**8+2 路，3 Msps** | DS 概述 |
| 工具链 | MounRiver RISCV GCC | **同一套** MounRiver RISCV GCC | WCH 产品页 |
| 调试 | SWIO 单线（`PD1`）| SWIO 单线（`PD1`）✓ | DS 引脚表 |
| 需要注意 | — | **用 ADC 时 VDD ≥ 2.4 V** ✗⚠ | DS §1.4.3 原文 |

★ 关键收益：**MCU 能起来的最低电压从 2.7 V 降到 2.0 V**（留余量按 ≥2.1–2.2 V 设计）；
★ 关键限制：**ADC 仍需 VDD ≥ 2.4 V** ⇒ 量场强得等轨到 ≥2.4 V（和现在 2.76 V 时能测差不多）；
★ 关键不变：**LED（WS2812B-1010）手册要 3.5–5.5 V**（只有 V6/V7、2020-V6 才 3.3–5.5 V）——
  换 MCU 只解决「MCU 起得来」，**能不能亮还看轨能否充到 ≥3.3 V**。

## 2. 封装：★ 已定 QFN20 `CH32V006F8U7`（TSSOP20 备选 ／ QFN12 ✗）

| 型号 | 封装 | Flash/RAM | I/O | ADC | 判定 |
|---|---|---|---|---|---|
| **`CH32V006F8U7`** | QFN20（3×3, 0.4 mm）| 62 K / 8 K | 18 | 8+2 | ✓ **已定（2026-12-21 用户）** —— 和 `CH32V003F4U6` **逐脚 pin-compatible（drop-in）**，转接板不用换 |
| `CH32V006F8P7` | TSSOP20（0.65 mm）| 62 K / 8 K | 18 | 8+2 | 备选（好焊、脚全有；脚序与 QFN20 **不同**，见 §2.1）|
| `CH32V006F4U6` | QFN20（3×3, 0.4 mm）| **16 K / 4 K** | 18 | 8+2 | ⚠ 同封装但只有 16 K ⇒ **别买错** |
| `CH32V006D8U7` | QFN12（2×2）| 62 K / 8 K | **11** | **4 路** | ✗ **没有 PD5/PD6**（`ADC_IN5/IN6`）⇒ 不能用 |
| `CH32V005F6P6` | TSSOP20 | 32 K / 6 K | 18 | 8+2 | 备选（更便宜；无 OPA/TouchKey）|

★ QFN20（`F8U7`）脚序 = `CH32V003F4U6` 那一套（DS 表 2-1-2 / 库件 `svg/CH32V006F8U7/gen_part.py`）：
`1 PD7 ｜ 2 PA1 ｜ 3 PA2 ｜ 4 VSS ｜ 5 PD0 ｜ 6 VDD ｜ 7 PC0 ｜ 8 PC1 ｜ 9 PC2 ｜ 10 PC3 ｜
11 PC4 ｜ 12 PC5 ｜ 13 PC6 ｜ 14 PC7 ｜ 15 PD1/SWIO ｜ 16 PD2 ｜ 17 PD3 ｜ 18 PD4 ｜ 19 PD5 ｜ 20 PD6`
＋ **EPAD（脚 0）= VSS**（焊盘要接 GND）。

### 2.1 TSSOP20（`CH32V006F8P7`）脚位（DS 表 2-1-1 摘录）

| 脚 | 名称 | 我们要的用途 | 脚 | 名称 | 我们要的用途 |
|---:|---|---|---:|---|---|
| 1 | PD4 | | 11 | **PC1** | ✓ 链 `DATA_IN` |
| 2 | **PD5** | ✓ `RC` 放电脚 | 12 | PC2 | （链 RX 备选）|
| 3 | **PD6**（ADC_IN6）| ✓ **线圈包络 ADC** | 13 | PC3 | （链 RX 备选）|
| 4 | PD7/RST | | 14 | PC4 | （链 RX 备选）|
| 5 | PA1（XI）| | 15 | PC5 | （链 RX 备选）|
| 6 | PA2（XO）| | 16 | **PC6** | ✓ LED 数据（SPI_MOSI）|
| 7 | **VSS** | ✓ | 17 | PC7 | |
| 8 | PD0 | | 18 | **PD1/SWIO** | ✓ 烧录 |
| 9 | **VDD** | ✓ | 19 | **PD2** | ✓ 链 `DATA_OUT` |
| 10 | PC0 | （链 RX 备选）| 20 | PD3 | |

⇒ pixel 板需要的 6 个信号脚（`PC6` / `PD6` / `PD5` / `PD1` / `PC1` / `PD2`）**TSSOP20 全有** ✓；
`chain-iap` 的 RX 备选 `PC0..PC5` 也全有 ✓。

### 2.2 库件的转接板几何（W1 已落，买转接板照这个挑）

`CH32V006F8P7` 的面包板视图 = **绿色转接板 2 列 × 10 针、2.54 mm 网格**，
**两列针距 15.24 mm（6 格）**、针位与 `CH32V003F4U6` 的转接板**逐点一致**
⇒ 台架图 117 只是把 `U1` 原地换件再重连（不用重排面包板）。

⚠ 买 TSSOP20 转 DIP20 转接板时按这个挑：**2.54 mm 双排 10 脚、排距 15.24 mm（0.6″）**。
买到 **7.62 mm（0.3″）** 的那种也行，但要把 `svg/CH32V006F8P7/gen_part.py` 里的
`BB_CANVAS_W / BB_PIN_X`（+ 板宽）改成 3 格相位后重生成、重部署（`check_deploy --fix`）。

## 3. 工作包（W1–W5）

| # | 干什么 | 验收 |
|---|---|---|
| **W1** | **建库件**：`fritzing-parts-langhua` 里加 `CH32V006F8P7`（TSSOP20 ➜ **2×10（20 脚）转接板**，照 `CH32V002F4U6` 那套 `gen_part.py` 的写法）；`check_deploy` ✓ | `bb_probe`/`bb_precheck` 能认这颗件 |
| — | **W1 已完成 ✓**（库仓 `3ed71ca`）：`CH32V006F8U7`（QFN20，复用 CH32V002F4U6 生成器，画布/板宽/针距与 CH32V003F4U6 逐点一致）+ `CH32V006F8P7`（TSSOP20，新 `gen_part.py`）；两颗都进了 chips「MCU」小节 + 预览拼版，已部署到 MINE；库仓闸门 `run_checks` **7 过 / 0 不合格** | — |
| **W2** | **固件 port**：新 `regs.h`（CH32V006 的 GPIO/RCC/ADC/SysTick/TIM2 地址与位）；先编 **`min-bringup`**（LED + ADC + PD5 放电），再编 `chain-iap` | 能编出 hex；入口/向量表对；台架上灯亮、读数对 |
| **W3** | **台架图 117**：把 `U1` 从 CH32V003F4U6 换成 **`CH32V006F8U7`（QFN20，逐脚 pin-compatible）** ⇒ **20 个孔位不变**，只是换件 ＋ 逐孔复核（★ 2026-12-21 定型号后从「重排」降级 ✓）；`pixel_bench_nets.py` / 判据复核一遍 | `bb_probe` ✓、`audit_layout` = 基线 |
| **W4** | **文档**：`README.md` 的引脚表（§「引脚」那节）、`firmware/min-bringup/README.md`（§2 引脚表）、`bench-instruments.md` §13 记账 | — |
| **W5** | **实测**：① 无源下灯能不能亮/颜色随距离变；② `BR+` 在 MCU 睡着时能到多少；③ 有源 5 V 正常流程不变 | 记录数据 + 结论 |

## 4. 待核实（要 `CH32V006RM` / SDK，DS 里没有）

1. **寄存器映射**：GPIO（CFGLR 那套还在吗？）、RCC（APB2PCENR/APB1PCENR 位）、ADC（CTLR1/CTLR2/RSQR/ RDATAR 偏移）、`SysTick`（32 位系统时基）与 `TIM2`（WFI 唤醒用）——和 CH32V003 差多少？
2. **中断/向量表**：CH32V006 的 IRQn 表（`TIM2_IRQn` = ?）、PFIC 是不是同一套（`IENR` 0xE000E100）？
3. **ADC**：通道编号（`ADC_IN6` = PD6 ✓ 见引脚表）、内部参考/校准通道（`IN8 VREF`、`IN10 VCAL`）、10/12-bit 对齐与采样时间编码
4. **时钟**：HSI 24 MHz 复位默认？PLL 要不要开？（CH32V003 那套 `delay_ms` 的 SysTick 口径实测是 ~1 MHz，**CH32V006 要重新标**）
5. **SWIO 烧录**：CH32V006 的 WCH-LinkE 支持/固件版本；烧录协议和 CH32V003 同（1-line SWIO）吗？
6. **`WCH-LinkUtility` / `MounRiver` 里 CH32V006 的工程模板**（拿 EVT 的 `ch32v006` 例程对寄存器）

## 5. 风险

| 风险 | 说明 | 缓解 |
|---|---|---|
| **LED 3.5 V 门槛没解决** | 换 MCU 后轨还是 2.4–2.76 V（除非睡够让轨上 3.3 V）| W5 实测；不行就换 3.3 V 规格 LED（V6/V7）或加升压 |
| ADC 要 VDD ≥ 2.4 V | 无源时轨可能在 2.4 V 徘徊，读数会掉出规格 | 睡着把轨抬到 ≥2.4 V 再采 |
| 寄存器差异大 | 不是「换个件重编」就完事（内核换了）| W2 先只做 `min-bringup`，跑通再动 `chain-iap` |
| 台架链固件要重验 | `chain-iap` 的 45 kbit/s 位时序、`delay_ms` 口径都要重标 | 在 W2 之后单独一轮 |
| 库件/面包板重排 | ★ 定了 `F8U7`（QFN20，pin-compatible）⇒ 20 个孔位不变，只剩逐孔复核 | W3 复核一遍 |

## 6. 待确认（你点头我再动）

1. **封装**：`CH32V006F8P7`（TSSOP20）✓？ —— ★ **2026-12-21 已定：`CH32V006F8U7`（QFN20 ／ 62 K ／ 8 K）**
2. **范围**：先只迁 `min-bringup`（台架测场强），`chain-iap`（链固件）之后再说？还是一起迁？
3. **LED**：这次先不动（只看 MCU 起来后能不能亮）？还是同时把 LED 换成 3.3 V 规格的（WS2812B-V6/V7 / 2020-V6）？
4. **台架**：W1 库件 / W2 固件 / W3 图 —— 按这个顺序开始？

## 7. ch32fun 能不能用（2026-12-22 看过 ✓）

看的是 <https://github.com/cnlohr/ch32fun>（MIT）。本地 shallow clone 在 **`F:\git\ch32fun`**（不在本仓库里）。

| 它能给咱们的 | 对应到咱们 |
|---|---|
| `ch32fun/ch32x00xhw.h`（文件头写 "supports the CH32V00X and CH32M00X family"）+ `examples_x00x/` | **CH32V006 的寄存器/启动/链接脚本现成的** ⇒ W2 移植不用再手抄一遍 `regs.h` |
| `ch32v003hw.h` / `ch32v20xhw.h` / `examples_usb/USBFS/` | 对照用（U2 的 USB-CDC 是我们自己写的）|
| `minichlink`（`minichlink.exe` 已编好，带 `libusb-1.0.dll`）| 命令行烧录 ＋ **printf over SWIO** ＋ gdb；★ 见下面「没走这条路」|

**决定（2026-12-22，用户）：不用 minichlink。**
- Windows 上它要 **WinUSB**：`libusb_open() = -5`（WCH-LinkE 的 MI_00 现在是 WCH 自己的 `WCH-LinkRV` 驱动）
  ⇒ 得装 `misc\drivers_for_WCH-LinkE\R0-1v3\WCH-Link_(Interface_0).inf`（管理员）或 Zadig，
  **装完 WCH-LinkUtility / WCHISPTool 就认不到 LinkE**（要卸载驱动再拔插才回得来）—— 不折腾，继续用 WCH-LinkUtility。
- ⇒ **ch32fun 对咱们的价值只剩「V006 移植时借它的头文件/链接脚本/例子」** ✓
- 副产品：`chain-iap` 的 Makefile 现在也顺手出 `.bin`（`chain-node.bin` / `u1-master.bin` / `chain-master.bin`）——
  WCH-LinkUtility 和 minichlink 都能吃 ✓
## 8. W2 进展（2026-12-22：先做了**节点固件**，没做 min-bringup）

用户：「006 到了，3 个节点用 006」⇒ 直接给 **`chain-node`** 做了 V006 版（`min-bringup` 的 V006 版还没做）。

| 项 | 结果 |
|---|---|
| 寄存器 | **几乎全同 CH32V003**（核过 ch32fun `ch32x00xhw.h`）：GPIO/RCC/ADC/FLASH 基址与偏移、RCC 使能位、ADC SAMPTR2 的 SMP6 位、引脚 PD6=A6 等 ⇒ 新 `chain-iap/src006/regs_v006.h` 照 `min-bringup/src/regs.h` 抄，只改注释与 `TICKS_PER_MS` 待标 |
| 编译选项 | **不变**（`-march=rv32ec -mabi=ilp32e`）—— ch32fun 给 CH32V006 也是这么编的（`ch32fun.mk`）|
| 链接脚本 | 新 `chain-iap/ld/ch32v006_node.ld`：62 K Flash / 8 K RAM（`ch32fun.ld` 的 `TARGET_MCU_LD==7` 同）|
| IAP | **不做**（V006 Flash 页 = **256 B**，DS `tprog_page 页（256 字节）`）⇒ `flashw.c` 的 `CHIP_V006` 是空壳 |
| 产物 | `build/chain-node-006.hex`（文本段 6028 B / .bin 6040 B）|
| 待标 | **`TICKS_PER_MS`**（链上位宽全靠它）——烧完用 LA 看 '0' 4 µs / '1' 16 µs / 起始 26 µs，不对就改 `regs_v006.h` 那一行 |

★ 顺带把「多节点台架判据」写进 `chain-iap/README.md` §11.12（2 颗最少、3 颗多验中间节点）。
## 9. 台架图 117（U1 → CH32V006F8P7 TSSOP20）：**还没成**，卡在两处（2026-12-22 晚）

用户焊的是 **TSSOP20 的 `CH32V006F8P7`**（不是 QFN20 `F8U7`）⇒ 图 116 的 `U1` 要按 TSSOP20 脚序接。
两个件的**转接板几何逐个相同**（2×10、列距 6 格）⇒ 孔位不动，只是**哪个孔现在叫哪个信号**变了：

| 信号 | 图 116（CH32V003F4U6）| 换成 CH32V006F8P7 后 |
|---|---|---|
| VDD | pin25G | **pin22G** |
| VSS | pin27G | **pin24G** |
| PC1（DATA_IN）| pin23G | **pin21C** |
| PD2（DATA_OUT）| pin26C | **pin29C** |
| PD6（A6/RC）| pin30C | **pin28G** |
| PD5（放电）| pin29C | **pin29G** |
| PC6（LED）| pin23C | **pin26C** |
| PD1（SWIO）| pin25C | **pin28C** |

（全 20 脚：新 = 旧连接器号 **+3**（对 20 取模）⇒ 脚名换了一格。）

**已做好的工具**（都进了仓库 ✓）：
- `pixel_bench_nets006.py` —— 台架网表去掉 `U1.EPAD`（TSSOP20 没 EPAD 脚）
- `swap_u1_006tssop.py` —— 把 116 的 `U1` 换件（件文件换成 fzpz 那 5 个 / 删 connector20 / 删旧导线回指 / 删原理图-PCB 视图）
- `nudge_bb.py` —— 面包板件按**列**平移（改几何 x ＋ 孔号）

**卡住的两处**：
1. **同一条 bus 撞网**：换件后 `U1.PD5`（RC）落在 col29 上半区，和 `R2.1`/`R3.2`（DATA_IN_C）同 bus
   ⇒ `bb_route4` 报 `[SHORT] bus 2/9/J carries DATA_IN_C, RC`。已定改法：`R2 +1 列`、`R3 +2 列`
   （`nudge_bb.py … R2 +1 R3 +2`）—— 挪完短路消失 ✓
2. **`bb_route4` 连原图 116 都重布不出来**（`COIL_A`：`L1` 那条 bus 没空孔）⇒
   116 的线不是「一个路由跑出来的」，是当年一个个脚本 ＋ 手改攒的 ⇒ 新图只能**外科手术**地改线
   （把 8 个信号那几条线端从旧 bus 挪到新 bus），不能整体重布。
   ⇒ **图 117 待做**；先按上表手工接线（另：`R2` 挪 1 列、`R3` 挪 2 列）。