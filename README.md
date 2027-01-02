# AuroraTessellation-NFC
Aurora Tessellation NFC（NFC极光镶嵌）：一款桌面级NFC磁场可视化工具。灵感来自极光——太阳风在地球磁场中留下的光痕；用64个线圈组成的“磁像素”阵列，将13.56 MHz的近场磁场分布实时呈现为极光热力图。

## 项目状态

**当前方向 = P1「智能像素」拼接**（2026-09-23 定，规格见 [hardware/pixel/README.md](hardware/pixel/README.md)）：
每块**磁像素小板**（25 × 25 mm 第一版）自带 MCU —— **1 个线圈 ＋ 1 路整流 ＋ 1 颗 `CH32V003F4U6` ＋ 1 颗 `WS2812B-1010`**，
各自量自己那一格的场强，用 **3 芯链**（`1=5V 2=GND 3=DATA`）串起来；主板把读数汇成 8×8 热力图。

> ✗ **不做「集中式」**（2026-12-21 用户定）：第一阶段那套 **4×4 / 16 通道子板 ＋ ESP32-S3 ＋ TS3A44159 差分开关 ＋ CD74HC4067 MUX**
> 不再实施。相关文档保留作历史与模拟前端量级验证的依据（[4×4 子板验证文档](docs/phase-1-4x4-validation.md)、`hardware/subboard_4x4/*`）；
> `single-channel` 小批板已送厂，回来只用来量「线圈 → 全波整流 → RC」的**绝对量级**（决定要不要加放大、几位 ADC）。

**台架进度（2026-12-21）**：主板（`U2` ＋ `U1` ＋ 1.9″ 屏）＋ 1 个节点的面包板台架已跑通
**链帧 → 位置枚举 → `READV` 读数回传 → 屏第 0 格 / `cdc_read.py`**；下一步 = 手机 NFC 贴上去复测「灯 / 屏 / CDC 同值」
（反向应答位对齐 bug 已修，还差一次「有场」的抓包）。台架记录见 [hardware/pixel/bench-instruments.md](hardware/pixel/bench-instruments.md)。

## 产品形态（最终目标）

- **阵列**：8×8 = **64 块磁像素板**；1 块 ↔ 1 个 PCB 铜箔线圈 ↔ 1 颗 `WS2812B-1010`（1:1，就地在板上显示）
- **线圈**：φ19 mm、6 匝、0.2 mm 线宽；中心间距 **20 / 22 mm 待定**（由 coupon 实测定，不猜）
- **每块像素板**：线圈 `L1` → 1 颗 `BAS70BRW`（四管全波桥）→ `10 kΩ / 100 nF` RC → **自己的 `CH32V003F4U6`**
  （ADC `PD6`；`PD5` 开漏放电采零基线）
- **链**：`SH-1.0-3P` 3 芯（1=5V、2=GND、3=DATA）；`R2` 4.7 kΩ 上拉、`R3`/`R4` 100 Ω 串阻；节点转发 ＋ 位置枚举 ＋ 读回
- **主控板**：`U2` nanoCH32V203（1.9″ ST7789 屏 ＋ USB-CDC 上报 64 字节 ＋ 用 `USART1` 问读数）
  ＋ `U1` CH32V003（5 V 链主控，`PD2` 出链帧）—— 面包板图 `pixel-main-breadboard-v2.fzz` / `pixel-main1node-breadboard.fzz`
- **配电**（提案）：5 V 单轨、**每 4 块一个注入点**（16 路 × 0.25 A ＋ 每路 0.5 A PPTC，见 [hardware/pixel/power-board.md](hardware/pixel/power-board.md)）
- **尺寸**：8 × 20 mm 间距 ⇒ 阵列约 160 × 160 mm（22 mm ⇒ ≈176 mm）；整机约 170 × 170 × 30 mm 桌面盒

## 开发路线（P1 拼接）

