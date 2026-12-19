# main-mcu —— 主板主控 U2（nanoCH32V203 = CH32V203C8T6）固件

> 台架目标（不变）：**让面包板稳定实现「检测 + 显示 13.56 MHz 信号强度」**。
> 主板 `pixel-main-breadboard.fzz` 的 U2 就是这颗 CH32V203：**USB-C 上报** ＋ **喂 64 字节热力图给 U1**（链首）
> ＋ **驱动 1.9″ 屏**。本目录是它的固件：**① 点亮屏**（2026-12-20 实拍确认 ✓）＋ **② USB-CDC 上报 64 字节**
> （同日加 ✓）；剩下的见 §7。

## 1. 这一版做什么 / 不做什么

| | |
|---|---|
| ✅ 做 | **SPI1 + ST7789 初始化，屏上画一张假数据 8×8 热力图**（中心强、边缘弱）＋ 左上角一颗 1 Hz 心跳点 |
| ✅ 做（2026-12-20 加）| **USB-CDC**：电脑上多一个 COM 口，每 0.5 s 上报 **64 字节**（8×8，行优先）—— 数据这一版还是假的 |
| ✅ 顺带 | **PLL 144 MHz**（HSE 8 MHz × 18）＋ USBCLK = PLL/3 = **48 MHz**（USBFS 必须，不做它 USB 根本不工作）；SPI1 改 /8 = 18 MHz |
| ✗ 不做（下一步）| `USART1 ↔ U1`（收回读 / 发颜色帧）、SPI1 用 DMA、中文字库、真读数 |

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

★★ **USB 线插哪个口（2026-12-20 实测定稿）**：nano 板上有**两个** USB-C，接的是**两个不同的 USB 外设**：

| 口（丝印）| 芯片引脚 | 外设 | 谁在用 |
|---|---|---|---|
| `USB1D` | **PA11/PA12** | **USBD**（老式，0x4000_5C00，IRQn 35/36）| **WCH 的 ISP bootloader**（所以 `BOOT`+`RST` 烧录用它）|
| `USB2HD` | **PB6/PB7** | **USBFS**（0x5000_0000，IRQn 59，`UEPn_DMA`）| ★ **本固件**（`usb_cdc.c` 写的就是 USBFS）|

手册依据：RM 第 22 章（USBHD/USBFS）`R8_USB_CTRL` 那条写着「After this bit is cleared,
**PB6/PB7** automatically switches to USBIO mode」；第 21 章才是 USBD（`BTABLE`、`ADDRx_RX`，PA11/PA12）。
⇒ **烧录用 `USB1D`，烧完把线换到 `USB2HD`** 才是我们固件的 USB（2026-12-20 之前一直插 USB1D，
所以状态方块恒黄、`cdc_read.py --ports` 什么都没有 ✓）。

## 3. 编译

```bat
cd hardware\pixel\firmware\main-mcu
build.bat                     :: 自动找 MounRiver 自带 gcc + make
```
产物：`build/main-mcu.hex`（烧录用）、`build/main-mcu.bin`、`build/main-mcu.map`
（现在 **3552 B** text ＋ 4 B data ＋ 288 B bss，64 KB Flash 用掉 5%）。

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
5. 标题带**右边**那颗 16×16 方块 = **USB 状态**（绿 = 枚举成功，红/黄/青 = 卡在哪，见 **§6.1**）

排错（按症状）：

