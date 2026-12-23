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
> ⚠ **2026-12-22 实际走的是 TSSOP20**（用户焊的是 `CH32V006F8P7`）：**孔位不动、但脚序转 3 位**
> ⇒ 8 条网要重落点 ⇒ 图 117 是**就地改线**做的，见 §9 ✓。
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
⇒ 台架图 117 只是把 `U1` 原地换件再重连（**不用重排面包板**，但**要改线** —— 脚序转 3 位，见 §9 ✓）。

⚠ 买 TSSOP20 转 DIP20 转接板时按这个挑：**2.54 mm 双排 10 脚、排距 15.24 mm（0.6″）**。
买到 **7.62 mm（0.3″）** 的那种也行，但要把 `svg/CH32V006F8P7/gen_part.py` 里的
`BB_CANVAS_W / BB_PIN_X`（+ 板宽）改成 3 格相位后重生成、重部署（`check_deploy --fix`）。

## 3. 工作包（W1–W5）

| # | 干什么 | 验收 |
|---|---|---|
| **W1** | **建库件**：`fritzing-parts-langhua` 里加 `CH32V006F8P7`（TSSOP20 ➜ **2×10（20 脚）转接板**，照 `CH32V002F4U6` 那套 `gen_part.py` 的写法）；`check_deploy` ✓ | `bb_probe`/`bb_precheck` 能认这颗件 |
| — | **W1 已完成 ✓**（库仓 `3ed71ca`）：`CH32V006F8U7`（QFN20，复用 CH32V002F4U6 生成器，画布/板宽/针距与 CH32V003F4U6 逐点一致）+ `CH32V006F8P7`（TSSOP20，新 `gen_part.py`）；两颗都进了 chips「MCU」小节 + 预览拼版，已部署到 MINE；库仓闸门 `run_checks` **7 过 / 0 不合格** | — |
| **W2** | **固件 port**：新 `regs.h`（CH32V006 的 GPIO/RCC/ADC/SysTick/TIM2 地址与位）；先编 **`min-bringup`**（LED + ADC + PD5 放电），再编 `chain-iap` | 能编出 hex；入口/向量表对；台架上灯亮、读数对 |
| **W3** | **台架图 117**：把 `U1` 换成 **`CH32V006F8P7`（TSSOP20，用户实际焊的那颗）** ⇒ 脚序整体转 3 位 ⇒ 8 条网**全部重落点**（`swap_u1_006tssop.py` ＋ `rework_u1_006.py`，见 §9 ✓）；`pixel_bench_nets006.py` / 判据复核一遍 | `bb_probe` ✓、`audit_layout` ≤ 基线 |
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
## 9. 台架图 117（U1 → CH32V006F8P7 TSSOP20）：**做好了 ✓**（2026-12-22 晚）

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

（全 20 脚：新 = 旧连接器号 **+3**（对 20 取模）⇒ 脚名换了一格；`pixel_bench_nets006.py` 的 `EXPECT` 就是按这张表重编的 ✓）

### 9.1 怎么做的（两步，都能重放）

```
py -X utf8 swap_u1_006tssop.py pixel-breadboard116.fzz _work\bb117_skel.fzz   # ① 换件
py -X utf8 rework_u1_006.py    _work\bb117_skel.fzz    _work\bb117.fzz        # ② 就地改线
```
- **① `swap_u1_006tssop.py`**：`U1` 换成 `CH32V006F8P7`（件文件换 fzpz 那 5 个 / 删 `connector20` EPAD / 删旧导线回指 / 删原理图-PCB 视图）。
- **② `rework_u1_006.py`**（新 ✓）：**外科手术式就地改线** —— 为什么不能拿 `bb_route4` 重布 ✗ 两条：
  1. TSSOP20 脚序整体转 3 位 ⇒ 8 条网的落点**全部**要动；
  2. `bb_route4` 连**原图 116 自己**都重布不出来（`COIL_A`：`L1` 本体盖住 `col5` 全部空孔 ⇒ 硬闸门拦下 ✗）
     ⇒ 116 的线是当年一个个脚本＋手改攒的 ⇒ 只能改，不能重布 ✓。

### 9.2 改完的落点（**接面包板就照这张表**）

| 网 | 新脚位 | 落在哪个孔 | 怎么接的 |
|---|---|---|---|
| `5V` | `VDD` col22 上 | `pin22J`（＋`pin22Y` 接 Y 轨）| 原 col25 那根**整根左移 3 列** |
| `GND` | `VSS` col24 上 | `pin24J`（＋`pin24Z` 接 Z 轨）| 原 col27 那根整根左移 3 列 |
| `RC` | `PD6` col28 上 | `pin28H` ← `pin19H`（R1/C1 那侧）| 走 `y=83.5` 走廊（板子上沿与 H 行之间）|
| `RC` | `PD5` col29 上 | `pin29H` ← `pin32G`（D4 那侧）| 同一条走廊，另一头 |
| `RC` 两脚相连 | — | `pin28J ↔ pin29J` | 一根本地短跳线 |
| `DATA_IN` | `PC1` col21 下 | `pin21A` ← `R3.1` | `R3` 整只挪到板子下方（`R3.2` → `pin25A`）|
| `DATA_IN_C` | （不占片上脚，停放）| `pin27H/I/J` ＋ `pin25A/B` | 见 §9.3 ⚠⚠ **这两条「停放列」里还插着 `U1` 的 pin 4（`PD7/RST`，`pin27G`）和 pin 15（`PC5`，`pin25C`）** ⇒ 见 §10.1（RST 被 DATA 复位）|
| `LED_DIN` | `PC6` col26 下 | `pin26B` ← `R5.1`；`R5.2` 仍 `pin34A` | `R5` 右移 3 列 |
| `SWIO` | `PD1` col28 下 | `pin28A` ← `pin42B`；`D7.2` = `pin28B` | 原 col25 那根右移 3 列；`D7` 右移 3 列 |
| `DATA_OUT` | `PD2` col29 下 | `pin29A` ← LA`CH2`；`pin29B↔pin30B`；`pin30A` ↔ `R4` | 整组右移 3 列 |
| `GND`（停放）| — | `pin27A`（→`pin27X` X 轨）＋ `D7.1 = pin27B` | 跟着 `D7` 右移 3 列 |

### 9.3 `DATA_IN_C` 为什么绕了一大圈（★ 这张图唯一「不像手画」的地方）