```mermaid
flowchart TD
    S0["S0 单板台架（面包板）<br/>主板 U2+U1+屏 ＋ 1 个节点：检测 / 显示 13.56 MHz 场强（进行中）"]
    S1["S1 多节点链<br/>接力转发（4 块已验）＋ 位置枚举 ＋ READV 读回"]
    S2["S2 像素板打样（25×25 mm）<br/>实测灵敏度 / 分布 → 定阵列间距 20 / 22 mm"]
    S3["S3 配电板<br/>5 V 单轨、16 路、每 4 块一注入"]
    S4["S4 阵列拼接 4×4 → 8×8（64 块）<br/>每块基线标定 ＋ 链上 IAP 刷机"]
    S0 --> S1 --> S2 --> S3 --> S4
```

## 文档

| 文档 | 内容 |
|---|---|
| [hardware/pixel/README.md](hardware/pixel/README.md) | **像素板（P1）设计规格**（唯一权威） |
| [hardware/pixel/bench-instruments.md](hardware/pixel/bench-instruments.md) | 台架实测记录（示波器 / 万用表 / tinySA / nanoVNA / 逻辑分析仪） |
| [hardware/pixel/bus-protocol.md](hardware/pixel/bus-protocol.md) | 3 芯链协议（帧格式 / 位置枚举 / 读回 / 链上 IAP） |
| [hardware/pixel/data-acquisition.md](hardware/pixel/data-acquisition.md) | 采集链：模拟前端 → ADC → 沿链回传 |
| [hardware/pixel/firmware/](hardware/pixel/firmware) | 固件：`chain-iap`（节点 bootloader ＋ 链上 IAP）、`main-mcu`（`U2`）、`min-bringup` |
| [hardware/pixel/power-board.md](hardware/pixel/power-board.md) | 像素链配电板（提案） |
| ~~[docs/phase-1-4x4-validation.md](docs/phase-1-4x4-validation.md)~~ | **历史**：第一阶段的集中式 4×4 方案（不做，留作模拟前端依据） |
| [Fritzing 自定义部件开发指南](../fritzing-parts-langhua/docs/part-dev-guide.md) | 元件库（`fritzing-parts-langhua`）开发规则 |
| [元件库开发规则（AGENTS.md）](../fritzing-parts-langhua/AGENTS.md) | 元件库硬性规则全集 —— ★ **§5c**：插孔类零件的连接点必须「同相位 ＋ 互相同格」（多头件两头间距也整格，见 `SH1.0-3P-cable`）|

### 元件库（fritzing-parts-langhua）里与 P1 相关的部件

| 部件 | 用途 |
|---|---|
| `CH32V003F4U6`、`CH32V203C8T6` | 像素板 MCU / 主板 `U2` |
| `NFC-Coil`、`BAS70BRW` | 线圈 / 四管全波桥 |
| `WS2812B`（1010） | 像素板上的 1:1 LED |
| `TFTSPI1.9in` | 主板 1.9″ 屏（ST7789，SPI） |
| `SH-1.0-3P-V`、`SH1.0-3P-cable`、`PPTC-0.5A-0603` | 3 芯链座 / 双头线缆 / 每路保护 |

> 做/改这些**插面包板的零件**（插头、插座、转接板、线缆）时，先看库仓 [AGENTS.md §5c](../fritzing-parts-langhua/AGENTS.md)：
> Fritzing 的「吸附」= 把**某一个 connector** 吸到 2.54 mm（9 单位）格点（不是吸原点）⇒ 锚点必须**全部同相位 ＋ 互相同格**，
> **多头件的两头间距 Δ 也必须是整格**（否则新拖一个出来只能一头对孔，另一头差 Δ mod 9）。

## 重要设计说明

本项目输出的是 13.56 MHz NFC 近场磁场的相对分布，不等同于经过校准的 A/m 绝对场强测量仪。
整流拓扑注意点：BAT54S 是双二极管器件，不能直接视为完整四二极管全波整流桥 —— 像素板用 **1 颗 `BAS70BRW`** 把 4 管全波桥做全。