| 症状 | 先查 |
|---|---|
| 全黑、背光也不亮 | `BLK`(PA1)→屏第 8 脚？屏 `VCC` 是不是接到 **5 V** 了？`GND` 通不通？ |
| 背光亮、全黑 | `CS`/`DC`/`RES` 三根；`SCK`/`MOSI` 有没有插错列（用逻辑分析仪抓 PA5：应当有一串一串的突发）|
| 全白 / 全花 | 面板没初始化成功：查 `RES`(PA4) 那根；再把 `delay_ms` 调大试试（见 §7 第 5 条）|
| 颜色反了（黑底变白底）| 把 `st7789.c` 的 `0x21 INVON` 改成 `0x20 INVOFF` |
| 画面方向 / 镜像不对 | 改 `st7789.c` 的 `MADCTL[]`（0x00 → 0x60 / 0xC0 / 0xA0）|
| 电脑认不出 COM 口 | 设备管理器里有没有「无法识别的 USB 设备」？① `clk_init_144()` 成不成（HSE 没起振就没有 48 MHz USB 时钟 ✗）；② 供电是不是插在 **USB1**（USB-C）上 |

## 6. USB-CDC（2026-12-20 加 ✓，用户选「下一步做 CDC」）

**不用接线、不用装驱动**：nano 板上的 USB-C 本来就是 USBFS（芯片的 `PA11/PA12`，板内已连好），
Windows 10+ 认出 CDC-ACM 就自动挂 `usbser.sys` ⇒ 直接用串口助手/脚本读。

| 项 | 值 |
|---|---|
| VID/PID | `0x1a86` / `0x8021`（自己定的 PID；**故意避开 CH340 的 0x7523** —— 那会被 CH341SER 驱动抢走 ✗）|
| 字符串 | **不给**（`iManufacturer/iProduct/iSerialNumber = 0`）—— 给了的话 Windows 读到索引 2 就不往下走了（见 §6.1）；设备在 Windows 里叫「USB 串行设备 (COMx)」|
| 描述符 | 设备 18 B（class/subclass/proto = **02/02/01**）＋ 配置 **67 B**（**没有 IAD**：通信接口 ＋ 数据接口；枚举时拆成 64＋3 两包）|
| 端点 | EP1 IN 中断（通知，没用）、EP2 OUT 批量（**只收不解析**）、EP3 IN 批量（**数据从这里出**，64 B/包）|
| 帧 | **64 字节**，行优先 8×8，一字节一格；这一版 = `档位 × 51`（0/51/102/153/204/255）|
| 节奏 | 主循环每 0.5 s 挂一包；上一包还没被主机读走 ⇒ 这轮跳过（背压，不阻塞屏刷新）|
| 中断 | `USBHD_IRQn = 59` ⇒ 向量表脚标 **就是 59**（★ CH32V20x 的脚标 == IRQn；`16 + IRQn` 是 CH32V003 的算法 ✗，踩过 —— 见下面「状态方块」），PFIC 使能 IENR[1] bit 27 |

### 6.1 ★ 屏上的 USB 状态方块（2026-12-20 加，用户第一次烧没认出来之后）

**屏是唯一「不用电脑也能看」的诊断口**：标题带右边那颗 16×16 方块，颜色一句话就能说清卡在哪：

| 颜色 | 含义 | 下一步 |
|---|---|---|
| **红** | `clk_init_144()` 失败（HSE 没起振、没 144 MHz ⇒ 没有 48 MHz USB 时钟）| 查晶振 / 是不是被 WCHISPTool 的选项字改过 |
| **黄** | PLL 好了，但 `usb_reset_cnt == 0` —— **主机一次总线复位都没发** | 主机没看见设备：USB 线 / 供电是不是插在 USB1 / D+ 上拉（`UC_DEV_PU_EN`）|
| **青** | 收到总线复位了，但一直没 `SET_CONFIGURATION` | 枚举卡在 EP0（描述符 / 分包 / **向量表脚标**）|
| **绿** | 枚举成功 | 电脑上应当有 COM 口 ⇒ `cdc_read.py` |

★★ **底部 4 颗诊断灯**（亮 = 1，暗 = 0；从左到右）—— 把 USBFS 自己看到的电平显示出来：