`DATA_IN_C` 要接 3 个端子：`R3.2`、`R2.1`、**链 DATA**（`J1.3`/`LA0.CH0` 那条总线）。而：
- `U1` 转接板本体框 `x 162…256.5 / y 85.5…148.5` ⇒ 上半只剩 `H/I/J` 三行、**下半只剩 `A/B` 两行**（每条 bus 只有 2 个空孔）；
- `C1`（`x 149…166 / y 37…77`）堵死**左**走廊在上半的出口、`R2`（`x 242…280 / y 67.7…76.2`）堵死**右**走廊
  ⇒ 上下半之间只能从 `x≈157`（爬不到 `y<77`）或 `x≈263…266`（爬不到 `y<76`）绕。

⇒ 结论：**「3 个端子」放不进下半（2 孔/bus）** ⇒ 只能 `R3.2` 留在下半（col25 下）、`R2.1`＋链线在上半（col27 上），
中间一根**绕行线**接起来：`pin25B → y=157.5 往左 → x=157 上行 → y=81（H 行）→ pin27H` ✓
（同一根线上还顺手把 `R2` 本体**上移 4.5**（行距一半）——不移的话 `R2` 本体底边 76.2 到 `pin29H` 孔口 79.5
只剩 3.3 单位，链线挤不过去 ✗ 实测）。

### 9.4 闸门（117 / 116 都跑过 ✓）

| 检查 | 117（= 用户手改稿收拾干净那一版）| 116（对照）|
|---|---|---|
| `bb_probe --nets=pixel_bench_nets006.py` | **✓ 15/15 连通、无短接** | ✓ 15/15（配 `pixel_bench_nets.py`）|
| `audit_layout` | **11 处**（①0 ②3 ③0 ④3 ⑤0 ⑥5）| 14 处（②多 3、⑥多 0）|
| 导线压件本体 | 3 条（`J2`/`L1`/`U1` 全是 116 就有的老账）| 4 条 |
| `render_bb` 脚位自检 | 20 脚 / 腿全部落孔（Δ=0.00）| — |

- 顺带修了 `pixel_bench_nets.py` 的 **LA0 记账**（12-21 把 `CH0` 改抓**链 DATA**、`CH2` 抓 `PD2`，网表没跟上 ⇒
  116/117 都报「`LED_DIN` 断 1 ＋ `DATA_IN_C`/`LED_DIN` 短接」假警报 ✗）⇒ 现在 **116 也 15/15 干净** ✓。
- 试过但**没采用**的两条：`nudge_bb.py`（按列平移 `R2`/`R3`）在「`R3` 得跨上下半」时不够用；
  绕右走廊的 `DATA_IN_C` 连线一头撞进 `R2` 本体（`x 242…280`）✗。

### 9.5 用户手改那一版（`pixel-breadboard117_byHand.fzz`）→ 收拾了 5 处

用户 12-22 晚手改了一版（`*_byHand.fzz` 被 `.gitignore` 挡在仓库外 ✓，**没入库**）：重画了 `LA0` 探头
（`CH0 → pin52I … pin37F`、`CH2` 改走**板外** `y=261`）、把 `SWIO` 拉直（x=234 直下 W 轨）、
`Wire90015730` 改成 `pin30A→pin32A` 直连。**这些都保留** ✓；只改回 5 处：

| # | 症状（12-22 检查）| 改法（`fix117_byHand.py`）|
|---|---|---|
| ① | `R3.connector0` 落 **`pin22A`** ⇒ `DATA_IN` 断成两片（`U1.PC1` = `pin21C` 在 col21）| 腿回 `pin21A` |
| ② | RC 左路改走 **row I（y=72）** ⇒ 压住 `pin27I`（链线的孔）78% | 回 `y=83.5` 走廊，落 `pin28H`（`pin28I` 空出来）|
| ③ | DATA_OUT 竖线（x=243）**穿过 `R5` 本体**（x 242…280 / y 175.7…184.2）| 竖段挪 x=238，到 `y=170` 再斜进 `pin29A` |
| ④ | DATA_IN_C 连线竖段贴在 **x=162.08 = col20 那一列孔**上（`pin20B…pin20H` 全被压）| 回 `x=157` ＋ `y=157.5` |
| ⑤ | `Wire90015726`（`pin19F↔pin19E`）＝ 旧「RC 走 col19 下半」的过桥线；117 的 RC 从 `pin19H`（**上半**）进 ⇒ col19 下半（19DN）一个件都没有了 | **删掉**（12-22 用户点名：没用途）|

```
py -X utf8 fix117_byHand.py pixel-breadboard117_byHand.fzz _work\fix117.fzz   # → 发布成 pixel-breadboard117.fzz
```

- 收拾完：`bb_probe` **15/15** ✓、`audit_layout` **11 处**（比第一版 12 少 1 条 —— 用户重画 `LA0` 把老账
  `pin37H` 那条修掉了 ✓，② 现在只剩 `pin38B`/`pin44J`/`pin46J` 三条老账）。
- 评分点：`Wire90021866/67`（DATA_OUT）现在从板外 `y=261` 上来 —— **板外的线**不是错，只是要跟
  「沿板边」区分开；真要沿板边走就把 `y=261` 拉回 `y≈205…210`。
- ★ `fix117_byHand.py` 已改成**幂等**（12-23 00:0x 踩过 ✓）：用户 23:56 把 `*_byHand.fzz` 换成了「已经发出去的那版 117」（= 上面 ①–④ 都改过的）⇒ 脚本再跑一遍把 3 根线**又加了一遍**（`Wire90021985/6/7` 变孤儿、`Wire90021988/9/90` 重复）✗。现在每条先看「是不是已经改过」✓：在已发版上重跑只会做 ⑤（再跑一遍则一条都不做 ✓）。

## 10. 上机实测（2026-12-23 晚，117 ＋ 006，单板模式）

用户焊好 117、烧 `build/chain-node-006.hex`（WCH-LinkUtility：目标 CH32V006 / SWIO / 35-35 成功 ✓）后判到的三件事：

