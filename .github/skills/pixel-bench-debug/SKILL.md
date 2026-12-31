---
name: pixel-bench-debug
description: 面包板 NFC 台架（CH32V006 节点链 + CH32V006 主控 U1 + CH32V203 屏 U2）的排障与验收流程 —— 解 LA 抓包、烧写、灯语与门限口径、链上位率口径、2026-12 踩过的坑。
---

# Pixel 台架排障（`hardware/pixel`）

## 1. 上电一眼看状态（灯语）

- **白闪 0.6 s → 红闪 N 下**（复位原因：1=NRST、2=上电/掉电、3=软件、4=IWDG、5=WWDG、**6=CPU LOCKUP（CH32V006 EXTEN_CTR）**、7=ADC、8=OPA/CMP、9=未知）→ **黄闪 M 下 = 用了备用 RX 脚**（M = 脚号+1：1=PC0、3=PC2…6=PC5；没黄闪 = PC1 ✓）→ 状态色；**高亮白灯常亮且拿开手机不恢复 = `startup.S` 的 `trap: j trap` 挂死（不复位，只能断电）**
  ⚠ `EXTEN_CTR.LKUPRST` 粘滞到断电重上电；查复位原因前先断电再上电
- **暗蓝 `(0,0,120)`** = 链上收到帧、但**没被 ENUM 点名**（`my_index=0xFF` ⇒ 永远不答）
- **暖白 `(52,40,24)`** = 有答、没场；蓝 / 绿 / 黄 / 橙 / 红 = 6 档（门限 **500/800/1500/2500/3500 mV**）
- 屏：暖白=有答没场 ｜ 深灰=从没答过（age 15）｜ 标题带 `N:xxxxmV` = 有答里最亮那格（**N 从 1 起**，和「蓝闪 N+1 下」同口径）

## 2. 解 LA 抓包（4 通道：CH0=主控 DATA，CH2/CH4/CH6=各级节点 PD2）

```
py -X utf8 bench_nodes.py _work/la/xxx.sr        # 一页纸：帧距 / 逐级转发率 / 各 idx 应答与值域
py -X utf8 bench_decode.py _work/la/xxx.sr --proto chain --channel 0 --audit   # 四判
```

正常口径（2026-12-25 实测，3 节点 100 s 零掉帧）：
- 帧距：空位 **71.4 ms** ｜ 有答 **101.3 ms** ｜ 轮界 **180.2 ms** ｜ ENUM 后 **600 ms**
- 逐级转发 100%；`READV(0/1/2)` 各 ~1 次/轮；`--audit` 四判全过
- 脉宽（**新档 16/2/8/12**，2026-12-26 `-10.sr`）：`'0'` **3.5…5.5** ｜ `'1'` **8.0…11.5** ｜ 起始位 **18.0…19.0** µs
  （旧档 24/2/14/18 是 4.5 / 16.5 / 26.5）；位周期 **19.5 µs**、一字节 **183.5 µs**、一帧 6 B **1138 µs**
  ⇒ **载荷 43.6 kbit/s**；空位/有答 71.4–71.6 / 101.5–101.8 ms、**一轮仍 772 ms**（提速不改善刷新率 ✓）

## 3. 已知坑（都踩过，别再踩）

- **CH32V006 输出 nibble 只有 MODE=01**：推挽 `0x1` / 开漏 `0x5`（照 003 抄的 `0x6/0x3` 无效；`0x3` 被收成 `0x1` 所以灯还亮、掩盖问题）
- 节点每收一帧就开 **60 ms 反向窗口** ⇒ 主控「空位」必须等 **≥70 ms**（原来 41.6 ms ⇒ 隔一帧丢一帧、ENUM 常漏）
- `reverse_readv()` 的**纯接力窗口（named==0）不能 `bg_sample`**（7.4 ms 盲区会吞下游的标记/数据位）
- `pick_rx_pin()` 会被浮空脚噪声骗 ⇒ **PC1 有边沿就用 PC1**；换脚扫描只认「解出过一帧」的脚
  - 硬件一劳永逸（2026-12-25 实测秒启动 ✓）：把候选脚 **PC0/PC2/PC3/PC4 并到 DATA_IN_C**（PC5 那条线）
  - ⚠ 别碰 PC6（LED）/ PC7（停放在 GND 列）/ PD2（链 TX）/ PD5 / PD6（RC 采样）