| 灯 | 寄存器位 / 变量 | 含义 |
|---|---|---|
| ① | `UDEV_CTRL.DP_PIN(0x20)` | **D+ 电平** |
| ② | `UDEV_CTRL.DM_PIN(0x10)` | **D- 电平** |
| ③ | `MIS_ST.UMS_DEV_ATTACH(0x01)` | 主机看见设备了 |
| ④ | `MIS_ST.UMS_BUS_RESET(0x08)` | 正在总线复位 |
| ⑤ | `EXTEN_CTR.EXTEN_USBD_PU_EN(0x02)` | 上拉那一位真的写进去了（**⑤亮 = 这版带 EXTEN 修复**）|
| ⑥⑦⑧ | `usb_setup_cnt` 的 bit0/1/2 | **收到并处理过的 SETUP 包个数**（3 位，>7 记满 7）。枚举一轮 Windows 要发十几个 ⇒ 停在 7 且不动 = 卡在某条请求上；一个都不亮 = 中断根本没进来 |

★ **再往后（`usb_last_req` 版）**：8 颗灯改成显示**最后处理的那条 SETUP 的 `bRequest`**（① = bit0 … ⑧ = bit7）——
常见值：`0x06`=GET_DESCRIPTOR（②③亮）｜`0x05`=SET_ADDRESS（①③）｜`0x09`=SET_CONFIGURATION（①④）｜
`0x00`=GET_STATUS（全暗）｜`0x20/0x21/0x22`=CDC 类请求｜**全亮 0xFF = 一条 SETUP 都没收到**。
「停在哪个 bRequest」就说明枚举卡在哪儿。

★ **最新一版（`usb_last_type`）**：左 4 颗 ①②③④ = `bRequest` 低 4 位、右 4 颗 ⑤⑥⑦⑧ = `wValue` 高字节
（GET_DESCRIPTOR 时就是**描述符类型**：`0x01` 设备｜`0x02` 配置｜`0x03` 字符串）。
例：`GET_DESCRIPTOR 配置` ⇒ ②③ ＋ ⑥；`设备` ⇒ ②③ ＋ ⑤；`字符串` ⇒ ②③ ＋ ⑤⑥。

★ **再往后（`usb_last_idx`）**：左 4 颗改成 `wValue` **低字节**（GET_DESCRIPTOR 时 = **索引**），右 4 颗仍是类型。
例：字符串 #0 ⇒ 左全暗 ＋ 右 ⑤⑥；#2 ⇒ 左 ⑥ ＋ 右 ⑤⑥；#0xEE ⇒ 左 ②③④ ＋ 右 ⑤⑥。

★ **最新（计数版）**：①②③④ = `usb_reset_cnt` 低 4 位、⑤⑥⑦⑧ = `usb_setup_cnt` 低 4 位 ——
用来区分「Windows 放弃了（两个都不动）」vs「Windows 在反复 reset 重来（复位数一直涨）」。

★ **最新（wLength 版）**：①②③④ = `wLength & 0xF`、⑤⑥⑦⑧ = `wValue & 0xF`（GET_DESCRIPTOR 时 = 索引）。

判读：插着主机、上拉起来了 ⇒ **①亮 ②暗**（全速空闲 = J 状态）、③亮；
**全暗** = 线上没电 / 上拉没起 / 接的不是 USB1D（板子上另一个口叫 `USB2HD`，接的是 PB6/PB7 ✗）。

★★ **2026-12-20 的第二颗坑：D+ 上拉在 `EXTEN` 里**

第一次烧出来：状态方块**黄**、只亮 ①（D+ 有电压）但主机看不见设备 ⇒ 上拉**没真正使能**。
`USBFS->BASE_CTRL.UC_DEV_PU_EN` 这一位**不够** ✗ —— CH32V20x 还有 **`EXTEN->EXTEN_CTR |= EXTEN_USBD_PU_EN`**
（`0x4002_3800` 的 **bit1**）。证据：EVT `USB/USBFS/DEVICE/CompositeKM/.../ch32v20x_usbotg_device.c:277`
就在 `USBDeviceInit()` 之后补了这一句 ✓（而 `CompatibilityHID` 那个例程里**没有**，我照它抄的 ✗）。
现在 `usb_cdc_init()` 里两样都写（`BASE_CTRL` 之后、PFIC 之前）。