| # | 现象 | 原因 | 处置 |
|---|---|---|---|
| ① | 灯：白闪 → 闪红 → 再白闪（周期 ~1 s），**一亮灯就复位** | **`CH213` 脚 1（GND，`pin59F`）漏接** ⇒ 芯片没地、栅极驱动不工作，只剩体二极管 ⇒ `5V` 从 5.05 V 掉到 **3.7 V**（正常 50 mA 下应 ≈5 mV）⇒ 1010 灯要 ≥3.5 V，一亮就塌 | 接上 `pin59F`→`pin59J`→`Z` 轨 ⇒ **4.98 V** ✓（记 README §8d / bench-instruments §A2）|
| ② | 接上"DATA"就**死亮白灯**（拔掉 DATA 就正常）| 台架上没有链主控（主控在 `pixel-main-breadboard.fzz` 那块：`U1` CH32V003 烧 `u1-master.hex`）；那根 DATA 接的是 **nanoCH32V203 的 UART 脚** ⇒ 006 偶尔解出「合法帧」但 `cmd` 不是 `ENUM`/`READV` ⇒ 走 `node_boot.c` 的「收到任一合法帧 → `led(255,255,255)`」白闪那条路 ✗ | 单板测试时 **DATA 那根空着** ✓；要跑链上再接主控 |
| ③ | 手机 NFC 拿近 ⇒ 还是复位（短掉 CH213 也一样）| 示波器/电压表 **Vmax = 6.388 V**（底 4.947 V）⇒ 就是 README **§G6** 那条：**手机场源 ≥ 2 cm**（1.5 cm 已贴 5.3 V 线，贴死 ⇒ ≥5.8 V 过压）✗ | 手机 **≥ 2 cm** 再试；要支持"贴死"得在 `5V`–`GND` 上并一只**会泄流**的钳位（`D4` 只转嫁能量、`D5` 是 ESD 管 ~10 V 才动作 ⇒ 都挡不住 6 V）|

| ④ | **接上主控的链 DATA ⇒ 节点一帧也收不到、灯常白**（`-5.sr`：PD2 上每帧一个 1 ms 脉冲；`-6.sr` 里连 `diag3` 的 100 ms 等待都被帧**截断**在帧尾 +45 µs）| ★★ **`U1` pin 4 = `PD7/RST` 被插进了 `pin27G`，和 `DATA_IN_C`（`pin27H/I/J`）同一列上半** ⇒ DATA 线上每个**低脉冲**都把芯片按住复位（帧尾最后一下松手后 ~45 µs 才起来）⇒ **一帧一复位** ⇒ 永远停在开机白闪 | 见 §10.1（挪线 / 关外部复位脚 / 掰开 pin 4）|

★ 顺带确认：**单板模式（NFC → 蓝/绿/黄/橙/红 档位色）在 006 上跑得通 ✓** —— `rc.c` 的 ADC/RC 放电、`ws2812_gpio.c` 的灯、`delay_ms` 的 SysTick 口径都对
（`TICKS_PER_MS` 还是 1000，等有主控出帧了再用 LA 量 4/16/26 µs 复核）。

### 10.1 ★★ `PD7/RST` 落在 `DATA_IN_C` 那一列（2026-12-23 深夜定位，**当前台架的头号坑**）

**证据链**（`_work/la/iap-master1node006-5.sr` / `-6.sr`）：

| 抓包 | 看到什么 | 说明 |
|---|---|---|
| `-5.sr`（diag2 ＋ 主控发帧）| D0 上 **256 帧全对**（16 ENUM ＋ 240 READV，CRC8 全过）；D2（PD2）上**正好 256 个**事件，每个 = `7.5 µs 低 → 2 µs 高 → ~998 µs 低`，起点 = 帧尾 +143 µs | 这形状 = `diag2` 的 **M0**（`link_tx_init()` 的 7.5 µs 瞬态 ＋ 1000 tick 低）⇒ **每帧重启一次**；M1/M2/M3 一个都没出现（重启后 41 ms 就被下一帧按回去，`delay_ms(600)` 永远走不完 ⇒ **灯常白** ✓）|
| `-6.sr`（`diag3` 标尺，**根本不收帧**）| A 段 3 下 `1000/1000 tick` = **999/1001 µs** ⇒ **tick = 1 µs ✓**；C 段 `tx_byte(0xAA)`、D 段 `frame_send` 波形**完全正确**（26.5 / 4.5 / 16.5 µs）⇒ **PD2 和 `tx_byte` 没问题**；但 F 段（`wait(100000)` = 100 ms 低）有 70 次被**截断在 ~8.97 ms**，每次都恰好是 **帧尾最后一下 +45 µs** | 芯片在帧期间被**按住复位**；`diag3` 不碰 RX ⇒ 只能是**别的脚**在复位它 |

**根因**：`CH32V006F8P7`（TSSOP20）**pin 4 = `PD7/RST`（外部复位输入）**，而 116→117 的「脚序 +3 位」把它送到了 **`pin27G`**；
`pin27G` 所在的那条 **col27 上半**（F/G/H/I/J 同一节点）正是 **`DATA_IN_C`**（`R2.0 = pin27J` ＋ 绕行线 `pin27H`/`pin27I`）⇒
**复位脚 = 链 DATA 线**：空闲时高（R2 4.7 k 上拉到 5 V ⇒ 芯片能跑），一帧里几十个低脉冲 ⇒ 一直复位，直到帧尾。

同一根因还带出两处「停放」短接（现在都是输入，**暂时无害**，但建议一起收拾）：

| 脚 | 落孔 | 同一列上半/下半里还有 | 后果 |
|---|---|---|---|
| pin 4 = `PD7/RST` | `pin27G` | `R2.0`（`pin27J`）＋ `pin27H`/`pin27I` = **`DATA_IN_C`** | ★ **每帧复位芯片**（就是本坑）|
| pin 15 = `PC5` | `pin25C` | `pin25A`(`R3.1`) ＋ `pin25B` = **`DATA_IN_C`** | `PC5` 也挂在 DATA 上（`pick_rx_pin` 会把它当候选，好在它与 PC1 **并列时取 PC1** ✓）|
| pin 17 = `PC7` | `pin27C` | `pin27A`(→X 轨 GND) ＋ `pin27B`(`D7.1`) = **`GND` 停放** | `PC7` 接地（没用这只脚，无害）|

**为什么闸门没拦住**：`bb_probe --nets=pixel_bench_nets006.py` 只检查 `EXPECT` 里**列出的网**（15 条）——`U1.connector3/14/16` 不在任何网里（「未接」），
它们落在别的网那一列属于「**多出来的脚**」⇒ 15/15 照样通过 ✗。**待补一条闸门**：`U1` 的每个 connector 落点所在的「列半条」，
除了它自己那条网（`EXPECT` 里有的）不许再有别的东西（零件脚或导线）。

