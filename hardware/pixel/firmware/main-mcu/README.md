# main-mcu —— 主板主控 U2（nanoCH32V203 = CH32V203C8T6）固件

> 台架目标（不变）：**让面包板稳定实现「检测 + 显示 13.56 MHz 信号强度」**。
> 主板 `pixel-main-breadboard-v2.fzz` 的 U2 就是这颗 CH32V203：**USB-C 上报** ＋ **喂 64 字节热力图给 U1**（链首）
> ＋ **驱动 1.9″ 屏**。本目录是它的固件：**① 点亮屏**（2026-12-20 实拍确认 ✓）＋ **② USB-CDC 上报 64 字节**
> （同日加 ✓）；剩下的见 §7。

## 1. 这一版做什么 / 不做什么

| | |
|---|---|
| ✅ 做 | **SPI1 + ST7789 初始化**；屏现在画的是 **USB SETUP 日志屏**（2026-12-20 晚临时占位，见 §6.1）＋ 左上角 1 Hz 心跳点。**假数据 8×8 热力图**那一屏先让位，CDC 通了就换回来（`band_of()`/`BAND`/`GRID_*` 都还在）|
| ✅ 做（2026-12-20 加）| **USB-CDC**：电脑上多一个 COM 口，每 0.5 s 上报 **64 字节**（8×8，行优先）—— 数据这一版还是假的 |
| ✅ 顺带 | **PLL 144 MHz**（HSE 8 MHz × 18）＋ USBCLK = PLL/3 = **48 MHz**（USBFS 必须，不做它 USB 根本不工作）；SPI1 改 /8 = 18 MHz |
| ✅ 做（2026-12-20 加）| **USART1 ↔ U1**：收 64 字节读数帧（`AA 55 40 40 … CRC8`），屏和 USB 都换成**真读数** —— 见 **§6.2**（这一版只做「收」，TX 等 U1 换固件）|
| ✗ 不做（下一步）| U1/节点的固件（链上汇总读数 / 节点 ADC 测场强）、发颜色帧、SPI1 用 DMA、中文字库 |

★ 为什么先点屏：屏那 6 根信号是 2026-12-20 刚按 A15（线距 2.54 mm）重排走线的
（见 [`../chain-iap/README.md`](../chain-iap/README.md) §11.1），**点得亮 = 那 6 根接对了** ✓。

## 2. 接线（和主板图逐脚一致）

★ 图：**主板 ＋ 1 个节点（只接一块像素台架）** = [`pixel-main1node-breadboard.fzz`](../../pixel-main1node-breadboard.fzz)
（预览 `pixel-main1node-breadboard_preview.png`，生成器 [`build_main1node_bb.py`](../../build_main1node_bb.py)）——
上面写着中文标注（主控 U2 / 链主控 U1 / 屏 LCD1 / 节点 / 线圈 L1 / 1010 灯 / 3P 线）。
只看主板那张 = [`pixel-main-breadboard-v2.fzz`](../../pixel-main-breadboard-v2.fzz)。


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
（现在 **5220 B** text ＋ 8 B data ＋ 1188 B bss，64 KB Flash 用掉 8%）。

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
2. **黑底** ＋ 最上面一条深灰标题带：★ 2026-12-22 起**有字**了 —— ★ 2026-12-25 起写
   **`N:xxxxmV`**：`N` = 有答的格子里读数最大的那格（**1…8**，从 1 起 —— 和开机「蓝闪 N+1 下」一个口径；
   一格都没答过 ⇒ `0: ---mV`；★ 原来固定写 0 格），
   从没答过的格（age 15）不参与（4 位数字右对齐 ＋ `mV`；**不带档位名** —— 字的颜色就是档位色，
   和热力图 / 节点灯同色 ✓）。**收到过真读数才写**（假模板那阵标题带空着）。
   一格都没答过 ⇒ `N: ---mV`。值 = `v × 1251 / 64`（12-bit 码 → mV），四舍五入到 10 mV。
   字是 5×7 点阵放大 **2** 倍（`src/font5x7.h/.c`，10×14；★ 加格子号后从 3 降到 2，8 个字 = 96 px），
   从 x=18 起；