- 节点只在 `payload[0] >= my_index` 时开窗口（上游格子直接跳过）
- **nanoDLA 上电后会把节点拖掉电**（2026-12-26）：4 通道全夹上 ⇒ **节点1 灯全灭**（= 掉电，不是收不到帧）；
  拔掉 **CH4/CH6** 就正常。LA 输入在 FX2 的 3.3 V 域，对 5 V 推挽输出有钳位/泄放 ⇒ 别夹在弱上拉网
  （主控 DATA：R100 ＋ 10 kΩ）上，**LA 线上串 1 kΩ**、或只夹源端引脚；抓包最小够用组合 =
  **CH0（链 DATA）＋ CH2（节点1 PD2）** ✓
- 「灯全灭」vs「暖白/暗蓝/黄闪」要先分清：**全灭 = 掉电或复位**；有颜色但不动 = 收不到帧/没被点名
- **改门限要三处同步**：`node_boot.c` 的 `led_band_show()` ／ 屏 `main.c` 的 `BAND[]` + `band_of_val()` ／ `bench_decode.py` 的 `BAND_EDGES`
- **链上位率不是改一个数**（`link.c`）：现在这档 `W_START/W_ONE/W_ZERO/W_BIT/W_START_GAP = 16/2/8/12/3`
  ⇒ 必须**同时**改 `rx_byte()` 的两个偏移（`w_start−11` ／ `w_start−4`，= `W_START−(W_ZERO+W_ONE)/2`
  与 `(W_START−W_ONE)/2`）、`T_START_MIN`(15)、`RX_T_ONE_FLOOR`(8)、`RX_T_START_FLOOR`(14)。
  ⚠ 只缩位宽、不动地板 ⇒ 地板高于起始位 ⇒ 每个字节解成 0x00 ⇒ **一帧都不认**（12-21 与 12-17 都栽在这）。
  闸门：`tests/chain_audit_selftest.py` ⑤ 会按 `link.c` 的常量验门限余量；`bench_decode.py` 的兜底
  `CH_T_START` / `CH_T_ONE` 也要跟着档位改。**改位率后主控 ＋ 3 节点必须一起重烧**（新旧不兼容）
- 每颗节点 C1/R1 不同 ⇒ `v = (peak−base)>>4` 绝对值不可横比 ⇒ **电容没统一前不做亮度标定**
- **手机贴死会挂片**（2026-12-25 实测挂一颗 006：能连能烧但灯不亮/ADC 异常 ⇒ 引脚级损伤）：
  贴死时 `5V` 轨 **6.39 V**（12-23 实测），而 006 与 1010 都是 **5.5 V 档**、`D4` 只转嫁能量不吸能。
  装 5.6 V 齐纳（`BR+`↔`GND`）之前：**手机 ≥ 2 cm，别贴死**。台架 120 起 `D9` = **BZT52C5V6**（库件，
  2 针 2.54 mm 排针载体；`K`→`pin17H`=`BR+`、`A`→`pin18H`，col18 经 `pin18G→pin20G` 接 `GND`，见 `hardware/pixel/README.md` §9l）——焊上之前仍按旧规矩。
  ★ 2026-12-26 实测：5.6 V `BZT52C5V6` **仍压不住**、006 照样重启 ⇒ 换 5.1 V `BZT52B5V1`（2W8，已入库 commit `6032350`）。
  ★ 2026-12-27 实测：`BZT52B5V1` 已压住过压（`BR+` max 5.0 V、`5V` 轨 4.81–4.93 V、`U1` VDD 4.9 V），
  但手机贴 `L1` 仍会 **LOCKUP 复位（红灯 6 下）或 `trap: j trap` 高亮白灯常亮** ⇒ 根因是 **U1 局部去耦/地回流**：
  `C2`（100 nF）**和 C3（10 µF 电解）都必须挪到 U1 pin9(VDD)=`pin22G` / pin7(VSS)=`pin24G` 脚根**
  （短脚就近焊/插）才彻底不重启，放顶部电源轨不够。
  面包板 121 的图（2026-12-31 `move_c3_u1root.py`）：`C2` = `pin22I`/`pin24I`、`C3` = **掰腿** `pin22H`/`pin24H`
  （本体摆 U1 上方空位 —— 电解脚距 2.54 mm，跨不了 22↔24 的 5.08 mm，详见 README §9o）。
  判坏先分「灯坏 or 006 坏」：LA 看 `PC6`(LED_DIN) 有无脉冲、示波器看 `RC` 节点随场动不动（判 `PD6`/`PD5`）