**怎么修（三选一）**：

| 方案 | 做法 | 评价 |
|---|---|---|
| **A ✓ 硬件（正解）** | 把 `DATA_IN_C` 那 3 个点（`R2.0 = pin27J`、`pin27H`、`pin27I`）**整组挪到另一根空列**；`col27 上半` 只剩 pin 4，再拉一根跳线到 **5 V**（`Y` 轨 / `pin22J`）——或者留空（复位脚内部有上拉）| 一劳永逸 ✓ 顺手把 `PC5`/`PC7` 那两处也挪开 |
| **B 选项字节（最快）** | WCH-LinkUtility →「芯片配置」把**外部复位引脚**关掉（截图里那个下拉：「使能外部复位引脚并忽略 12ms 内状态」⇒ 换成不使能 / PD7 当 GPIO），重新烧 diag3 → 帧再也不会复位 | 先验证诊断 ✓，但引脚还挂在 DATA 上（当 GPIO 悬空，无害）|
| **C 临时** | 把 `U1` 的 **pin 4 那只脚掰出面包板**（悬空） | 1 分钟能试；悬空脚怕干扰，只当临时 |

**一分钟验证**（万用表通断档）：`U1` pin 4（`pin27G` 那只脚／转接板上 pin 4 焊盘）↔ `pin27J`（`R2` 那一腿）应 **0 Ω**；pin 4 ↔ 5 V 应 **4.7 kΩ**（= R2）。

### 10.2 ★ 已做 ✓：修法 A ⇒ **台架图 118**（`pixel-breadboard118.fzz`）

用户 12-23 23:5x 选定 **A**（改图，不动选项字节）。生成脚本 **`rework118_rst.py`**（和 117 那套一样是就地改线，`Doc/qc` 写前自检）：

```
py -X utf8 rework118_rst.py pixel-breadboard117.fzz _work\bb118.fzz   # → 发布成 pixel-breadboard118.fzz
py -X utf8 <库仓>\tools\render_bb.py pixel-breadboard118.fzz pixel-breadboard118_preview.png 1800   # 预览 ✓（.svg 一起出）
```

| 动什么 | 原 | 新 |
|---|---|---|
| `DATA_IN_C` 的 3 个端子 | `pin27J`(=`R2.0`)／`pin27H`／`pin27I` | **`pin31G`／`pin31H`／`pin31F`**（col31 上半）|
| 绕行线水平段 | y=81（贴行 H）| **y=75**（躲开 `pin28H`/`pin29H`）|
| 链线 | `Wire90015721`（`pin27I`）| 换成 **x=266 竖向**下来到 `pin31F`（`Wire90015721` 删掉）|
| RC 右路拐点 | (261.11, 80.9)（**压在 `pin31H` 上**）| **(264, 85)** |
| ★ 新加 | — | **`pin27J` ↔ `pin27Y`（Y 轨 = 5V）** ⇒ `PD7/RST` 钉高 ✓ |

闸门（118 实测）：`audit_layout` **11 处 = 117 基线**（不多 ✓）；`bb_probe` 同样 5 项不过（= 基线，其中 ⑥ 还少 1 条）；
连通性核对：`U1.connector3`（pin 4）落进 **5V** ✓、`DATA_IN_C` 成员不变（`R2`/`R3`/`J1.2`/`LA0.0`）✓、
`PC5`（`pin25C`，仍在 `pin25A/B` 那条 DATA_IN_C 上）与 `PC7`（`pin27C`，仍在 GND 停放上）**保持原样**（都是输入，无害）。
`pixel_bench_nets006.py` 的 `EXPECT["5V"]` 已补 `U1.connector3` ✓。

⚠ 还欠：**闸门**（"未接的脚不许落在别的网的列上"—— 就是它漏掉了这个坑）；以及 `PC5`/`PC7` 那两处「停放短接」要不要一起收拾（本轮没动）。

### 10.3 ★ 用户手改稿（`pixel-breadboard118_byHand.fzz`）→ 收拾后**就是发出去的 118**

用户 12-24 0:28 手改了一版（图在 `*_byHand.fzz`，`.gitignore` 挡着不进库）：

- 改对的 ✓：`R2` 竖过来跨 **Y 轨（`pin31Y`）↔ `pin31J`**；`DATA_IN_C` 三端子在 **col31 上半**（`pin31F` 绕行线 / `pin31G` 链线 / `pin31J` R2）；
  `C2` 左移 2 列（`pin29Y`/`pin28Z`）；RC 重画成两条直线（`pin19H→pin28H`、`pin32H→pin29H`）；链线拉直（`pin31G→pin37G`）⇒ 线从 83 段减到 73 段。
  电气逐条核过：**全对 ✓**（`U1.connector3` 在 5V ✓、其它网不变 ✓）
- 审计上的两笔账（`fix118_byHand.py` 收拾）：
  | # | 症状 | 改法 |
  |---|---|---|
  | ① | 绕行线横段贴**行 B（y=153）**⇒ 盖 `pin26B`(R5)/`pin27B`/`pin28B`(D7)/`pin29B`/`pin30B`(DATA_OUT)，还压 D7 本体 | 横段挪到**行 B/A 中线 y=157.5**（离两排孔各 4.5 ⇒ 不遮）；`pin25B` 那头加个折角 |
  | ② | `R2` 两只脚对调（`connector0` 在 5V 轨、`connector1` 在 DATA 列）⇒ 网表按 connector 名判成「Y 轨上 5V 与 DATA_IN_C 短接」（`audit` ⑤ 1 处、`bb_probe` ①b）| 把 `R2` **绕原位转 180°**（改 `<transform>`）＋两条腿末点反解重算、两只脚的孔对调（`connector0→pin31J`、`connector1→pin31Y`）|
    ⚠ ② 的代价：电阻**色环方向反了**（图上变成「棕棕黑紫黄」）—— 电阻无极性、值不变，只是画法。
    ⚠ `leg()` 那套只对**没旋转**的件管用 ✗ ⇒ 旋转件要按 `abs = geom + (m11·x + m21·y + m31, m12·x + m22·y + m32)`
      反解腿末点（`fix118_byHand.py` 里就是这么算的 ✓）。