3. 中间 **自适应格区**（★ 2026-12-25 起）：按答过的节点数（年龄帧 `age != 15` 的格子）画 **N 个大格**
   —— 1…4 颗 ⇒ 一列 N 行（160 × 272/N，格子里写 `N:xxxxmV`，2× 字）；5…8 颗 ⇒ 两列（1× 字）；
   还没收到年龄帧 / >8 颗 ⇒ 老样子 **8×8**（中央 4×4 红 → 橙 → 黄 → 绿 → 四角蓝 的假模板）。
   ★ 6 档里的**黑**这一版画不出来：`band = 5 − d2/20`、d2 最大 98 ⇒ 最小只到 1=蓝 ✓；
4. 标题带上一颗**小白点 1 Hz 闪** ⇒ 说明主循环还在跑（不是卡在初始化）。
   ★ 它是**竖屏坐标**的左上 ⇒ **屏横着放**（现在的摆法）时看到的是**右上角**那颗白点 ✓
   （2026-12-20 用户实拍：8×8 彩块 ＋ 右上白点，一次点亮 ✓）
5. 标题带**右边**那颗 16×16 方块 = **USB 状态**（绿 = 枚举成功，黄/青 = 卡在哪，见 **§6.1**）
6. ★★ **`clk_init_144()` 失败 ⇒ 故障屏**（2026-12-21 加，用户定「要有明确提示」）：
   整屏**红底 ＋ 中间一个粗白 X，X 每 0.5 s 反色闪** ⇒ 一眼看出「时钟没起来」，
   这时**没有热力图、没有 USB/USART、没有状态方块**（8 MHz 下 USB 不可能通）。
   以前是悄悄退回 8 MHz 还照画热力图（看着像正常 ✗）。⚠ 8 MHz 刷屏慢（整屏 ~0.3 s）⇒ 闪得慢是正常的。
   怎么查见 §6.1 表下面那段。
7. ★ 想看 **SETUP 日志屏**（枚举调试用）：把 `src/main.c` 的 `USB_DIAG_SCREEN` 改成 1，
   屏就换成 8 行 SETUP 灯阵（版式见 §6.1）——2026-12-20 晚上就是靠它定位枚举问题的，之后已换回热力图。
8. ★ **屏是「局部刷新」的**（2026-12-20 晚改，用户提「整屏重画看着闪」）：背景＋标题带只在开机画一次，
   8×8 每轮**只重画变了的格子**（`shown[][]` 记着屏上现在是什么），状态方块颜色不变就不重画。
   之前每 0.5 s 重画整屏 = 153 KB 像素流 / ~70 ms，肉眼就是闪一下；现在假数据一格都不变 ⇒ **0 字节**。

排错（按症状）：

| 症状 | 先查 |
|---|---|
| 全黑、背光也不亮 | `BLK`(PA1)→屏第 8 脚？屏 `VCC` 是不是接到 **5 V** 了？`GND` 通不通？ |
| 背光亮、全黑 | `CS`/`DC`/`RES` 三根；`SCK`/`MOSI` 有没有插错列（用逻辑分析仪抓 PA5：应当有一串一串的突发）|
| 全白 / 全花 | 面板没初始化成功：查 `RES`(PA4) 那根；再把 `delay_ms` 调大试试（见 §7 第 5 条）|
| 颜色反了（黑底变白底）| 把 `st7789.c` 的 `0x21 INVON` 改成 `0x20 INVOFF` |
| 画面方向 / 镜像不对 | 改 `st7789.c` 的 `MADCTL[]`（0x00 → 0x60 / 0xC0 / 0xA0）|
| **整屏红底 ＋ 闪的粗白 X** | **`clk_init_144()` 失败**（HSE 没起振 / PLL 没锁）⇒ 见 §6.1 表下面那段：查晶振、负载电容、选项字 |
| 电脑认不出 COM 口 | 设备管理器里有没有「无法识别的 USB 设备」？① 屏上有没有红底白 X（= `clk_init_144()` 失败，没有 48 MHz USB 时钟 ✗）；② 供电是不是插在 **USB1**（USB-C）上；③ 标题带那颗方块是黄 = 主机没发过总线复位 / 青 = 枚举卡在 EP0（§6.1）|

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
| 状态 | ★ **2026-12-20 实拍：通了 ✓** —— 设备管理器「端口 / **USB 串行设备 (COM14)**」，`cdc_read.py` 收到帧，内容正是 `255/204/153/102/51` 那张模板 |
| 中断 | `USBHD_IRQn = 59` ⇒ 向量表脚标 **就是 59**（★ CH32V20x 的脚标 == IRQn；`16 + IRQn` 是 CH32V003 的算法 ✗，踩过 —— 见下面「状态方块」），PFIC 使能 IENR[1] bit 27 |

