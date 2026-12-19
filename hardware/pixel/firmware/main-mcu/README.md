# main-mcu —— 主板主控 U2（nanoCH32V203 = CH32V203C8T6）固件

> 台架目标（不变）：**让面包板稳定实现「检测 + 显示 13.56 MHz 信号强度」**。
> 主板 `pixel-main-breadboard.fzz` 的 U2 就是这颗 CH32V203：**USB-C 上报** ＋ **喂 64 字节热力图给 U1**（链首）
> ＋ **驱动 1.9″ 屏**。本目录是它的固件，**第一版只做「点亮屏」**（验接线），后面三步见 §6。

## 1. 这一版做什么 / 不做什么

| | |
|---|---|
| ✅ 做 | **SPI1 + ST7789 初始化，屏上画一张假数据 8×8 热力图**（中心强、边缘弱）＋ 左上角一颗 1 Hz 心跳点 |
| ✗ 不做（下一步）| `USART1 ↔ U1`（收回读 / 发颜色帧）、**USB-CDC** 上报、PLL 提速、DMA、中文字库 |

★ 为什么先点屏：屏那 6 根信号是 2026-12-20 刚按 A15（线距 2.54 mm）重排走线的
（见 [`../chain-iap/README.md`](../chain-iap/README.md) §11.1），**点得亮 = 那 6 根接对了** ✓。

## 2. 接线（和主板图逐脚一致）

| 屏 `LCD1` 脚（`connectorN`）| nano 脚 | 用来干什么 |
|---|---|---|
| `connector0` `GND` | —— | `24J → 24Z` 进 Z 轨 |
| `connector1` `VCC` | `VDD_VIO_1`（col 19）| **3.3 V（黄线）** —— 别接 5 V 的红线 ⚠ |
| `connector2` `SCL` | **PA5**（col 10）| `SPI1_SCK` |
| `connector3` `SDA` | **PA7**（col 8）| `SPI1_MOSI` |
| `connector4` `RES` | **PA4**（col 11）| 复位（低有效）|
| `connector5` `DC` | **PA3**（col 12）| 命令/数据 |
| `connector6` `CS` | **PA2**（col 13）| 片选（低有效）|
| `connector7` `BLK` | **PA1**（col 14）| 背光（高 = 亮）|

★ 屏 6 根信号**必须**是 **SPI1**（PA5/PA7 是 SPI1 的默认脚，不用重映射）；U2 上排插在 row C ⇒ 引线从同列 row E 的孔走。

## 3. 编译

```bat
cd hardware\pixel\firmware\main-mcu
build.bat                     :: 自动找 MounRiver 自带 gcc + make
```
产物：`build/main-mcu.hex`（烧录用）、`build/main-mcu.bin`、`build/main-mcu.map`
（现在 **1700 B** text，64 KB Flash 用掉 3%）。

★ 与 `../chain-iap` 不是同一套编译参数：这颗是 **`-march=rv32imac -mabi=ilp32`**
（CH32V003 是 rv32ec / ilp32e）⇒ 两个 Makefile 别混用。
★ 仍是**不用 WCH SDK** 的手写寄存器口径（`src/regs.h`，地址取自 EVT 的 `ch32v20x.h`）。

## 4. 烧录

**不用下载器**：nanoCH32V203 自带 USB ISP（官方 `WCHISPTool`，本机在 `F:\WCH.CN\App\WCHISPTool`）：

1. 芯片系列 **CH32Vx**，型号 **CH32V203**，下载方式 **USB**；
2. **按住板上的 `BOOT` → 短按 `RST` 松开 → 再松开 `BOOT`**（进 bootloader）；
3. 设备列表里出现目标芯片 ⇒ 选 `build\main-mcu.hex` ⇒ 下载；
4. 烧完按一下 `RST` 跑新固件。

（另一条路：`WCH-LinkE` 接 U1 的那个 `SWIO` 不行 —— 那是 CH32V003 的脚；U2 的 SWIO 在 nano 下排悬空，没引出来。）

## 5. 判据（上电该看到什么）

1. 上电 **~0.5 s** 后背光亮；
2. **黑底**，最上面一条深灰标题带（**还没写字**）；
3. 中间 **8×8 彩块**：中央 **4×4 红** → 橙 → 绿 → 青 → **四角蓝**（就是假的热力图；
   ★ 6 档里的**黑**这一版画不出来：`band = 5 − d2/20`、d2 最大 98 ⇒ 最小只到 1=蓝 ✓）；
4. 标题带上一颗**小白点 1 Hz 闪** ⇒ 说明主循环还在跑（不是卡在初始化）。
   ★ 它是**竖屏坐标**的左上 ⇒ **屏横着放**（现在的摆法）时看到的是**右上角**那颗白点 ✓
   （2026-12-20 用户实拍：8×8 彩块 ＋ 右上白点，一次点亮 ✓）

排错（按症状）：

| 症状 | 先查 |
|---|---|
| 全黑、背光也不亮 | `BLK`(PA1)→屏第 8 脚？屏 `VCC` 是不是接到 **5 V** 了？`GND` 通不通？ |
| 背光亮、全黑 | `CS`/`DC`/`RES` 三根；`SCK`/`MOSI` 有没有插错列（用逻辑分析仪抓 PA5：应当有一串一串的突发）|
| 全白 / 全花 | 面板没初始化成功：查 `RES`(PA4) 那根；再把 `delay_ms` 调大试试（见 §6 注）|
| 颜色反了（黑底变白底）| 把 `st7789.c` 的 `0x21 INVON` 改成 `0x20 INVOFF` |
| 画面方向 / 镜像不对 | 改 `st7789.c` 的 `MADCTL[]`（0x00 → 0x60 / 0xC0 / 0xA0）|

## 6. 已知限制 / 下一步

1. **`USART1 ↔ U1`**（`PA9`=TX → `U1.PD6`、`PA10`=RX ← `U1.PD5`）：收 64 个节点的读数、
   发颜色帧 —— 之后屏上的 8×8 就是**真数据**。
2. **USB-CDC**：把 64 个数上报给电脑（现在 USB 只当供电用）。
3. **提速**：现在不配 PLL，SYSCLK = HSI **8 MHz** ⇒ SPI1 = 4 MHz（整屏刷新 ≈ 220 ms，够用但慢）。
   要快就配 PLL（HSE 8 MHz → 144 MHz），再把像素流交给 **DMA**（SPI1_TX = DMA1 通道 3）。
4. **字**：标题带还没写字（要一张 5×7 或 8×16 的点阵字库）。
5. ⚠ **`delay_ms` 的口径**：照 WCH 自己 `Debug/debug.c` 的写法（SysTick 比较模式，
   `p_ms = SystemCoreClock / 8000`，8 MHz ⇒ 1 ms = 1000 tick）。真机上如果发现所有延时**整体偏快/偏慢**，
   只改 `src/regs.h` 里的 `SYSCLK_HZ` 一个数即可（量法：让心跳点 1 Hz 闪，秒表掐 10 下）。

## 7. 文件

```
main-mcu/
  Makefile / build.bat      编译
  ld/ch32v203c8t6.ld        64 KB Flash @0x0000_0000 ＋ 20 KB RAM @0x2000_0000
  src/startup.S             最小启动（向量表 + .data/.bss + 跳 main）
  src/regs.h                RCC / GPIOA / SPI1 / SysTick 寄存器 + delay_ms
  src/st7789.h/.c           ST7789 驱动（初始化、set_window、fill_rect）
  src/main.c                画那张假 8×8 热力图 + 心跳
```