`py -X utf8 fix118_byHand.py pixel-breadboard118_byHand.fzz _work\bb118_fixed.fzz` ⇒ 发布成 `pixel-breadboard118.fzz` ✓
闸门：`audit_layout` **11 处**（= 117 基线 ✓ ② 回 3、⑤ 0）、`bb_probe` 那 5 项（= 基线 ✓）、连通 `U1.connector3`→5V ✓、`R2.connector0`→DATA_IN_C ✓。

★★ **实测：118 改完 ⇒ 复位停了 ✓**（`_work/la/iap-master1node006-8.sr`，板子上还是 diag3）：
  · diag3 的 `wait_ticks(100000)` 那 92 段，从「68 段被截断在 ~9 ms（帧尾 +45 µs）」变成 **25/25 全跑满 99.7 ms** ✓
  · 整个循环都正常：`A` 3×999/1001 µs ｜ `B` 17.96 ms ｜ `C` `tx_byte(0xAA)` ｜ `D` `frame_send` ｜ `F` 100 ms + 100 ms
  · 对照：`-7.sr`（线还没接对，跟 -6 一样）—— `68 段截断 / dt = 帧尾 +44.5…46.5 µs`
  ⇒ 下一步：烧 `build/chain-node-006.hex`（正常版）再看节点认帧 / 反向应答（`-9.sr`）。
### 10.4 ★ 正常固件（`build/chain-node-006.hex`）实测：`-9.sr` —— 节点在收/转发，但**一次都没答**

`_work/la/iap-master1node006-9.sr`（25 s、2 MS/s；CH0 = DATA（主控侧 `DATA_IN_C` / `LA0`），CH2 = 节点 `PD2` 下游）：

| 看什么 | 实测 | 说明 |
|---|---|---|
| ① 主控帧（CH0）| **256 帧、坏帧 0**：READV 240（idx 0…7 ×30）＋ ENUM 16（payload `00`）| 脉宽 4 / 16 / 26 µs ⇒ `TICKS_PER_MS = 1000` 在 006 上成立 ✓ |
| ① READV 间隔 | **41.6 ms**（长间隔 0 个）| = `get_pulse(35000)` 超时 ＋ `delay_ms(5)` ⇒ 主控一直走 **`quiet_short`** ⇒ **「有答」0 次** |
| ② 节点的转发（CH2）| **130 帧**：READV **0 / 2 / 4 / 6**（每轮 4 个）＋ ENUM（payload **`01`**）| ⇒ 节点**解出帧了、也在转发**；ENUM 的 payload 被 +1（`payload[0]=n+1`）⇒ `my_index` 认成 **0** ✓ |
| ② 转发时刻 | 主控帧起点 **+1.47 ms**（帧尾刚过）；相邻转发 **83.3 ms** = 每两帧只抓一帧 | 忙时 = `cm_read()` 7.5 ＋ 反向窗 60 ＋ 灯 1 ≈ 70 ms ⇒ `frame_recv(30 ms)` 每轮兜到下一帧 ✓ |
| ② 轮结构 | 8×READV（333 ms）→ 空 150 ms → 8×READV → 空 150 ms → ENUM → 空 600 ms | 2 轮一次 ENUM（`EMPTY_ENUM_AFTER` 起效，因为一个都没答）|
| ③ 反向应答（CH0/CH2）| **0 次** —— 全片没有 ≥ 2.2 ms 的低脉冲 | 例：READV(00) 帧起点 4722.276 ms ⇒ 4725.5…4763.9 ms 全高；全片唯一的长低 = 开机 0…2623.7 ms（上电）|

**⚡ 这次抓包里最要紧的一条 = 一个矛盾**（别急着改硬件，先把它分开）：

- 节点把 ENUM 的 `00` 加成 `01` ⇒ `my_index = 0`；READV(00) 收到 ⇒ `mine = 1` ⇒
  `reverse_readv(1, v, rx_pin)` 该在 `dt = RV_DELAY_US (2 ms)` 就 `link_rx_low(1)` 拉低 **3 ms**（`node_boot.c:309`）。
- 反汇编 `build/chain-node-006.elf` 核过**这条路在**：`link_rx_low` 在 `0x530`（`GPIOC_BCR = rx_mask` → `GPIOC_CFGLR` nibble = 0x6 ✓）、
  `main` 里 `0x140c…0x1458` 就是那段排程（`named`（栈 +32）非 0 → `seg == 0` 时 `li a0,1; jal link_rx_low`），窗口 60000 ✓
- 那线上为什么没有？只剩两种：
  **(a)** `named = 0`（`my_index` 不是 0）；**(b)** PC1 在这块板上**能读不能驱**（配置/接线）。
  ⚠ **(a) 又和「灯会随场强变档」打架** —— `led_band_show(cm_last_v)` 只在 `mine != 0` 时调（`node_boot.c:838`），
  `cm_last_v` 也只在 `mine != 0` 时更新 ⇒ 灯能变档 ⇒ `mine = 1`。两边对着干 ⇒ **必须再抓一次 diag4 才能分开**。

**diag4（已编好）**：`build/chain-node-006-diag4.hex`（17351 B）＝ 现行源码 ＋ 两处诊断（源码已还原干净 ✓ 只有 hex 留着）：

| 诊断 | 做什么 | 怎么看 |
|---|---|---|
| ① RX 脚驱动自检 | 开机 `blink_alt()` 之后：`link_rx_low(1)` **200 ms × 3**（中间各 200 ms 高）| CH0 上出现 **3 个 200 ms 的低** ⇒ PC1 能驱动 ✓；没有 ⇒ 驱动/接线的问题 |
| ② 状态遥测 | 每收到一个 READV，在 **PD2** 发一帧 `cmd = 0x7E`，8 B 载荷：`mine, v, cm_last_v, base_hi, base_lo, peak_hi, peak_lo, cm_named` | CH2 上解 ⇒ **`mine` 到底是 0 还是 1**；顺手把 `base` / `peak` 抓下来 ⇒ 一并查「灯不回落」那笔账 |

抓法：CH0 照旧夹 `LA0`（DATA）、CH2 夹节点 `PD2`；2 MS/s、≥ 20 s；
**手机 NFC 靠近 5 s → 离开 10 s → 再靠近 5 s**（② 的 base/peak 要看出回落）。
解：

```
py -X utf8 bench_decode.py _work\la\iap-master1node006-10.sr --proto chain --channel 0 --audit
py -X utf8 bench_decode.py _work\la\iap-master1node006-10.sr --proto chain --channel 2
```

（`bench_decode.py` 的 `CH_CMD_NAME` 已补 `0x7E = DIAG4` ✓）