### 6.1 ★ 屏上的 USB 状态方块（2026-12-20 加，用户第一次烧没认出来之后）

**屏是唯一「不用电脑也能看」的诊断口**：标题带右边那颗 16×16 方块，颜色一句话就能说清卡在哪：

| 颜色 | 含义 | 下一步 |
|---|---|---|
| ~~**红**~~ | ~~`clk_init_144()` 失败~~ —— ★ 2026-12-21 起**不再有这颗方块**：`clk_init_144()` 返回 0 会直接进**故障屏**（整屏红底 ＋ 会闪的粗白 X，见 §5 第 6 条），方块/热力图都不画了 | 见下面那段「故障屏怎么查」 |
| **黄** | PLL 好了，但 `usb_reset_cnt == 0` —— **主机一次总线复位都没发** | 主机没看见设备：USB 线 / 供电是不是插在 USB1 / D+ 上拉（`UC_DEV_PU_EN`）|
| **青** | 收到总线复位了，但一直没 `SET_CONFIGURATION` | 枚举卡在 EP0（描述符 / 分包 / **向量表脚标**）|
| **绿** | 枚举成功 | 电脑上应当有 COM 口 ⇒ `cdc_read.py` |

**★ 故障屏（`clk_init_144()` 失败 —— 2026-12-21 加）怎么查**（按顺序）：

1. **晶振（HSE 8 MHz）**焊没焊好 / 虚焊？ 是不是被 **WCHISPTool 的选项字**改过？
2. 晶振的**两颗负载电容**对不对、有没有短路；
3. 万用表：起振时 `OSCIN/OSCOUT` 大约 **1.0 V 偏置**（示波器能看到 8 MHz）；
4. 也可能是「HSE 起振了但 **PLL 没锁 / 切不过去**」—— `clk_init_144()` 里 `PLLRDY` 和 `SWS` 两处
   等待**原来是无界死等**（2026-12-21 补了超时 ⇒ 超时也返回 0 ⇒ 一样出故障屏，不再卡死没提示）。

★★ **底部的诊断灯（2026-12-20 晚已升级成「SETUP 日志屏」）**

试过好几版：`D+/D-/ATTACH/BUS_RESET/PU_EN` 五颗电平灯 → `bRequest` → `wValue` → `索引` → `wLength`，
一轮一轮猜「卡在哪条请求」。**最后换成整屏日志**（一次实拍就能解码全部信息，比一颗一颗猜快得多）：

```
标题带：  ▣ 心跳(1 Hz)     ▣▣▣▣▣▣▣▣ = usb_log_cnt（一共来过几个 SETUP，左→右 b7…b0）      ■ 状态方块
中间 8 行（最上面那行 = 最新一条 SETUP，往下越老），每行 3 组 × 8 颗灯：
        组① = 字节 1（bRequest）   组② = 字节 2（wValue 低）   组③ = 字节 3（wValue 高）
        每组的 8 颗灯 左→右 = b7…b0（最左亮 = 0x80，最右亮 = 0x01）
        颜色：白 = 正常回了数据   橙 = 我们回了 STALL（usb_log_err[0]）
最底一行 = 最新那条的**字节 6（wLength 低）**，8 颗大灯
```