## 4. 烧写与编译

| 谁 | 工具 / 目标 | hex |
|---|---|---|
| 主控 U1（**CH32V006F8P7** TSSOP20，2026-12-25 从 003 换 006 ⇒ 手上是 TSSOP 那颗）| WCH-LinkUtility → **CH32V002/4/5/6/7** | `firmware/chain-iap/build/u1-master-006.hex` |
| 节点（CH32V006F8P7 TSSOP20）| WCH-LinkUtility → **CH32V002/4/5/6/7** | `firmware/chain-iap/build/chain-node-006.hex` |
| 屏 U2（CH32V203）| WCHISPTool → CH32V203 / **USB**（按 BOOT+RST）| `firmware/main-mcu/build/main-mcu.hex` |
| 灯珠电流测试（临时）| 003 转接板 → **CH32V003**；006 板 → **CH32V002/4/5/6/7** | `led-test-003.hex` / `led-test-006.hex`（`build.bat led-test`）|
| 老 003 主控（如果还在用）| WCH-LinkUtility → **CH32V003**（别选 002/4/5/6/7！）| `firmware/chain-iap/build/u1-master.hex` |

**1010 是不是「5 mA 版」**（`WS2812C-1010`）：1010 无丝印 ⇒ 量白（3 通道满亮）电流 —— **≈15 mA = 5 mA 版**、
**≈60 mA = 普通档**（单通道红：5 vs 12–20 mA，差得更开）。两种量法：① 不改固件 ——
`chain-node-006` 上电自带 **600 ms 全白白闪**，电源串 1 Ω 看台阶（≈18 mV vs ≈62 mV，要 5 V 供电）；
② **专用面包板 `pixel-led-test-breadboard.fzz`**（`U1` 003 转接板 ＋ `USB1` Type-C 供电 ＋ `J2` 电流口），
烧 `led-test-003.hex`（白→红→绿→蓝 各 2 s 满亮循环）：**J2 插跳线=正常；拔掉跨 mA 表** = 量灯自己
（≈15 mA vs ≈60 mA）；或跨 1 Ω 看 mV（1 mV = 1 mA）。⚠ 5 V 只插一个来源（USB1 或 LinkE 的 5V0）。
`USB1` 用的是库件 **`TypeC-4P-Adapter`**（`fritzing-parts-langhua`，`pin3F…pin6F` = VCC D- D+ GND）。
★ **已实测（2026-12-25 22:1x）**：红/绿/蓝 **各 6.0 mA**、白 **18.0 mA（= 3×6）** ⇒ 到货 100 颗是
**5 mA 版** ✓ ⇒ 节点灯全白按 **18 mA** 记账（不是 60 mA；3 颗全白 54 mA）。

```
hardware/pixel/firmware/chain-iap/build.bat build/chain-node-006.hex build/u1-master-006.hex build/led-test-003.hex
hardware/pixel/firmware/main-mcu/build.bat
```

## 5. 文档在哪