### 10.5 ★★ diag4 实测（`-10.sr`）：`mine = 1` 坐实｜「灯不回白」的账**找到了**（零点只会跌不会升）｜反向为啥不答 ⇒ 还差 diag5

`_work/la/iap-master1node006-10.sr`（25 s、2 MS/s；CH0 = DATA，CH2 = 节点 PD2；板子上是 `chain-node-006-diag4.hex`，烧写 42/42 ✓）

**时间线**：上电 **2785.7 ms**（之前两条通道全低）→ 主控第一帧 **2799.1 ms** → 节点第一帧转发 **5177.0 ms**
（节点开机：`pick_rx_pin()` 1 轮 300 ms ＋ **自检 1.2 s** ＋ `listen_for(2 s)`）。

**遥测（PD2，`cmd = 0x7E`，8 B：`mine v cm_last_v base_hi base_lo peak_hi peak_lo cm_named`）摘录**：

| 时刻 ms | mine | v | base | peak | 说明 |
|---|---|---|---|---|---|
| 5241 | 0 | 0 | 1301 | 1307 | 开机静置 |
| 6443 | **1** | 1 | 1297 | 1317 | **被点名 ✓**（`payload[0] == my_index == 0`）|
| 9651 | 0 | 0 | 1294 | 1335 | 手机还没来 |
| 9853 | **1** | **171** | **1097** | **3845** | 手机来了：peak ↑↑，**base 被拖下去 197 码** |
| 12380 | 1 | 14 | 1097 | 1326 | 手机刚走：peak 回落 ✓、**base 还是 1097** |
| 15348 | 1 | 16 | 1097 | 1360 | 静置：v 从 1 变成 **16**（再来几次 → 41 = 绿档 ✗）|

**结论 A ✓ `mine = 1`**（被点名的就是它，`cm_named = 1`）—— 跟「上电蓝闪 1 下（`blink_index(0)`）」对得上。
**结论 B ★ 「手机走了灯回不来」＝ 零点只能跌、不能升**：`cm_update()` 里那句「零点慢慢上跟」
写成 `if (s < cm_base) cm_base += (cm_base - s) >> 4;` —— **上面那个 if 已经把它兜掉了 ⇒ 死代码** ⇒
`cm_base` 一路从 1294 掉到 1097 再没回来 ⇒ `v = 峰值 − 零点` 永久带一个正偏置（这次是 16；多来几次就进绿档 41）。
**已修**（`node_boot.c cm_update`）：照单板模式 `sa_step()` 补上**没场（`peak − base < 328 码 = 400 mV`）时零点慢慢上跟**
（每 32 个采样挪 1/8 的差；有场时计数清零 ⇒ 零点冻结）⇒ `build/chain-node-006.hex` 重编（17163 B）。

**结论 C ★ 反向应答还是 0 次，而且「开机自检 3 个 200 ms 低」也没出现在 CH0 上**
（按时间算自检在 ~3087…4287 ms，而 3087…3399 那段 CH0 是**空的**、3399 之后主控帧**一个没坏**）
⇒ **`link_rx_low(1)` 拉不动 DATA 线**（固件里这条路在 —— diag4 反汇编 `0xd6e: li a0,1; jal link_rx_low; li a0,200; jal delay_ms` ✓）。

⚠ 新查到一条拓扑：图 118 里 **`R3.connector1` 落在 `pin25A`，而 `U1` pin15 = **PC5** 在 `pin25C`** ⇒
**PC5 直接挂在 `DATA_IN_C` 上，PC1 在 `R3`(93 Ω) 后面**（`DATA_IN` 网 = `pin21A`＋PC1）。
`pick_rx_pin()` 六只候选里 **PC1 和 PC5 都看得到帧** ⇒ 并列取前者 = PC1（但也可能取到 PC5）。
⇒ **diag5**（`build/chain-node-006-diag5.hex`，17674 B ＝ 带上面的修 ＋ 自检 ＋ 遥测扩到 11 B）：
`tt[8] = rx_pin`、`tt[9] = GPIOC_CFGLR 里 rx 脚那 4 位`、`tt[10] = 拉低 20 ms 后的 INDR 读回`（0 = 真被拉低了 ｜ 1 = 没拉动）
⇒ 一次就能分开「选错脚」/「CFGLR 没生效」/「脚驱不动（输出级坏或接触不良）」。

### 10.6 ★★ diag5 实测（`-11.sr`）：**`rx_pin` 选的是 PC5**｜「零点」再改一版（release 时一起归零）｜`link_rx_low` 没改到 CFGLR ⇒ diag6

万用表（用户量）：`pin25C`(PC5) ↔ `pin31J`(DATA) = **0 Ω**（PC5 直连 DATA ✓）；`pin21C`(PC1) ↔ `pin31J` = **116 Ω**（R3 ✓）。

`_work/la/iap-master1node006-11.sr`（diag5，遥测扩到 11 B：`mine v last base_hi base_lo peak_hi peak_lo named **rxp cfg lvl**`）：

| 字段 | 全片值 | 意思 |
|---|---|---|
| `rxp` | **5** | **`rx_pin = PC5`**（不是 PC1）—— `pick_rx_pin()` 六只里 PC5 直连 DATA（边沿最干净）、PC1 在 R3 后面 ⇒ PC5 胜出 ✓ |
| `cfg` | **0x4**（不变）| 拉低 20 ms 后 `GPIOC_CFGLR` 第 5 格还是 **0x4 = 浮空输入** ⇒ **`link_rx_low(1)` 根本没改到那格** |
| `lvl` | 1 | 读回一直是高 ✓（跟 cfg=4 一致）|
| `base` | 1306 → 1062 → 717 → 588 → 543 → 480 → **303 → 240** | 场里那些**低采样**（静止 1300、场里低到 240）一路把零点拖走 |
| 静止 `peak` | 1331…1340 | ⇒ 手机走后 **v = (1331−240)>>4 = 68 = 绿档** ✓✓ 与用户看到的一模一样 |

**修（`cm_update`）**：release（2 s 没再见新峰值）时**零点跟峰值一起归到现在这一档**：`cm_base = cm_peak = s;`
⇒ v 立刻回 0 ⇒ 灯回暖白（`-11` 的数推：静止 s≈1330 ⇒ v=0 ✓）；下一场来了照常量得到（4092 ⇒ v≈172）✓。
上一版「没场(<400 mV)才慢慢上跟」那条**没用**（`exc = 1331−303 = 1028` 早就 > 328 ⇒ 门永远不开）⇒ 已删。
`build/chain-node-006.hex` 重编（16962 B）。