解码举例：`80 06 00 01 | 00 00 40 00` ⇒ 组① = `06`（GET_DESCRIPTOR）、组② = `00`、组③ = `01`（设备描述符）、
底行 = `40`（64 字节）；`00 09 01 00 | 00 00 00 00` ⇒ 组① = `09`（**SET_CONFIGURATION**，出现它就是枚举通了）、
组② = `01`。★ 代码位置：`usb_cdc.c` 的 `log_setup()`（环形移位，最新在 `[0]`）＋
`main.c` 的 `draw_setup_log()`。**热力图那一屏先让给它**（CDC 通了再换回去）。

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
把 IAD 那 8 字节删掉（配置描述符 75 → **67**），就是 FTDI/Arduino 那套最普通写法。
（⚠ 这一条**不是**真正的原因，见下一条 —— 删 IAD 是对的、但不解决问题。）

★★★ **第六颗坑（真元凶，2026-12-20 晚）：配置描述符里字段整体错位一格**

删了 IAD、删了字符串、PA11/PA12、EXTEN 全补上之后，Windows 还是报
`Class_02&SubClass_01&Prot_00`、**从来不发 SET_CONFIGURATION**（状态方块一直青）。
`xxd` 出二进制看设备描述符明明是 `02 02 01`、配置描述符也确实是 67 字节 —— 于是「Windows 到底读了啥」
绕了整整一晚。真正的答案是：**接口描述符里少写了一个字节**。

```
写的是： 09 04 00 01 02 02 01 00 00     ← 接口 0
字段读： bLen=9 type=04 num=0 alt=**1** nEp=**2** class=02 sub=**01** proto=**00**
                                        ↑ Windows 算出来的兼容 ID 就是这一组！
应该是： 09 04 00 00 01 02 02 01 00     ← alt=0、nEp=1（通信接口只有 EP1 IN 一根）
接口 1 一样错：09 04 01 02 0A 00 00 00 00  ⇒ alt=2、**nEp=0x0A(10)**、class=00 ✗
```

`bNumEndpoints=10` 会让主机往后数 10 个端点描述符 —— 读到的全是别的描述符 ⇒ Windows 判配置描述符非法
⇒ 不发 `SET_CONFIGURATION`，顺手算了个 `Class_02&SubClass_01&Prot_00` 出来（就是接口 0 被写坏的那三个字节）。
**根子是最初写 `cfg_desc[]` 时靠人眼数字节**（一样的问题之前已经咬过一次：少一字节导致 74 ≠ 75）。

现在的防呆：
- `src/usb_cdc.c` 里 `_Static_assert(sizeof cfg_desc == 67, ...)` ＋ `_Static_assert(sizeof dev_desc == 18, ...)`
  ——**字节数**编译期钉死（C 的 `_Static_assert` **不能用数组元素**，所以字段级的检查放电脑侧）；
- `hardware/pixel/tools/check_usb_desc.py`：把两个数组解析出来**按 bLength 链走一遍**，
  逐字段核（每张描述符的 bLength 对不对、接口 alt 必须 0、`bNumEndpoints` == 后面真的跟着几个端点、
  接口 0 = 02/02/01、接口 1 = 0x0A、别夹 IAD）。**改完描述符就跑一下**：

```bat
py -X utf8 hardware\pixel\tools\check_usb_desc.py      :: 0 = 全过；1 = 列出每个错字段
```

（拿旧版试过：它逐条吐出 `接口 0: bAlternateSetting=1` / `bNumEndpoints=2，但实际跟着 1 个` /
`接口 0 类三元组 = 02/01/00` —— 就是 Windows 报的那一组 ✓）

★★ **第七颗坑（枚举通了之后才暴露）：`delay_ms()` 实际只有 ~190 ms**