- `hardware/pixel/ch32v006-migration.md` §10.x —— 每次抓包的结论（§10.8 nibble 根因、§10.12/13 多节点、§10.14 3 节点通、§10.16 稳定性）
- `hardware/pixel/firmware/chain-iap/README.md` §11.12 / §11.14 —— 多节点判据与 2026-12-25 时序修
- `hardware/pixel/firmware/main-mcu/README.md` —— 屏（标题带 / 自适应布局 / 年龄帧）
- **节点板原理图 v200**（2026-12-26）：`hardware/pixel/README.md` 末节「节点板原理图 v200」＋
  `pixel-node-sch-v200.fzz`（`make_node_sch.py` 摆位 → `wire_node_sch.py` 接线）＋ `pixel_node_nets.py`（网表）
  ⚠ 三个坑：电容符号 **c0 在下 / c1 在上**（删 transform 后 PINS 会变，只有 `J1` 的 180° 要留）｜
  网标签**两边都要挂**（判定器只按同名并）｜标签 `geometry` ≠ 它的脚 ⇒ 用 `sch_net.label_geom` 反解，
  且 `direction="left"` 是「**脚在左边**」（与"文字朝哪边"相反）

## 6. 面包板图的坑（2026-12-25 踩到）

- **`bb_precheck` ⑤「一 bus 一网」只看插孔的脚** ⇒ **导线端点**落在别人的 bus 上（= 实物短接）它不报 ✗。
  要自己核：union-find 时 ① 板孔按 `breadboard2.fzp` 的 `<bus>` 合并、② **导线自身两端要 union**、
  ③ `fzz` 里的 `connect` 双向都要走 —— 否则会算成「每条网 4 片」，那是自己工具的 bug（不是图断了）。
  核对点：5 张网各 1 片、互不短接；`U1.connector20`（转接板多出来的 GND 脚）本来就并在 GND 网里 ✓。
- `bb_route4` 换件后常会**长 1 处交叉**：本图给 builder 传 `PP_NORAIL=1`（禁用对侧轨 X/W）就变 0 交叉
  （代价总长 283 → 342 mm；判据里「交集优先于长度」）。
- **`WS2812`/`CH32` 换封装 = 脚序整体挪位**：`CH32V006F8U7`（QFN20）↔ `CH32V006F8P7`（**TSSOP20**）转接板
  几何逐点相同、但 **connector 号 +3 位**（VDD 5→8、VSS 3→6、PD2 15→18、PD5 18→1、PD6 19→2、PD1 14→17）
  ⇒ 「孔位不动」≠「接线不动」✗，6 张网全要重落。**用户说过型号就按型号来**（别默认 QFN）。
- `RSR03MB102` 的电源轨**每 6 列断一次**（col 8/14/20/26/32/**38**/44/50/56 的 X/W/Y/Z 孔不在任何
  `<bus>` 里 = 孤儿孔）⇒ 落在那几列的脚不能直上轨，要斜拉到隔壁段（如 `38J→39Z`）；也能解释
  「`56Z`/`63Z` 这种孔根本不存在」✗。
- `pixel-main1node-breadboard.fzz` **只能就地改**（`swap_006tssop_main1node.py`）—— 上面有用户手改的
  `J1/J2/J3/LINK2` 摆位 ＋ `W_CABLE`（3P 线元件的 6 个锚点位置是死的 ⇒ J3/N_J1 的位置不能动）。
- **改「折线接头」那个折点：两根线两头都要挪**（`A.connector1` ＋ `B.connector0`）。只挪一头 ⇒
  图上留一段悬空头（Fritzing 画成虚线＝没插孔），用户一眼就看出「都没插入孔中」✗
  （2026-12-25 踩过：`Wire200000040.connector1` 挪了、`Wire200000041.connector0` 没挪 ⇒ 7.6 mm 断口）。
  自检：把每条 `breadboardWire↔breadboardWire` 的 `<connect>` 两头坐标相减，>0.2 就是错的。