**还差：`link_rx_low(1)` 为啥没写到 CFGLR 第 5 格**（反汇编核过：`0x566` 那段取 `rx_pin_sel` @0x20000008 → `slli 2` → 写 `0x40011000` 第 N 格，`rx_pin_sel=5` 就该写第 5 格）。
⇒ **diag6**（`build/chain-node-006-diag6.hex`，17817 B）把两路并排试 ＋ 把静态量原值带出来（遥测 15 B）：
`tt[11]=直接写 CFGLR 第 5 格后的读数`、`tt[12]=那之后 INDR`、`tt[13]=*(uint32_t*)0x20000008 (= rx_pin_sel)`、`tt[14]=*(uint32_t*)0x20000000 (= rx_mask)`。
- 若 `tt[11]=6`（直接写管用）而 `tt[9]=4` ⇒ **`rx_pin_sel` 不是 5**（看 `tt[13]` 就知道是多少）⇒ 改 `link_rx_low` 走参数
- 若 `tt[11]=4` 也是 4 ⇒ **这芯片 / 这个口第 5 格写不进** ⇒ 换脚（PC1 就在 R3 后面，或者把 RX 钉死到 PC1）

### 10.7 ★ 灯回白 ✓｜diag6（`-12.sr`）：`rx_pin` 这次是 **PC1**｜⚠ 开机自检那套**作废**（主控空闲是推挽高）⇒ diag7 改到窗口里测

- **用户确认**：烧 `chain-node-006.hex`（16962 B）后，「手机 NFC 离开 ⇒ 灯变回**暖白**」✓ ⇒ §10.6 那条
  `cm_base = cm_peak = s`（release 归零）**到位** ✓。
- `_work/la/iap-master1node006-12.sr`（diag6，遥测 15 B）：**全片唯一样本 (rxp, cfg, lvl, cfg2, lvl2, sel, msk) = (1, 4, 1, 4, 1, 1, 2)**
  | 字段 | 值 | 说明 |
  |---|---|---|
  | `rxp` | **1** | 这次 `pick_rx_pin()` 挑到 **PC1**（`-11` 是 5 = PC5）⇒ 挑脚在两颗之间**浮动** |
  | `sel` / `msk` | 1 / 2 | `rx_pin_sel` = 1、`rx_mask` = 1<<1 ✓ 和 `rx_pin` 一致（**静态量没问题**）|
  | `cfg` | 4 | `link_rx_low(1)` 之后第 1 格还是 4 |
  | `cfg2` | **4** | **直接写** `GPIOC_CFGLR` 第 5 格 = 0x6 之后读回**还是 4** |
  | `lvl` / `lvl2` | 1 / 1 | 拉低时 `INDR` 读到高 |
  ⇒ 两条路都「写不进／读回 4」；而 LED 那格（第 6 格 = 0x3）是**真管用**的（ws_init 写的）⇒ 下次要连 **nib6 一起读**才能判「读回是不是假的」。

- ⚠⚠ **重要更正**：**开机自检（3 个 200 ms 低）那套作废** —— 主控空闲时 `link_tx_init()` 是**推挽高**，
  节点开漏**拉不动**（一个 PP 对拉一个 OD）⇒ 自检那 200 ms 低**永远看不到**，
  `-10` / `-11` / `-12` 抓包里「没出现」**不能**当作「节点驱不动」的证据 ✗。
  只有**主控 `link_tx_release()`（IN_PU）那段 35 ms 窗口**里才测得出 ⇒ 改成在窗口里试。

- **diag7**（`build/chain-node-006-diag7.hex`，17547 B）：被点名时**整个 60 ms 窗口都拉低**（不走排程），
  进窗口 5 ms 时记 `nib rx` / `INDR rx` / `nib6(LED)`；遥测 14 B：`mine v last base peak named rx_pin **nib_rx in_rx nib6 sel msk**`。
  看两件：(a) CH0 上有没有 ~60 ms 的低（窗口里拉得动？）；(b) `nib6` 是不是 3（读回可不可信）。
  （若拉低成功，主控会以为读到 0xFF、READV 间隔变 ~100 ms —— 也是活着的佐证 ✓）

### 10.8 ★★ 根因（反向 0 次）找到：**CH32V006 的输出 nibble 编码跟 003 不一样**

- `-13.sr`（diag7，被点名时**整段 60 ms 拉低**）：CH0 上**还是没有低**；遥测 `rx_pin=1、nib_rx=4、in_rx=1、nib6=1、sel=1、msk=2`
  ⇒ 静态量/protocol 全对，就是「写进去不生效」。而 **`nib6=1`**（`ws_init` 明明写的是 **0x3**）= 线索。
- 查 WCH 官方 EVT（`CH32V006F8P.zip` → `Peripheral/inc/ch32v00X_gpio.h`）：
  **`GPIO_Speed_30MHz = 1` 是唯一的一档** ⇒ 输出 nibble = `CNF<<2 | MODE(01)`：
  推挽 **0x1**、开漏 **0x5**、AF_PP 0x9、AF_OD 0xD（输入 0x0 / 0x4 / 0x8 与 003 相同）。
- 我们照 CH32V003 抄的是 `0x6`（开漏 MODE=10）/ `0x3`（推挽 MODE=11）⇒ 在 006 上：
  · `0x3` 被收成 **0x1**（还是推挽）⇒ **LED 一直亮**（所以从没露馅）
  · `0x6` → 读回 **0x4（浮空输入）** ⇒ **`link_rx_low(1)` 拉不动 DATA 线** ⇒ 反向 0 次 ✓✓ 全对上了

| 用在哪 | 旧 | 新（006）| 实际后果 |
|---|---|---|---|
| `link_rx_low()`（RX 脚反向拉低）| 0x6 | **0x5** | 之前**拉不动** ⇒ 反向永远 0 次 ✗ |
| `link_tx_init()`（PD2 转发）| 0x3 | 0x1 | 之前被收成 0x1，能用 ✓ |
| `ws_init()`（PC6 LED）| 0x3 | 0x1 | 同上 ✓ |
| **`rc_low()`（PD5 放电）** | 0x6 | **0x5** | **006 上之前根本没放电**（读数全看 D4 漏电的直流电平）⇒ base/peak 乱跑也解释得通 |