枚举通了之后看到 `cdc_read.py` 打出 `#192 t=51.49 s` ⇒ 帧周期 **268 ms**，不是该有的
574 ms（500 延时 ＋ 画屏 ~75 ms）。查出来是 SysTick 的**比较模式是「CNT 恰好等于 CMP」**、
不是「≥」：`delay_ticks()` 里**没把 CNT 清零**，CNT 只会一路涨 —— 一旦超过某个 CMP（哪怕一次），
后面所有 ≤ 它的延时**永远不命中** ⇒ 每次都是 `guard` 空循环跑满（≈190 ms 固定值）。
因为有 guard 兜底，屏照常亮、USB 照常通，**特别隐蔽**。
修法（照 LiteOS 的 V4A port `los_timer.c: HalSysTickReload`）：每次延时前
`SysTick->CTLR &= ~1; SysTick->CNT = 0; SysTick->SR &= ~1;` 再写 CMP。
★ 验：`cdc_read.py` 的 `t=` 应当变成 **~0.57 s/帧**。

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
| 设备管理器：「其他设备 / **pixel-main**」带感叹号（`CM_PROB_FAILED_INSTALL`）| **先跑 `tools/check_usb_desc.py`**（§6.1 第六颗坑：描述符字段错位会让兼容 ID 变成 `Class_02&SubClass_01&Prot_00`）；再确认配置描述符里**没有 IAD** |
| 设备管理器：「未知 USB 设备（设备描述符请求失败）」| 多半是 EP0 **分包**的问题（67 B 的配置描述符要 64 ＋ 3 两包）—— 看 `usb_on_ep0_in()` |
| COM 口有、但一个字节都没有 | `usb_cdc_ready()`（`dev_cfg`）置上了吗？`tx_busy` 卡住了吗（主机不读就走不动）|
| 收到的不是 64 的倍数 / 乱 | 主机那侧要攒满 64 才切（`cdc_read.py` 已经是 ✓）|

## 6.2 `USART1 ↔ U1`（2026-12-20 加：这一版**只做「收」**）

| 项 | 值 |
|---|---|
| 接线 | `PA9` = USART1_TX → `U1.PD6`｜`PA10` = USART1_RX ← `U1.PD5` |
| 参数 | **115200 8N1**（144 MHz / 115200 = **1250**，整除、零误差 ✓）|
| RX | **中断 ＋ 256 B 环形缓冲**（主循环 20 ms 一轮，靠轮询 `RXNE` 会丢字节 ✗）；向量表脚标 **53** ＝ `USART1_IRQn` ✓ |
| 帧 | 和链上**同一套**：`[0xAA][0x55][CMD][LEN][payload×LEN][CRC8]`（CRC8 = poly 0x07、初值 0，覆盖 CMD/LEN/payload）|
| 命令 | `0x40` 读数：载荷 **64 B** = 8×8 读数，行优先，一字节一格（0…255）｜★ 2026-12-22 加 **`0x41` 读数年龄**：载荷 **32 B** = 64 格 × 4 bit（低 4 位 = 偶数格、高 4 位 = 奇数格），`0` = 本轮刚答、`1…8` = 没答/还在保持上一次、`15` = 开机到现在一次都没答过 |
| 显示 | 读数 → 档位 = **门限 26/41/77/128/179**（= 500/800/1500/2500/3500 mV，**与节点灯同一套** ✓ 2026-12-20 晚改，原来是 `v*6>>8` 均分）；屏按档上色、USB 上报**原始 64 个数** |
| ★ 年龄怎么画（2026-12-22）| 档位色照旧；**`1…8` 的格子把颜色压暗一半**（`(c>>1)&0x7BEF`）；**`15` 的格子画灰 `0x528A`**（≈82,82,82；原来 `0x2104`＝33,33,33 **在屏上根本看不见** ⇒ 提亮，用户实拍定的）= 这个位置从来没答过。收不到 `0x41`（老 U1 / 假 U1 不发）时按老样子画 ✓。**CDC 的 64 B 一个字都没动** |
| ★ 0 档的颜色（2026-12-22 **定稿**）| 整条梯度重排成 **暖白 → 蓝 → 绿 → 黄 → 橙 → 红**（原来 `0x0000` 纯黑看不见 ✗、中间试过深蓝但和 1 档蓝在 LED 上分不出来 ✗）。`BAND[0]` = 暖白 `RGB565(0x6E,0x58,0x34)`（比灯的 `(52,40,24)` 亮一点，屏上才看得见）；灯 `led_band_show()` 用同一套 6 个颜色 ✓ |
| 没有读数时 | 还是**假模板**（`band_of()`：中央强、边缘弱）⇒ 屏上"还是那张假图" = 还没收到任何读数帧 ✓ |

