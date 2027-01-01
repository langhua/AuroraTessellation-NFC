---
description: 改 pixel 台架固件/脚本时必须遵守的口径（门限三处同步、CH32V006 nibble、时序常数、ENUM、RX 脚、出 Gerber 前加丝印三件套、排针插面包板口径）
applyTo: 'hardware/pixel/**'
---

# pixel 固件 / 脚本口径（2026-12-25 现状）

1. **档位门限三处同步**（改一处就三处一起改，`tests/chain_audit_selftest.py` 会对）：
   - `firmware/chain-iap/src/node_boot.c` → `led_band_show()`（`v` 门限 26 / 41 / 77 / 128 / 179）
   - `firmware/main-mcu/src/main.c` → `BAND[]` + `band_of_val()`
   - `bench_decode.py` → `BAND_EDGES` / `BAND_NAMES`
2. **CH32V006 输出 nibble**（`firmware/chain-iap/src006/regs_v006.h`）：推挽 `0x1`、开漏 `0x5`、
   AF_PP `0x9`、AF_OD `0xD`（只有 MODE=01 一档）；输入 `0x0 / 0x4 / 0x8` 同 003。
   ⚠ 别照 003 抄 `0x3 / 0x6 / 0x2 / 0xB` —— 无效（`0x3` 会被收成 `0x1`，灯照常亮，最容易骗人）。
3. **时序常数**（`firmware/chain-iap/src/chain.h`）：`RV_TOTAL_US 60000` = 节点反向窗口 60 ms
   ⇒ 主控「空位」等待是 `master_uart.c` 的 `t_start + 70000`；**改窗口必须同步改这个等待**，
   否则会出现「隔一帧丢一帧」（`iap-master3node006.sr` 的 0/1/3/5/7）。
   **链上位宽**（`link.c` 的 `W_*`，现档 16/2/8/12/3）改档要**六处同改**：`rx_byte()` 两个偏移
   （`w_start−11`／`w_start−4`）＋ `T_START_MIN` ＋ `RX_T_ONE_FLOOR` / `RX_T_START_FLOOR`
   ＋ `bench_decode.py` 兜底 `CH_T_START`/`CH_T_ONE`；闸门 `tests/chain_audit_selftest.py` ⑤；
   改完**主控 ＋ 3 节点一起重烧**。
4. **ENUM**：`ENUM_EVERY 4`（≈3 s 重发）；节点 `my_index` 只在 ENUM 分支里设置。
5. **RX 脚**：`pick_rx_pin()` **PC1 优先**（PC1 有 ≥8 个边沿就用它）；开机 2 s 没解出帧后的换脚扫描只认「解出过一帧」的脚。
   用了备用脚会**黄闪（脚号+1 下）** —— 报障时先问这个。
6. **节点只在 `payload[0] >= my_index` 时开窗口**（上游格子跳过）；`named==0` 的纯接力窗口里不 `bg_sample`。
7. **产物大小 / 编法**：`chain-iap/build.bat build/chain-node-006.hex build/u1-master.hex`；`main-mcu/build.bat`。
   烧写目标：主控 U1 = **CH32V003**；节点 = **CH32V002/4/5/6/7**；屏 = WCHISPTool / CH32V203 / USB。
8. **每次抓包结论**写进 `hardware/pixel/ch32v006-migration.md` §10.x（文件名 + 数字）。
9. 屏的标题带 `N:xxxxmV` 里 `N` **从 1 起**（和「蓝闪 N+1 下」同口径）；自适应布局按年龄帧里 `age != 15` 的格数。
10. 每颗节点 C1/R1 不同 ⇒ `v = (peak−base)>>4` 绝对值不可横比 ⇒ **电容统一前不做亮度标定**。
11. **出 Gerber 前必须先加「丝印三件套」**（2026-12-29 用户定，缺一样就别导）：正面 花石箓小篆 logo ＋
    背面 版本号（`Silkscreen0LogoTextModuleID`，`v0.1.201`）＋ 背面 14 个重要元件号
    （`U1 U2 L1 LED2 SW1 J1 J2 TP1 TP2 TP3 D3 D4 D5 D9`，框高 1.5 mm、`TP2` 1.0 mm）。
    字号换算（字形高 = 10/13 × 框高）、定位网格、验收清单见 `hardware/pixel/README.md`
    §「出 Gerber 前的固定一步：丝印三件套」。
12. **面包板导线只画「两点直线」**（2027-01-01 用户定 —— 起因：`pixel-breadboard122.fzz` 里那根
    `pin45G → pin37E` 被 `make_bench119.py` 写成 6 段、带「半空拐点」的折线，图上莫名其妙；
    同日用户原话：「为什么会画这种在面包板上无意义的折线？」）：
    - 一条连接 = **一条 wire**：起点孔 → 终点孔，**斜线可以**；**不许**为了避让/好看加中间折点
      （`d.path([...])` / `polywire` 的中间 waypoint 一律不要）。
    - 例外：**板外飞线件**（`SW1` / `LINK1` / `INA1` / `LA0` 这种不插面包板的）的引线可以有折点，
      但每根**最多 1 个拐点**（直出板 → 水平到目标列 → 落孔），**不许**「贴地微调」式的 5 单位小折。
    - 直线会压到元件本体 / 别的导线时：**先把冲突清单列给用户看、问要不要绕** —— 别自己绕。
    - `audit_layout ②③⑥` / `bb_probe ⑤⑥` 的「压本体 / 引线重叠」**按只报告看待**：
      **不要**为了消这些告警去加折线（要消就挪件或问用户）。
    - 已入库的老图（119/120/121/122）里的折线是历史产物；新画的 / 新改的线一律按本条。
13. **板上的排针要能插面包板：同一 2.54 网格 ＋ 同一方向 ＋ 不许同列**（2027-01-01 用户定 ——
    起因：v202 第一版 `TP1..TP4` 沿板 y、`L1` 两脚沿板 x，用户一句「你确定这样画，板子能插在
    面包板上吗？」；**无论怎么转 90° 插，总有一组落进同一列的 5 孔 bus ⇒ 短路**）：
    - **面包板一列 5 孔（A–E / F–J）是一条 bus**（`RSR03MB102` 的 `<bus>` 名就是 `bus<n>A-E`/`bus<n>F-J`）
      ⇒ **同列的任意两针 = 短路**；★ 加大间距没用（还在同一列就还是同一条 bus）。
    - 所有插针的 `Δx`、`Δy` **各自** ≡ 0 (mod 2.54)（斜排可以；**不是**「直线距离是 2.54 的倍数」）。
    - 一块板上有**两组**排针时，两组必须**沿同一个板轴**排（都沿 x 或都沿 y）—— 插的时候让那个轴顺
      面包板长边；两组一横一竖 ⇒ 怎么转都有一组同列 ✗。
    - 排针**塑料压在元件那一面（背面）**焊，才有 2.54 mm 垫高（v202 背面最高件 `SW1` 1.4 mm）；
      焊反 = 板子坐在元件上、针插不到孔里。
    - 焊盘要能配 2.54 排针：`Ø2.0 盘 / Ø1.0 孔`（库件 `NetLabel-Pad` 就是这个规格）。
    - 30 秒校验：① Δx/Δy 全整格；② 沿长轴那个坐标两两不同；③ 两组同轴向。
    - 正文（跨项目）＋ 反例 ＋ 改法：`fritzing-parts-langhua/docs/pcb-rules.md` §8。