已改 `src006/regs_v006.h` 四个常量（名字沿用、调用处不动）⇒ `chain-node-006.hex` 重编（16983 B）。
另编 **diag8**（17568 B）＝ 修复版 ＋ 窗口里整段拉低 ＋ 14 B 遥测（`nib_rx / in_rx / nib6 / sel / msk`）⇒ 抓一次确认「拉得动了」。
⚠ 注意：PD5 现在**真放电**了 ⇒ RC 读数的数值口径会变（原来像「包络直流电平」，现在才是 3τ 采样的真包络）⇒ 档位门限可能要重标。

### 10.9 ★★ `-14.sr`（diag8）＝ **反向通了** ✓✓ —— 编码那一修是对的

- `_work/la/iap-master1node006-14.sr`：CH0 上 **39 段 59.8 ms 的低**（每 ~500 ms 一段）⇒ 节点**拉得动了** ✓
- 遥测（14 B，全片两态）：
  · 还没被点名：`(rxp,nib,in,nib6,sel,msk) = (1, 0, 0, 0, 1, 2)`
  · 被点名后：**`nib_rx = 5`（= 006 的开漏编码 ✓）、`in_rx = 0`（脚真被拉低了 ✓）、`nib6 = 1`（LED 那一格写 0x1 读回 1 ✓ 证实读回可信）**
- 主控侧：本次有答 **38 次**，READV 间隔 `101.3 ms`（= 主控等到标记、走完整静音窗 ✓）；
  因为 diag8 是「整段拉低」⇒ 8 位全判 1 ⇒ 读数 **0xFF** ⇒ 屏上 **4960 mV / 红色块** ✓（不是真值，是 diag8 的假数据）
- 顺带看读数口径（PD5 现在真放电了）：静置 `base ≈ 40~43、peak ≈ 76 ⇒ v = 2`（很小）—— 手机那档要重标，下一抓再看

⇒ 下一步：烧 **`chain-node-006.hex`（16983 B，带修复的正常版）**，照旧抓一次带手机的（-15），看**真读数**能不能跑起来。

### 10.10 ★★★ **全线通了**（`-15.sr`，`chain-node-006.hex` 16983 B，烧写 48/48）

| 判据 | 结果 |
|---|---|
| ④ 四判 | **✓ 四判全过**（节点 raw == 主控解出，**38/38 次**）|
| 反向应答 | 38 次；READV 间隔 **101.3 ms**（= 主控等到标记、走完静音窗）|
| 静置读数 | v = **0…2** ⇒ 暖白（无场）✓（`base≈40、peak≈76`）|
| 手机靠近 | v = **244…247** ⇒ **红**（peak≈3900，接近饱和）｜中段 23434 ms 那次 **99 ⇒ 黄** |
| 手机离开 | 下一个窗口立刻回 **v=0…1 ⇒ 暖白** ✓（`cm_base = cm_peak = s` 那个 release 归零起作用）|

⇒ **「复位 / 反向不答 / 灯不回白」三笔账都清了** ✓
（根因链：① `PD7/RST` 与 `DATA_IN_C` 同列 ⇒ 每帧复位 → 图 118 改线；
  ② `cm_update` 零点只跌不升 → release 时 `cm_base = cm_peak = s`；
  ③ CH32V006 输出 nibble 编码 = `MODE(01)` ⇒ `0x5/0x1`，不是 003 的 `0x6/0x3`）

⚠ 口径提醒：PD5 现在**真放电**了 ⇒ 静置 reading 从旧版的 ~1300 掉到 ~40–76；
手机贴上去仍然打满（244–247）。门限（`v<26/41/77/128/179`）**这次不用改** —— 静置 0–2、远/中场 99、贴上去 244，档位是分得开的 ✓。

### 10.11 ★ 补闸门：`audit_layout` **⑦ 未接脚压别网** ＋ `--nets=`（§10.1 欠的那条）

§10.1 的坑（`PD7/RST` 落在 `DATA_IN_C` 那列）为什么没被查出来 —— 因为 `audit_layout` 只查
①孔/端点 ②遮挡 ③重叠 ④本体框 ⑤bus 两网 ⑥连通，**没有一条管「没接的脚」**。

**新规则 ⑦**（`audit_layout.py`）：`EXPECT` 里没接的脚，**不许和「别的网」的脚落在同一条 bus（铜片）上**。

- 判据用 **`EXPECT`**（按 `REF.connectorN`）而不是 `NETS` 的脚名 —— CH32V006 的 `.fzp` 里脚名是空的，
  `net_terminals()` 的 `name2cid` 对不上（⑥ 里那些 `pin@U1.None` 就是这个原因）。
- **同一颗件的别的脚不算**（`C4` = SOT23-10 电容转接板，一排脚天然在一条铜片上 ⇒ 不算短接 ✓）——
  要抓的是「**别的网把一颗无关件的脚压住了**」。
- 顺带把 `--nets=<项目数据.py>` 接上（`projdata.strip_argv` ✓）。台架图要配 `pixel_bench_nets006.py`：
  ```
  py -X utf8 audit_layout.py pixel-breadboard118.fzz --nets=pixel_bench_nets006.py
  ```

**验收（复现已知答案 ✓）**：

| 图 | 合计 | ⑦ | ⑦ 抓到什么 |
|---|---|---|---|
| 118（现状）| **15** = ②3 ④3 ⑥6 ⑦3 | 3 | 已知那三处「停放」：`U1.connector14`(PC5) 在 `DATA_IN_C` 列、`U1.connector16`(PC7) 在 GND 列、`LINK1.connector7` 在 GND 列 —— 全是输入、无害（§10.1/§10.2 早就记过 ⚠）|
| 117 ＋「没把 RST 接 5V」的网表 | **16** | **4** | **`pin27G（U1.connector3 = PD7/RST）和 DATA_IN_C 落在同一条铜片上（pin27J）⇒ 实物短接`** ✓✓ 就是那个坑 |

⚠ `--nets=` 缺省还是 `pixel_nets.py`（老主板那份）；拿缺省跑台架图 ⇒ ⑦ 会多报（118 上 9 处，都是 `C4` 的脚）。
⚠ `tests\run_all.py` 有 5 个自检不过 —— **是环境问题**（`breadboard2.fzp` 的路径写死在别的机器上
  `C:\Users\shi.jinghai-honor\...`），跟这次改动无关（`audit_layout` 不在那些自检里）。