### ⚠ 这一版**故意不开 TX**（PA9 保持输入）

U1（CH32V003）**之前**烧的 `chain-master.hex` 里 `PIN_TX_MASK` 把 **PD0/PD2…PD7 七个脚一起当链 TX
推挽驱动** —— 其中 **PD5/PD6 正是接 U2 的 PA10/PA9 那两根线** ✗。U2 要是把 PA9 也设成复用推挽，
两头就在同一根线上对顶（中间没串阻）。
⇒ U2 这一版只把 PA10 设成输入上拉（收）。
★ 2026-12-20：**U1 的读数版固件已经写好了**（`../chain-iap` 的 `build/u1-master.hex`，见那份 README §11.6）——
它 `link_tx_mask(PIN_TX_SOLO)` = **只驱动 PD2**，`PD5/PD6` 让给 USART1 ⇒ 对顶问题没有了，
那时就可以（但**目前还没什么要发的**）调 `usart1_tx_enable()` ✓

### 怎么验（两条路都能验）

`px_feed()` 这个解析器有**两个**字节来源：`USART1 RX`（U1）和 **`USB-CDC EP2 OUT`（电脑）**。
- **A. 电脑当「假 U1」**（不用改 U1 就能验）：


```bat
py -X utf8 hardware\pixel\tools\cdc_send.py                :: 发「从左到右渐亮」那一张
py -X utf8 hardware\pixel\tools\cdc_send.py --pattern dot  :: 只有右下角亮
py -X utf8 hardware\pixel\tools\cdc_send.py --pattern rand --n 5 --interval 1
```

判据（三条同时）：
1. **屏上 8×8 变成那张图**（`--pattern grad` ⇒ 每行从左到右 暖白→蓝→绿→黄→橙→红 渐亮）；
2. `cdc_read.py` 收到的 64 个数**和 `cdc_send.py` 发的完全一样**（屏和 USB 同源 ✓）；
3. 屏只在**变了的格子**上动作（局部刷新，不闪）。

帧本身自检（不接板子）：`--pattern ramp` 发出去的应当是
`AA 55 40 40 00 04 08 0C … FC <CRC>`。

- **B. 真的 U1**（2026-12-20 起）：U1 烧 `../chain-iap/build/u1-master.hex`，
  它每 ~0.7 s 从 USART1 推一帧 `0x40`（节点读数，见那份 README §11.6 / §5.6）；
  U2 这边**一行都不用改** ⇒ 屏上的 8×8 和 `cdc_read.py` 收到的 64 个数就是**节点量到的场强** ✓
  （⚠ 节点 bootloader 也要换新的 `chain-node.hex`，`APP_BASE` 改了）。

## 7. 已知限制 / 下一步

1. **`USART1 ↔ U1`** 还剩两半：
   - **U1 侧**（CH32V003）：★ 2026-12-20 已写 —— [`../chain-iap/README.md`](../chain-iap/README.md) **§11.6**，
     产物 `build/u1-master.hex`（链 TX 只 PD2 ＋ USART1 推 `0x40` 帧 ＋ `READV` 问读数）；
   - **节点侧**（CH32V003）：bootloader 里加 `READV` 应答（宽度编码 8 个脉冲）＋ `rc.c` 的 ADC 采样
     —— 见 §5.6；`APP_BASE` 已 0x1000 → 0x1800 ⇒ 节点要重烧 `chain-node.hex`。