★★ **2026-12-20 的第三颗坑：PA11/PA12 要设成「输入下拉」**

补了 EXTEN 之后：灯 ①、⑤ 都亮（D+ 高、上拉位写了）但主机还是看不见设备 ✗。
WCH 自己的 USB IAP（`IAP/USB_UART/CH32V20x_IAP/CONFIG/hw_config.c` 的 `USB_Port_Set(ENABLE)`）
在**同一个端口**上还做了一件事：

```c
GPIOA->CFGHR &= 0xFFF00FFF;  GPIOA->OUTDR &= ~(3 << 11);
#if D8 || D8W  →  GPIOA->CFGHR |= 0x00044000;   // 浮空
#else          →  GPIOA->CFGHR |= 0x00088000;   // ★ CH32V203（D6）走这条 = 输入下拉
```
我们之前 PA11/PA12 是复位缺省的**浮空输入**（`CFGHR = 0x4444…`）⇒ 现在照它设成 IPD（`CFGHR |= 0x88000`
＋ `OUTDR 位 11/12 = 0`），并且把 `GPIOA` 的时钟显式开一次。

★★ **2026-12-20 的第四颗坑（真正的根因）：插错口了** —— 见 §2 那张表：`USB1D` = USBD（PA11/PA12，
bootloader 用），`USB2HD` = **USBFS（PB6/PB7）** = 本固件用。万用表量 PA12 = 0 V 也对得上：
我们的固件根本没在 PA11/PA12 上拉，它拉的是 **PB7**。<br>
换到 `USB2HD` 后 Windows 立刻认出设备（设备管理器「其他设备」下出现 **`pixel-main`**，
`USB\VID_1A86&PID_8021\0001`）✓

★★ **第五颗坑：IAD 让驱动装不上** —— 设备出来了但是「其他设备 / pixel-main」带感叹号
（`CM_PROB_FAILED_INSTALL`）。Windows 给它算的兼容 ID 是 `USB\Class_02&SubClass_01&Prot_00`，
而 `C:\Windows\INF\usbser.inf` 只认 `USB\Class_02&SubClass_02&Prot_01` / `USB\Class_02&SubClass_02` ✗。
原因是设备类 = 02（单功能 CDC）却**又放了 IAD**（IAD 是给 `0xEF/02/01` 复合设备用的）⇒
把 IAD 那 8 字节删掉（配置描述符 75 → **67**），就是 FTDI/Arduino 那套最普通写法 ⇒ 自动绑 `usbser.sys` ✓

★★ **第一次烧出来是「黄」**，原因就是向量表脚标写错：我按 CH32V003 的算法写成 `16 + 59 = 75`，
而 CH32V20x 的 `ch32v20x.h` 里 **IRQn 枚举已经把 16 个核异常算进去了**（`NonMaskableInt = 2` …
`WWDG_IRQn = 16` … `USBHD_IRQn = 59`）⇒ **脚标 == IRQn**。
证据：逐条数 EVT 的 `Startup/startup_ch32v20x_D6.S`，`WWDG_IRQHandler` 在第 16 个字、
`USBHD_IRQHandler` 在第 59 个字 ✓（现在 `startup.S` 按 14 / 43 / 1 / 24 拼出，`0xEC` 那个字 = `usbhd_isr` ✓）。
中断进不来 ⇒ SETUP 永远没人理 ⇒ 设备枚举不出来（屏还亮着、电脑上什么都没有）✓

**怎么验**（电脑上）：