3. **SPI1 用 DMA**（SPI1_TX = DMA1 通道 3）：现在是 CPU 一个字节一个字节怼进 SPI1_DATAR 的
   （18 MHz；局部刷新之后每轮通常只有几格 = 几 KB，先不急了）；上 DMA 之后顺手能把 SPI 提到 36 MHz。
4. ✅ **字**（2026-12-22 做了）：`src/font5x7.h/.c`（5×7 点阵，只收屏上要写的 13 个字符），
   标题带写 **`N:xxxxmV`**（`N` = 有答的格子里读数最大的那格；`draw_title_text()`，字没变就不重画；
   2026-12-25 起，原来是固定 0 格）；档位名去掉了、字放大到 2 倍（加了格子号：`N:` 占了 2 个字）。
   中文/更大字库还没做。
5. **USB 的「收」已经用起来了**（EP2 OUT → 环形缓冲 → `px_feed()`，见 §6.2），
   但**还没有命令**：现在只认 `0x40` 读数帧。要加"主机发命令/配置"就在 `pixlink.c` 的 `dispatch()` 里加 case。
6. **`delay_ms` 的口径**：照 WCH 自己 `Debug/debug.c` 的写法（SysTick 比较模式，
   `p_ms = SystemCoreClock / 8000`）。现在是 `g_sysclk_hz`（`clk_init_144()` 改成 144 MHz，
   失败就留在 8 MHz）—— ★ 2026-12-20 已修掉「CNT 不清零 ⇒ 延时永远跑满 guard（~190 ms）」那个坑
   （见 §6.1 第七颗坑）；修完帧周期应当 ~0.57 s。
7. ✅ **`clk_init_144()` 失败现在有明确提示了**（2026-12-21 改，用户定：「不许悄悄退回 8 MHz」）：
   返回 0 ⇒ **故障屏**（整屏红底 ＋ 会闪的粗白 X；不画热力图、不开 USB/USART）＋
   `clk_init_144()` 里 `PLLRDY` / `SWS` 两处等待补了超时（原来是**无界死等** ⇒ PLL 不锁就卡死、屏上什么都不说 ✗）。
   查法见 §6.1「故障屏怎么查」。
8. ⚠ **U1 换新固件之前别调 `usart1_tx_enable()`**（理由见 §6.2：PA9↔PD6 会跟 U1 的链 TX 对顶）。

## 8. 文件

```
main-mcu/
  Makefile / build.bat      编译
  ld/ch32v203c8t6.ld        64 KB Flash @0x0000_0000 ＋ 20 KB RAM @0x2000_0000
  src/startup.S             最小启动（向量表：53 = USART1、59 = USBHD，其余 trap）
  src/regs.h                RCC / GPIOA（gpioa_cfg / gpioa_cfg_hi）/ SPI1 / USART1 / SysTick / USBFS + delay_ms
  src/st7789.h/.c           ST7789 驱动（初始化、set_window、fill_rect）
  src/usb_cdc.h/.c          USBFS 设备：最小 CDC-ACM（描述符、EP0、批量上报、EP2 OUT 环形缓冲、SETUP 日志）
  src/usart1.h/.c           USART1：115200 8N1，RX 中断 + 256 B 环形缓冲（TX 备好但默认不开）
  src/pixlink.h/.c          U1↔U2 帧解析（AA 55 CMD LEN payload CRC8），`px_feed()` 逐字节喂
  src/font5x7.h/.c          5×7 点阵字库（标题带写字用，28 个字符：数字/-/m/V/档位名那 14 个字母）
  src/main.c                20 ms 一轮：喂字节→0.5 s 一帧（屏局部刷新 + 标题带读数 + USB 上报）
```

★ 电脑侧工具（在 `hardware/pixel/tools/`）：
`check_usb_desc.py`（描述符自检）、`cdc_read.py`（收 64 字节）、
**`cdc_send.py`（当「假 U1」灌读数，验真数据上屏）**。