```bat
py -X utf8 hardware\pixel\tools\cdc_read.py            :: 自动找 1a86:8021，一直收
py -X utf8 hardware\pixel\tools\cdc_read.py --ports    :: 先看看串口都在不在
```
出来就是每 0.5 s 一帧 8×8 的数（这一版应当是中间 255、往外 204/153/102/51）。
★ 读数应当和**屏上的颜色**对得上（同一个 `band_of()` 算出来的 ✓）—— 两个同时错才说明是算法错，
只错一个就是那一侧的问题（屏 / USB）。

排错：

| 症状 | 先查 |
|---|---|
| `--ports` 里没有 `1a86:8021` | **先看屏上那颗状态方块的颜色**（§6.1）；再看设备管理器有没有「未知 USB 设备」|
| 设备管理器：「其他设备 / **pixel-main**」带感叹号（`CM_PROB_FAILED_INSTALL`）| 描述符里**别放 IAD**（见下）—— 带着 IAD 时 Windows 算的兼容 ID 是 `Class_02&SubClass_01&Prot_00`，`usbser.inf` 要的是 `...SubClass_02&Prot_01` ⇒ 装不上驱动 ✗ |
| 设备管理器：「未知 USB 设备（设备描述符请求失败）」| 多半是 EP0 **分包**的问题（67 B 的配置描述符要 64 ＋ 3 两包）—— 看 `usb_on_ep0_in()` |
| COM 口有、但一个字节都没有 | `usb_cdc_ready()`（`dev_cfg`）置上了吗？`tx_busy` 卡住了吗（主机不读就走不动）|
| 收到的不是 64 的倍数 / 乱 | 主机那侧要攒满 64 才切（`cdc_read.py` 已经是 ✓）|

## 7. 已知限制 / 下一步

1. **`USART1 ↔ U1`**（`PA9`=TX → `U1.PD6`、`PA10`=RX ← `U1.PD5`）：收 64 个节点的读数、
   发颜色帧 —— 之后**屏上的 8×8 和 USB 报的 64 字节就都是真数据**（现在两边是同一个假模板）。
2. **SPI1 用 DMA**（SPI1_TX = DMA1 通道 3）：现在整屏 108.8 KB 是 CPU 一个字节一个字节怼进去的
   （18 MHz ≈ 48 ms，还行）；上 DMA 之后顺手能把 SPI 提到 36 MHz。
3. **字**：标题带还没写字（要一张 5×7 或 8×16 的点阵字库）。
4. **USB 只做了「上报」**：EP2 OUT 收得到但没解析（主机发命令还没做）。
5. ⚠ **`delay_ms` 的口径**：照 WCH 自己 `Debug/debug.c` 的写法（SysTick 比较模式，
   `p_ms = SystemCoreClock / 8000`）。现在是 `g_sysclk_hz`（`clk_init_144()` 改成 144 MHz，
   失败就留在 8 MHz）—— 真机上所有延时**整体偏快/偏慢**就秒表掐心跳点改那一处。
6. ⚠ **PLL 成不成要在真机确认**：`clk_init_144()` 返回 0（HSE 没起振）时会**悄悄退回 8 MHz** ——
   屏照常亮（SPI 变 1 MHz，慢但不黑），但 USB 一定不通 ⇒ 见 §6 排错第 1 行。

## 8. 文件

```
main-mcu/
  Makefile / build.bat      编译
  ld/ch32v203c8t6.ld        64 KB Flash @0x0000_0000 ＋ 20 KB RAM @0x2000_0000
  src/startup.S             最小启动（向量表 + .data/.bss + 跳 main）
  src/regs.h                RCC（含 clk_init_144）/ GPIOA / SPI1 / SysTick / USBFS 寄存器 + delay_ms
  src/st7789.h/.c           ST7789 驱动（初始化、set_window、fill_rect）
  src/usb_cdc.h/.c          USBFS 设备：最小 CDC-ACM（描述符、EP0 控制传输、批量上报）
  src/main.c                画那张假 8×8 热力图 + 心跳 + 0.5 s 一次 USB-CDC 上报
```
