#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bench_decode.py —— 把逻辑分析仪解出的 WS2812 帧变成「带时间戳的 12-bit 读数」

为什么要它 ✓
  本板 UART 没有引到可探的地方 ✗（见 `firmware/min-bringup/README.md` §7），
  但 **LED 数据线（PC6）** 是现成的数字出口 => 固件把读数塞进 WS2812 帧里，
  逻辑分析仪解出来，本脚本再把它还原成 mV。

固件协议（2026-11-26 ✓，见 `src/main.c` 的 `emit()`）
  正常固件每次刷新发 4 帧（**不锁存**，灯只显示最后一帧）：
    T0: R=0xA5  G=exc>>4        B=((exc&0xF)<<4) | (band<<1) | hot
    T1: R=0xA6  G=base>>4       B=((base&0xF)<<4)
    T2: R=0xA7  G=raw>>4        B=((raw&0xF)<<4)
    DISP: 实际显示颜色
  => 三帧合起来是**精确的 12-bit 码**（1 码 ≈ 1.22 mV），不是 16 mV 量化值 ✓
  台架数据流版（`stream.c`）每次采样发 2 帧：
    T0: R=0x5A  G=code>>4       B=((code&0xF)<<4)
    DISP: 暗蓝 (0,0,8)

输入（**三种都吃** ✓ 自动识别，`--raw` 可强制）
  ⓪ **`.sr` 会话文件**（★ 首选 ✓ 2026-12-08 加）：PulseView / DSView 抓完 `File → Save As` 一步即可，
     不用碰"导出"对话框、不用挂协议解码器 ✓
     · `.sr` = zip：`version`（"2"）、`metadata`（INI：采样率 / 通道数）、`logic-1-1`（分块样点）
     · 载荷口径：**每样点 `unitsize = ceil(通道数/8)` 字节**，该字节 bit0 = 该组里最小的通道
       ⇒ 24 MS/s × 2.08 s × 8ch ≈ **50 MB** ✓（导 CSV 要 ~900 MB ✗）
     · 实测 50 M 样点约 **1 s** 解完；8 MS/s × 2 s（16 M）**0.6 s** ✓
  ① **解码后的 RGB 帧**（PulseView / DSView 里挂 `ws2812` 协议解码器再导出）
     需要表头；列名不区分大小写：
       · 时间：`time` / `Time [s]` / `timestamp` / `t`
       · 颜色：`r,g,b` 三列；或一列 `rgb` / `value`（`0xRRGGBB`、`#RRGGBB`、十进制）
  ② **原始电平采样**（不装协议解码器也能用 ✓）
     表头：时间列（同 ①）＋ 电平列（`ch0` / `d0` / `logic` / `level` / `value` / `data`）
     值可以是 `0`/`1`，也可以是电压（`0.02`/`3.28`）⇒ 用 (min+max)/2 自动定阈值 ✓

  ①② 两种都由本脚本**自己解 WS2812 位流**：高电平 ≥ 0.6 µs 记 1、否则记 0；低电平 > 280 µs = 复位；
  每 24 位一帧，线上顺序 **G→R→B** ✓

  ★ 为什么要"自己解"：各家软件的解码器导出格式各不相同 ✗，而"原始数据"是**所有**逻辑分析仪
    都能给的 ✓ ⇒ 换设备（2026-11-29 nanoDLA、2026-12-08 PulseView+fx2lafw）都不用改脚本 ✓

用法
  py -3.13 bench_decode.py capture.sr              # ★ PulseView「另存为」的会话文件（首选 ✓）
  py -3.13 bench_decode.py capture.sr --channel 1  # .sr 里用 D1 那一路
  py -3.13 bench_decode.py capture.csv
  py -3.13 bench_decode.py capture.csv --out decoded.csv
  py -3.13 bench_decode.py capture.csv --raw             # 强制按原始电平解
  py -3.13 bench_decode.py capture.csv --thresh-us 0.55  # 位阈值微调
  py -3.13 bench_decode.py capture.csv --swap-rg         # 解码器把 G/R 报反了时用

★★ 另一个协议（2026-12-16 加）：**链上 IAP 的 DATA 线**（`firmware/chain-iap`，宽度编码 ≈44 kbit/s 载荷）
  py -3.13 bench_decode.py cap.sr --proto chain          # 夹节点 PC1 或 PD2 ✓（2 MS/s 就够）
  解出：`AA 55 CMD LEN 载荷 CRC8`，逐帧打印 BEGIN(len) / DATA(page + 头几个字节) / END(crc16)，
  并把**脉宽分布**报出来（'0' 类 2 µs ｜ '1' 类 5 µs ｜ 起始位 12 µs ⇒ 边沿有没有被拖坏一眼看出 ✓）

★★ **一包抓包的「四判」**（2026-12-21 加 ✓，`--audit`）—— 不用再手工拆脉冲：
  py -3.13 bench_decode.py cap.sr --proto chain --audit [--expect 173]
    ① 主控帧：数量 / 坏帧 / **READV 间隔**（≈41.6 ms = 没人答 ｜ ≈101 ms = 节点答了）
    ② 节点 raw：按节点剧本（标记 3 ms ＋ 空档 2 ms ＋ 8 位）拆反向应答；**认旧固件「标记+bit7 粘住」**
    ③ 主控解出：按 `master_uart.c read_value()` 的门限（`RV_T_MARK_MIN` 2200 / `RV_T_ONE_MIN` 1000 µs）
       与超时（位 8 ms）重放一遍
    ④ 判定：节点 raw == 主控解出？＋ `--expect N`（屏第 0 格 / `cdc_read.py` 看到的数）对得上？
       ⇒ exit 0 全对 / 1 有判不过；顺带把读数翻成**档位名**（暖白/蓝/绿/黄/橙/红，和灯、屏同一套门限）
  ★ 这些数字的唯一出处是固件（`chain.h` / `master_uart.c` / `node_boot.c`），本脚本只是只读镜像；
    `tests/chain_audit_selftest.py` 逐条对（改一边没改另一边就红 ✗）。
"""
from __future__ import annotations

import argparse
import configparser
import csv
import math
import re
import statistics
import sys
import zipfile

MARK_TELEM0 = 0xA5
MARK_TELEM1 = 0xA6
MARK_TELEM2 = 0xA7
MARK_STREAM = 0x5A


def _utf8_stdout() -> None:
    """Windows 控制台默认代码页是 GBK ⇒ 打印 '⇒' / '✓' / 'µs' 会 UnicodeEncodeError。
    改把输出切到 UTF-8（控制台也一起切）✓"""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def code_to_mv(code: int) -> float:
    """与固件 rc_code_to_mv() 同一口径：code * 1251 >> 10（这里用浮点便于统计）"""
    return (code * 1251) >> 10


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _find(cols: list[str], names: tuple[str, ...]) -> int | None:
    norm = [_norm(c) for c in cols]
    for want in names:
        w = _norm(want)
        for i, c in enumerate(norm):
            if c == w:
                return i
    for want in names:
        w = _norm(want)
        for i, c in enumerate(norm):
            if w in c:
                return i
    return None


def _parse_int(v: str) -> int:
    v = v.strip()
    if not v:
        raise ValueError("empty")
    if v.lower().startswith("0x"):
        return int(v, 16)
    if v.startswith("#"):
        return int(v[1:], 16)
    # "R,G,B" 或 "R G B" 出现在一列里
    parts = re.split(r"[,; ]+", v)
    if len(parts) >= 3:
        return (int(parts[0]) << 16) | (int(parts[1]) << 8) | int(parts[2])
    return int(v, 0)


def load_frames(path: str) -> list[tuple[float, int, int, int]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.reader(f, dialect)
        rows = list(reader)

    if not rows:
        raise SystemExit("空文件")

    header = rows[0]
    cols = [_norm(c) for c in header]
    ti = _find(header, ("time", "timestamp", "t"))
    ri = _find(header, ("r", "red"))
    gi = _find(header, ("g", "green"))
    bi = _find(header, ("b", "blue"))
    vi = _find(header, ("rgb", "value", "data", "color"))

    # 有些导出没有表头（第一行就是数据）=> 按 4 列 time,r,g,b 处理
    have_header = (ti is not None and (vi is not None or (ri is not None and gi is not None and bi is not None)))
    data = rows[1:] if have_header else rows
    if not have_header:
        ti, ri, gi, bi, vi = 0, 1, 2, 3, None

    out: list[tuple[float, int, int, int]] = []
    for row in data:
        if not row or len(row) <= max(x for x in (ti, ri, gi, bi, vi) if x is not None):
            continue
        try:
            t = float(str(row[ti]).strip())
            if vi is not None and (ri is None or gi is None or bi is None):
                v = _parse_int(row[vi])
                r, g, b = (v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF
            else:
                r = _parse_int(row[ri])
                g = _parse_int(row[gi])
                b = _parse_int(row[bi])
        except (ValueError, IndexError):
            continue
        out.append((t, r, g, b))
    if not out:
        raise SystemExit("没有解析出任何帧；请检查 CSV 表头/列名（见 --help）")
    return out


def _bits_to_byte(bits) -> int:
    v = 0
    for b in bits:
        v = (v << 1) | b
    return v


def load_raw_edges(path: str) -> list[tuple[float, int]]:
    """读「原始采样」CSV（时间 + 电平），只保留**跳变点** ⇒ 1600 万采样也不占内存 ✓

    两遍流式扫描（第一遍求 min/max 定阈值，第二遍产边沿），全程 O(1) 内存 ✓。

    支持的表头（列名不区分大小写，容忍括号/单位）：
      · 时间：`time` / `Time [s]` / `timestamp` / `t` / `Time(s)` / `采样时间`
      · 电平：`ch0` / `d0` / `logic` / `level` / `value` / `data` / `CH0` / `通道0`
        （值可以是 0/1，也可以是电压 —— 用 (min+max)/2 自动定阈值 ✓）
    无表头时按 `时间, 电平` 两列处理 ✓
    """
    with open(path, "r", encoding="utf-8-sig") as f:
        head = f.readline()
    if not head:
        raise SystemExit("空文件")
    try:
        delim = csv.Sniffer().sniff(head, delimiters=",;\t").delimiter
    except csv.Error:
        delim = ","
    cols = next(csv.reader([head]), [])
    ti = _find(cols, ("time", "timestamp", "t", "采样时间"))
    li = _find(cols, ("ch0", "d0", "logic", "level", "value", "data", "通道0"))
    has_header = ti is not None and li is not None
    if not has_header:
        ti, li = 0, 1
    need = max(ti, li)

    lo = hi = None
    with open(path, "r", encoding="utf-8-sig") as f:
        if has_header:
            f.readline()
        for line in f:
            p = line.split(delim)
            if len(p) <= need:
                continue
            try:
                v = float(p[li])
            except ValueError:
                continue
            if lo is None:
                lo = hi = v
            elif v < lo:
                lo = v
            elif v > hi:
                hi = v

    if lo is None:
        raise SystemExit("没有解析出任何采样；请检查 CSV 列名（见 --help）")
    mid = (lo + hi) / 2.0

    edges: list[tuple[float, int]] = []
    last = None
    with open(path, "r", encoding="utf-8-sig") as f:
        if has_header:
            f.readline()
        for line in f:
            p = line.split(delim)
            if len(p) <= need:
                continue
            try:
                t = float(p[ti])
                v = float(p[li])
            except ValueError:
                continue
            lv = 1 if v > mid else 0
            if lv != last:
                edges.append((t, lv))
                last = lv
    return edges


def _parse_rate(txt: str) -> float:
    t = txt.strip().lower().replace(" ", "")
    m = re.match(r"^([0-9]*\.?[0-9]+)([kmg]?)h?z?$", t)
    if not m:
        try:
            return float(t)
        except ValueError:
            raise SystemExit("看不懂采样率：%r" % txt)
    return float(m.group(1)) * {"": 1.0, "k": 1e3, "m": 1e6, "g": 1e9}[m.group(2)]


def _bit_tab(bit: int) -> bytes:
    """字节 → 该字节第 `bit` 位的取值（0x00/0x01）；给 `bytes.translate` 用（C 速度 ✓）"""
    return bytes.maketrans(bytes(range(256)), bytes([(b >> bit) & 1 for b in range(256)]))


_FLIP = {0: b"\x01", 1: b"\x00"}


def _edges_from_mapped(mapped: bytes, idx0: int, dt: float, prev, edges) -> int:
    """一维 0/1 序列（每字节 1 个样点）→ 跳变沿；返回处理掉的样点数

    ★ 用 `bytes.find` 找**下一个不同的值**（C 速度 ✓）：总扫描量 O(n)，
      迭代次数 = 跳变数（24 M 样点也就 ~80 万次）✓
      ✗ 别用"大整数异或 + 逐位清除" —— 那是 O(跳变 × n)，实测 35 s ✗
    """
    n = len(mapped)
    if n == 0:
        return 0
    cur = mapped[0]
    if cur != prev:
        edges.append((idx0 * dt, cur))
    pos = 0
    ap = edges.append
    find = mapped.find
    flip = _FLIP
    while True:
        nxt = find(flip[cur], pos + 1)
        if nxt < 0:
            break
        cur = mapped[nxt]
        ap(((idx0 + nxt) * dt, cur))
        pos = nxt
    return n


def load_sr_edges(path: str, channel: int = 0):
    """读 sigrok / PulseView 的 `.sr` 会话文件（格式 v2）⇒ (跳变沿, 采样率)

    `.sr` 就是个 zip ✓：

    | 条目 | 内容 |
    |---|---|
    | `version` | 文本 `2` |
    | `metadata` | INI：`samplerate`、`total probes`、`capturefile=logic-1` |
    | `logic-1-1` … `logic-1-N` | **分块**（每块 ≤ 4 MiB）：**8 字节小端样点数** ＋ `样点数 × unitsize` 字节载荷 |

    ★ 载荷口径（别搞错 ✗）：**每个样点占 `unitsize` 字节**（`unitsize = ceil(通道数/8)`），
      该字节的 bit0 是这一组里最小的那个通道 ⇒ 8 通道时 1 样点 = 1 字节，1 通道时也是 1 字节
      （**不是**"1 字节装 8 个样点" ✗ —— 那样会差 8 倍）。
    ⇒ 24 MS/s × 2.08 s × 8ch 的抓包 ~50 MB ✓（导 CSV 要 ~900 MB ✗，PulseView 会卡死 ✗）
    PulseView 里 `File → Save As` 一步就有，不用碰"导出"对话框 ✓

    ★★ 两个坑（2026-12-08 实测踩到 ✗）：
      ① **必须把所有分块按序号拼起来** ✗ 不能只读最大那块 —— 50 M 样点 = 12 块，
         只读一块就只剩 0.17 s，读数会莫名其妙地少 ✗；
      ② **分块头不一定有那 8 字节** ⚠ —— PulseView 0.4.2（用户这版）存出来的 `logic-1-*`
         是**纯样点、没有长度前缀**（整块就是 `n × unitsize` 字节）⇒ 把前 8 个样点当成长度，
         会得到 0xFEFE… = 1.8e19 ⇒ `OverflowError: Python int too large to convert to C ssize_t` ✗。
         ⇒ 判据：`8 + n × unitsize == 块字节数` 才算有头，否则整块都是数据 ✓（两种写法都认 ✓）
    """
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if "version" not in names or "metadata" not in names:
            raise SystemExit("不是 .sr 会话文件（缺 version/metadata）：%s" % path)
        ver = z.read("version").decode("utf-8", "replace").strip()
        if not ver.startswith("2"):
            raise SystemExit("只支持 .sr 格式 v2（这个文件的 version=%r）" % ver)
        cfg = configparser.ConfigParser(strict=False, interpolation=None)
        cfg.read_string(z.read("metadata").decode("utf-8-sig", "replace"))

        dev = None
        for sec in cfg.sections():
            if sec.lower().startswith("device"):
                dev = cfg[sec]
                break
        if dev is None:
            raise SystemExit("metadata 里没有 [device ...] 段")
        keymap = {k.lower(): v for k, v in dev.items()}
        base = keymap.get("capturefile", "logic-1")
        nprobes = int(keymap.get("total probes", "1"))
        rate = _parse_rate(keymap.get("samplerate", "0"))
        if rate <= 0:
            raise SystemExit("metadata 里没有 samplerate")
        if channel >= nprobes:
            raise SystemExit("这个抓包只有 %d 个通道，没有 D%d" % (nprobes, channel))

        cand = [n for n in names if re.fullmatch(re.escape(base) + r"-\d+", n)]
        if not cand:
            raise SystemExit("找不到数据条目（capturefile=%s）" % base)
        chunks = sorted(cand, key=lambda n: int(n.rsplit("-", 1)[1]))

        unitsize = max(1, (nprobes + 7) // 8)
        byte_of_ch = channel // 8
        tab = _bit_tab(channel % 8)
        dt = 1.0 / rate

        edges: list[tuple[float, int]] = []
        prev = None
        idx = 0                     # 全局样点下标
        for name in chunks:
            raw = z.read(name)
            data = raw
            if len(raw) >= 8:       # 有的存法带 8 字节长度前缀，有的不带 ⇒ 用字节数对账 ✓
                n0 = int.from_bytes(raw[:8], "little")
                if n0 and n0 * unitsize + 8 == len(raw):
                    data = raw[8:8 + n0 * unitsize]
            if not data:
                continue
            # 只取我们这个通道所在的那一字节，再翻成 0/1（都是 C 速度 ✓）
            mapped = data[byte_of_ch::unitsize].translate(tab)
            used = _edges_from_mapped(mapped, idx, dt, prev, edges)
            if used:
                prev = mapped[used - 1]
            idx += used

    return edges, rate


def decode_ws2812_edges(edges, thresh_us: float = 0.6, reset_us: float = 280.0):
    """原始电平边沿 → WS2812 帧 `(t_end, r, g, b)`

    位判定：高电平宽度 ≥ `thresh_us` 记 1，否则记 0 ✓
      ★ 本固件**实测**位宽（`ws2812_gpio.c` 的标定注：24 MHz 逐样点统计）：
        `'0'` 高 **0.375 µs**、`'1'` 高 **0.75 µs**、位周期 ≈1.65 µs
        ⇒ 阈值 0.6 µs 落在两者之间 ✓（24 MHz 下是 9 / 14.4 / 18 个样点，余量很大 ✓；
           8 MHz 下是 3 / 4.8 / 6，也够但余量小 ✗ 优先用 24 MHz ✓）
    复位：低电平持续 > `reset_us` ⇒ 丢弃半帧 ✓
    帧格式：WS2812 发送顺序 **G→R→B** ⇒ 前 8 位是 G、接着 8 位是 R、最后 8 位是 B ✓
    """
    frames = []
    bits = []
    rise = None
    low_start = None
    for t, lv in edges:
        if lv:
            if low_start is not None and (t - low_start) * 1e6 > reset_us:
                bits = []                      # 复位 ⇒ 不完整的帧作废 ✓
            low_start = None
            rise = t
        else:
            if rise is not None:
                dur = (t - rise) * 1e6
                bits.append(1 if dur >= thresh_us else 0)
                rise = None
                if len(bits) == 24:
                    frames.append((t, _bits_to_byte(bits[8:16]),
                                   _bits_to_byte(bits[0:8]),
                                   _bits_to_byte(bits[16:24])))
                    bits = []
            low_start = t
    return frames


# ─────────────────────────── 链上 IAP 的单线协议（`firmware/chain-iap`）─────────────
#   宽度编码（`link.c`）：一个低脉冲 = 一个符号 —— 起始位 16 µs ｜ '0' 2 µs ｜ '1' 8 µs
#   （位周期 12 µs ⇒ 载荷 ≈44 kbit/s）；字节 = 起始位 + 8 位（MSB 先出）；
#   帧 = `AA 55 CMD LEN [LEN 载荷] CRC8`
#   ★★ 2026-12-17 实测（`_work/la/iap-1master-1node*.sr`）：线上**实际**脉宽 = 名义 + ~2 µs
#      （发送端 `wait_ticks()` 的固定开销）⇒ 老版本（12/2/5）抓到 13.5…14.5 ｜ 3.0…4.0 ｜ 6.0…8.0
#      —— 三档只差 2 µs ⇒ 收端 ±1 tick 就会判错 ⇒ 已把三档拉宽到 24/2/14（线上 ≈ 26 / 4 / 16 ✓）
#   ★★ 2026-12-26 两端换成 006 后**提速一档**：24/2/14/18 → **16/2/8/12**（线上 ≈ 18.5 / 4.5 / 10.5）
#      ⇒ 载荷 33 → ≈44 kbit/s。**旧抓包（24/2/14 那档）用本脚本照样能解** ✓（门限靠聚类自适应）
#   门限**不写死**，拿抓到的脉宽自己分三簇取中点（见 `chain_thresholds` ✓）
CH_T_START = 14.5       # µs 兜底门限（抓到的脉冲太少、分不出三簇时用）＝ 新档 (10.5+18.5)/2
CH_T_ONE = 7.5          #                                               ＝ 新档 (4.5+10.5)/2
CH_T_START_MAX = 300.0  # µs —— 比起始位（名义 16 ／线上 ~18.5）宽这么多就**不是数据脉冲**
                        #   （抓包 13/14 里就有：上电前 / 没驱动时线一直低 ⇒ 有的低脉冲长到 0.2 s ✗）
                        #   ⇒ 不进聚类、也不当符号（不然三簇门限会被它拉飞，一帧都解不出 ✗）
CH_PULSE_GAP_TOL = 2.5  # 反向应答里「脉冲间隔」允许串到 RV_GAP_US 的几倍（2 ms → ≤5 ms）
CH_CMD_NAME = {0x10: "BEGIN", 0x11: "DATA", 0x12: "END",
               0x01: "ENUM", 0x03: "QUERY", 0x04: "REPORT", 0x05: "READV",
               0x7E: "DIAG4"}      # 0x7E = CH32V006 节点 diag4 版的状态遥测（只在 PD2 上发）
CH_MAX_PAYLOAD = 65     # 页号 1 + 64 字节

# ── 链上「读数回传」（`READV` 反向应答）的判读口径 —— `--audit` 用它 ──────────────
#   ★ 唯一出处 = `firmware/chain-iap/src/chain.h`（RV_*）＋ `master_uart.c`
#     （MISS_HOLD / `read_value()` 的 35 ms、8 ms 超时）＋ `node_boot.c` 的 `led_band_show()`
#     （档位门限）—— 这里只是同一份数字的**只读镜像** ⇒
#     `tests/chain_audit_selftest.py` 会逐条对（改一边没改另一边就红 ✗）。
RV_MARK_US = 3000.0       # chain.h RV_MARK_US     起始标记：低多久
RV_LOW0_US = 500.0        # chain.h RV_LOW0_US     数据位 0：低多久
RV_LOW1_US = 1500.0       # chain.h RV_LOW1_US     数据位 1：低多久
RV_GAP_US = 2000.0        # chain.h RV_GAP_US      脉冲之间至少这么长的高电平
RV_DELAY_US = 2000.0      # chain.h RV_DELAY_US    被点名的：收到后先等这么久再发标记
RV_TOTAL_US = 60000.0     # chain.h RV_TOTAL_US    整个反向窗口（2026-12-21：80 → 60 ms）
RV_QUIET_US = 100000.0    # chain.h RV_QUIET_US    = RV_TOTAL_US + 40000（问完一块要等多久）
RV_T_MARK_MIN = 2200.0    # chain.h RV_T_MARK_MIN  主控：> 这么宽 ⇒ 是起始标记
RV_T_ONE_MIN = 1000.0     # chain.h RV_T_ONE_MIN   主控：> 这么宽 ⇒ 1
RV_MARK_MAX_US = RV_MARK_US + RV_LOW1_US + 2000.0   # 比「标记＋bit7 粘住」（4500）还宽 ⇒ 不是应答（长时间低）
READV_MARK_WAIT_US = 35000.0   # master_uart.c read_value(): get_pulse(35000u, …) 等标记（2026-12-21：50 → 35 ms）
READV_BIT_WAIT_US = 8000.0     #                              get_pulse(8000u, …) 等每一位
MISS_HOLD = 8             # master_uart.c MISS_HOLD（没答时保持上一次读数最多几轮）
# 主控一轮 READV 的间隔（抓包实测）：没人答 ≈ 41.6 ms（35 ms 超时 ＋ 5 ms）｜答了 ≈ 101 ms（RV_QUIET_US）
#   （2026-12-21 提速前：56.6 ／ 121.2 ms）
AUDIT_GAP_ANSWER_MS = 75.0     # 分界取两者中点（41.6 ↔ 101.3）
BAND_EDGES = (26, 41, 77, 128, 179)   # node_boot.c led_band_show() ＝ 屏同一套（500/800/1500/2500/3500 mV）
BAND_NAMES = ("暖白(无场)", "蓝", "绿", "黄", "橙", "红")   # ★ 2026-12-22：整条梯度重排成 暖白→蓝→绿→黄→橙→红（原 蓝/青/绿/橙/红）


def _cluster3(vals, iters=40):
    """一维 3 簇（k-means）⇒ 升序的 3 个中心（'0' / '1' / 起始位）"""
    lo, hi = min(vals), max(vals)
    c = [lo + (hi - lo) * (i + 0.5) / 3.0 for i in range(3)]
    for _ in range(iters):
        g = ([], [], [])
        for v in vals:
            d = (abs(v - c[0]), abs(v - c[1]), abs(v - c[2]))
            k = d.index(min(d))
            g[k].append(v)
        nc = [sum(x) / len(x) if x else c[i] for i, x in enumerate(g)]
        done = max(abs(nc[i] - c[i]) for i in range(3)) < 1e-3
        c = nc
        if done:
            break
    return sorted(c)


def chain_thresholds(widths):
    """⇒ `(中心三簇, t_one, t_start)`—— 门限取在相邻两簇的中点 ✓

    ★ 超长低脉冲（> `CH_T_START_MAX`，= 上电前 / 没驱动时线一直低）**不进聚类** ✗
      —— 抓包 13/14 里就有 0.2 s / 1.4 s 的：混进来会把三簇中心拉飞（t_one 到几十万 µs）⇒ 一帧都解不出
    """
    ws = [w for w in widths if w <= CH_T_START_MAX]
    if len(ws) < 30:
        return None, CH_T_ONE, CH_T_START
    c = _cluster3(ws)
    return c, (c[0] + c[1]) / 2.0, (c[1] + c[2]) / 2.0


def chain_pulses(edges):
    """电平边沿 ⇒ **低脉冲**列表 `[(t_fall, t_rise, 宽度µs)]`（只看低的那段 ✓）"""
    out = []
    fall = None
    for t, lv in edges:
        if lv == 0:
            fall = t
        elif fall is not None:
            out.append((fall, t, (t - fall) * 1e6))
            fall = None
    return out


def decode_chain_edges(edges, t_one=None, t_start=None):
    """⇒ `(bytes[(t, 值)], widths[µs], (t_one, t_start))` —— 自己找起始位（每字节自带 ✓）"""
    widths = [w for _t0, _t1, w in chain_pulses(edges)]
    _c, a1, a2 = chain_thresholds(widths)
    t_one = a1 if t_one is None else t_one
    t_start = a2 if t_start is None else t_start
    syms = []
    for t0, _t1, w in chain_pulses(edges):
        if w > CH_T_START_MAX:                      # 超长低（上电前/没驱动）⇒ 不是符号，跳过 ✓
            syms.append((t0, "gap"))
            continue
        syms.append((t0, None if w >= t_start else (1 if w >= t_one else 0)))
    out = []
    i = 0
    while i < len(syms):
        if syms[i][1] is None:                      # 找到起始位 ⇒ 后面 8 个符号是数据位
            bits = syms[i + 1:i + 9]
            if len(bits) == 8 and all(isinstance(b, int) for _t, b in bits):
                v = 0
                for _t, b in bits:
                    v = (v << 1) | b
                out.append((syms[i][0], v))
                i += 9
                continue
        i += 1                                      # 不是字节头（杂散脉冲）⇒ 往后挪一个符号
    return out, widths, (t_one, t_start)


def _crc8(crc, d):
    crc ^= d
    for _ in range(8):
        crc = ((crc << 1) ^ 0x07) & 0xFF if (crc & 0x80) else (crc << 1) & 0xFF
    return crc


def chain_frames(bs):
    """字节流 ⇒ `([(t, cmd, 载荷)], 坏帧数)`（CRC8 对不上就算坏帧 ✓）"""
    frames, bad = [], 0
    i = 0
    while i + 5 <= len(bs):
        if bs[i][1] != 0xAA or bs[i + 1][1] != 0x55:
            i += 1
            continue
        cmd, ln = bs[i + 2][1], bs[i + 3][1]
        if ln > CH_MAX_PAYLOAD or i + 5 + ln > len(bs):
            i += 1
            continue
        payload = [b for _t, b in bs[i + 4:i + 4 + ln]]
        crc = bs[i + 4 + ln][1]
        calc = _crc8(_crc8(0, cmd), ln)
        for p in payload:
            calc = _crc8(calc, p)
        if calc == crc:
            frames.append((bs[i][0], cmd, payload))
        else:
            bad += 1
        i += 5 + ln
    return frames, bad


def report_chain(edges, rate):
    """把一串跳变沿按链上 IAP 协议解出来并打印（`--proto chain` 的落脚点 ✓）"""
    bs, widths, (t_one, t_start) = decode_chain_edges(edges)
    frames, bad = chain_frames(bs)
    ends = [w for w in widths if w > CH_T_START_MAX]        # 超长低（上电前/没驱动）⇒ 不算数据 ✓
    ws_ = [w for w in widths if w <= CH_T_START_MAX]
    z = [w for w in ws_ if w < t_one]
    o = [w for w in ws_ if t_one <= w < t_start]
    s = [w for w in ws_ if w >= t_start]
    print(f"低脉冲 {len(widths)} 个：(数据 {len(ws_)} ｜ 超长低 {len(ends)}（> {CH_T_START_MAX:g} µs，"
          "上电前/没驱动，不参与解码）)"
          f" ⇒ '0'类 {len(z)} ｜ '1'类 {len(o)} ｜ 起始位类 {len(s)}"
          "（门限 t_one=%.2f / t_start=%.2f µs —— 按抓到的脉宽自己分三簇取中点 ✓）"
          % (t_one, t_start))
    if ws_:
        ws = sorted(ws_)
        print("  脉宽 µs：min %.1f ｜ 中位 %.1f ｜ max %.1f" % (ws[0], ws[len(ws) // 2], ws[-1]))
        if z:
            print("  '0' 类：%.1f … %.1f µs（现行名义 2）" % (min(z), max(z)))
        if o:
            print("  '1' 类：%.1f … %.1f µs（现行名义 8）" % (min(o), max(o)))
        if s:
            print("  起始位：%.1f … %.1f µs（现行名义 16）" % (min(s), max(s)))
        print("  ★ 线上 = 名义 + ~2.5 µs ⇒ 现行固件（16/2/8/12）应量到 ≈ 4.5 / 10.5 / 18.5 µs；"
              "量到 4 / 16 / 26 是上一档（24/2/14/18），4 / 7 / 14 是更老的固件 ✓ 见 README §5.1")
    print(f"字节 {len(bs)} 个 ｜ 帧 {len(frames)} 个（坏帧 {bad}）")
    prev = None
    for t, cmd, pl in frames:
        gap = "" if prev is None else "  (+%.1f ms)" % ((t - prev) * 1e3)
        prev = t
        nm = CH_CMD_NAME.get(cmd, "?0x%02X" % cmd)
        if cmd == 0x10 and len(pl) >= 2:
            info = "len=%d" % (pl[0] | (pl[1] << 8))
        elif cmd == 0x11 and pl:
            info = "page=%d  %s" % (pl[0], " ".join("%02X" % b for b in pl[1:9]))
        elif cmd == 0x12 and len(pl) >= 2:
            info = "crc16=0x%04X" % (pl[0] | (pl[1] << 8))
        else:
            info = " ".join("%02X" % b for b in pl[:8])
        print("  %9.3f ms  %-5s (%d B)  %s%s" % (t * 1e3, nm, len(pl), info, gap))
    return frames, bad


def band_of_value(v: int) -> str:
    """读数 → 档位名（= 节点灯 / 屏 / CDC 同一套门限；`node_boot.c led_band_show()`）"""
    for i, e in enumerate(BAND_EDGES):
        if v < e:
            return BAND_NAMES[i]
    return BAND_NAMES[-1]


def readv_gaps(frames):
    """从帧列表里取 `READV` ⇒ `(短 ms, 长 ms)`，**只算同一轮内相邻**的那对（`idx` 递增）。

    短 ≈41.6 ms = **没人答**（35 ms 等标记超时 ＋ 5 ms）｜长 ≈101 ms = **节点答了**（`RV_QUIET_US` 100 ms ＋ 1）
    （2026-12-21 提速前是 56.6 ／ 121 ms）
    ★ 轮与轮之间（`READV(7) → READV(0)`）夹着 `delay_ms(SCAN_GAP_MS 100)` ＋ 64 字节 UART（≈162 ms）、
      或 `ENUM` ＋ 600 ms（≈762 ms）⇒ **那不是「有答」** ✗ ⇒ 只看 `idx` 递增的那对 ✓
    """
    short, long_ = [], []
    prev = None
    for t, cmd, pl in frames:
        if cmd != 0x05 or not pl:
            continue
        idx = pl[0]
        if prev is not None and idx == prev[1] + 1:
            g = round((t - prev[0]) * 1e3, 1)
            (long_ if g >= AUDIT_GAP_ANSWER_MS else short).append(g)
        prev = (t, idx)
    return short, long_


def _master_read_value(pulses, i_mark):
    """照 `master_uart.c read_value()` 解：标记之后逐位 `> RV_T_ONE_MIN` ⇒ 1，
    下一个脉冲隔了 > `READV_BIT_WAIT_US`（8 ms，= 固件的 `get_pulse(8000u)` 超时）就 break（剩 0）"""
    v = 0
    got = 0
    prev_rise = pulses[i_mark][1]
    j = i_mark + 1
    for bit in range(7, -1, -1):
        if j >= len(pulses):
            break
        if (pulses[j][0] - prev_rise) * 1e6 > READV_BIT_WAIT_US:
            break
        if pulses[j][2] > RV_T_ONE_MIN:
            v |= 1 << bit
        prev_rise = pulses[j][1]
        got += 1
        j += 1
    return v, got


def decode_reverse_answers(edges):
    """找**反向应答**（节点答 `READV`）= `标记(长低) ＋ 8 个数据脉冲` ⇒ list of dict

    ★ 也认**旧固件的位对齐 bug**（`firmware/chain-iap/README.md` §11.10）：标记与 bit7 粘成一个
      脉冲（bit7=0 ⇒ 3.5 ms、bit7=1 ⇒ 4.5 ms），后面只剩 7 位 ⇒ 这时 `glued=True`、
      `value_node` = **节点本来要报**的值（bit7 由标记多出来的那截推）、
      `value_master` = **主控会解出**的值（整串前移一格、最低位超时算 0）✓（抓包 13：173 → 90）
    ★ 两条「别乱吃」的规矩（§：抓包 13 上第一版就撞过）：
      · 标记只认 `RV_T_MARK_MIN … RV_MARK_MAX_US`（2.2…6.5 ms）—— 再宽的**超长低**是上电前/没驱动，
        不是应答 ✗；· 数据脉冲之间隔 > `RV_GAP_US × CH_PULSE_GAP_TOL`（5 ms）⇒ 这次应答已经结束
        （不然会把下一个主控帧的起始位 26 µs 当成「第 8 位」✗）
    """
    pulses = chain_pulses(edges)
    out = []
    i = 0
    while i < len(pulses):
        t0, _t1, w = pulses[i]
        if not (RV_T_MARK_MIN <= w <= RV_MARK_MAX_US):    # 不是长低 / 太长 ⇒ 跳过
            i += 1
            continue
        data = []
        j = i + 1
        prev_rise = pulses[i][1]
        while j < len(pulses) and len(data) < 8 and pulses[j][2] < RV_T_MARK_MIN:
            if (pulses[j][0] - prev_rise) * 1e6 > RV_GAP_US * CH_PULSE_GAP_TOL:
                break                                  # 隔太久 ⇒ 应答到头了
            data.append(pulses[j])
            prev_rise = pulses[j][1]
            j += 1
        glued = len(data) < 8
        bits = []
        if glued:                                 # 旧固件：标记里含 bit7
            bits.append(1 if (w - RV_MARK_US) > RV_T_ONE_MIN else 0)
        for _a, _b, bw in data[:8 - len(bits)]:
            bits.append(1 if bw > RV_T_ONE_MIN else 0)
        while len(bits) < 8:
            bits.append(0)
        v_node = 0
        for b in bits:
            v_node = (v_node << 1) | b
        v_master, got = _master_read_value(pulses, i)
        out.append(dict(t=t0, mark_us=w, glued=glued, nbits=len(data),
                        widths=[d[2] for d in data],
                        gaps=[round((data[k + 1][0] - data[k][1]) * 1e6, 1) for k in range(len(data) - 1)],
                        value_node=v_node, value_master=v_master, master_bits=got))
        i = j
    return out


def report_chain_audit(edges, rate, expect=None):
    """一包抓包的**四判**（`--proto chain --audit`）⇒ exit 0 全对 / 1 有判不过

    ① 主控帧（数量 / 坏帧 / `READV` 间隔 ⇒ 有没有人答）
    ② 节点 raw（按节点剧本 `reverse_readv` 拆，认旧固件「标记+bit7 粘住」）
    ③ 主控解出（按 `master_uart.c read_value()` 的门限与超时）
    ④ 同值 ＋ `--expect`（屏第 0 格 / `cdc_read.py` 看到的那个数）
    """
    bs, _widths, _th = decode_chain_edges(edges)
    frames, bad = chain_frames(bs)
    ok = True

    print("① 主控帧（下行 `AA 55 CMD LEN … CRC8`）")
    by = {}
    for _t, cmd, _pl in frames:
        by[cmd] = by.get(cmd, 0) + 1
    if frames:
        seg = " ｜ ".join("%s %d" % (CH_CMD_NAME.get(c, "0x%02X" % c), n)
                          for c, n in sorted(by.items(), key=lambda kv: (-kv[1], kv[0])))
        print("   帧 %d 个（坏帧 %d，CRC8）：%s" % (len(frames), bad, seg))
    else:
        print("   一帧都没有 —— 夹的是不是 DATA 那条？主控在发的话一定有帧")
        ok = False
    readvs = [t for t, cmd, _pl in frames if cmd == 0x05]
    short, long_ = readv_gaps(frames)
    if short or long_:
        print("   READV 间隔（只看同一轮内相邻的）：短 %d 个（%.1f…%.1f ms = 没人答）"
              "｜长 %d 个（%.1f…%.1f ms = 节点答了）"
              % (len(short), min(short or [0.0]), max(short or [0.0]),
                 len(long_), min(long_ or [0.0]), max(long_ or [0.0])))
    if readvs:
        print("   ⇒ %d 个 READV 里「有答」%d 次（间隔 ≥ %.0f ms）" % (len(readvs), len(long_), AUDIT_GAP_ANSWER_MS))
    elif frames:
        print("   ⚠ 没有 READV 帧（这一包是刷机 BEGIN/DATA/END？）")

    ans = decode_reverse_answers(edges)
    print("② 反向应答（节点侧：标记 %g ms ＋ 空档 %g ms ＋ 8 位，`node_boot.c reverse_readv`）"
          % (RV_MARK_US / 1e3, RV_GAP_US / 1e3))
    if not ans:
        print("   0 次 —— 线上没有 ≥ %g µs 的低脉冲 ⇒ 节点一次都没答（或夹的是 PD2 / 没接上）" % RV_T_MARK_MIN)
    wide = [w for _a, _b, w in chain_pulses(edges) if w > RV_MARK_MAX_US]
    if wide:
        print("   （另有 %d 个 > %.1f ms 的超长低脉冲：上电前 / 没驱动 ⇒ 不当应答 ✓）"
              % (len(wide), RV_MARK_MAX_US / 1e3))
    for a in ans:
        print("   %9.2f ms  标记 %.1f µs ＋ %d 位 [%s]  间隔 %s µs"
              % (a["t"] * 1e3, a["mark_us"], a["nbits"],
                 "/".join("%.0f" % x for x in a["widths"]) or "-",
                 "/".join("%.0f" % g for g in a["gaps"]) or "-"))
        note = ""
        if a["glued"]:
            note = ("  ★ 标记与 bit7 粘住（旧固件位对齐 bug：%.0f µs = %g + %s）"
                    % (a["mark_us"], RV_MARK_US, "1500" if (a["value_node"] >> 7) & 1 else "500"))
        print("             ⇒ 节点值 %d (0b%s) → 档 %s%s"
              % (a["value_node"], format(a["value_node"], "08b"), band_of_value(a["value_node"]), note))

    print("③ 主控侧解出（标记 > %g µs ／ 位 > %g µs ／ 位超时 %g ms，`master_uart.c read_value`）"
          % (RV_T_MARK_MIN, RV_T_ONE_MIN, READV_BIT_WAIT_US / 1e3))
    if not ans:
        print("   —（没有应答可解）")
    for a in ans:
        tail = ("  （只解到 %d 位，其余超时算 0）" % a["master_bits"]) if a["master_bits"] < 8 else ""
        print("   %9.2f ms  ⇒ 值 %d (0b%s) → 档 %s%s"
              % (a["t"] * 1e3, a["value_master"], format(a["value_master"], "08b"),
                 band_of_value(a["value_master"]), tail))

    print("④ 判定")
    if not ans:
        ok = False
        print("   ✗ 节点没答 —— 看灯（`chain-iap/README.md` §11.8：暗蓝 = 听见了但没被点名 ｜ 停在暖白/不闪 = 没听见）")
        print("     ＋ 抓 `D2` = 节点 `PD2`（转发脚）：有转发 = 节点解出帧了，问题在「该不该答」")
    else:
        diff = [a for a in ans if a["value_node"] != a["value_master"]]
        if diff:
            ok = False
            for a in diff:
                if a["glued"]:
                    print("   ✗ 节点 %d → 主控 %d：**标记与 bit7 粘住**的位对齐 bug（`chain-iap/README.md` §11.10）"
                          % (a["value_node"], a["value_master"]))
                else:
                    print("   ✗ 节点 %d → 主控 %d：门限/脉宽不对（对 ② 的位宽 vs 名义 %g/%g µs）"
                          % (a["value_node"], a["value_master"], RV_LOW0_US, RV_LOW1_US))
        else:
            print("   ✓ 节点 raw == 主控解出（%d/%d 次）" % (len(ans), len(ans)))
        if expect is not None:
            vs = sorted({a["value_node"] for a in ans})
            hit = expect in vs
            ok = ok and hit
            print("   %s 期望（屏第 0 格 / `cdc_read.py`）= %d ↔ 节点值 %s（档 %s）"
                  % ("✓" if hit else "✗", expect, "/".join(str(v) for v in vs),
                     "/".join(band_of_value(v) for v in vs)))
        else:
            print("   （没给 `--expect N` ⇒ 屏第 0 格 / `cdc_read.py` 那个数没对进来；加 `--expect` 一起判 ✓）")
    print("⇒ " + ("✓ 四判全过" if ok else "✗ 有判不过（看上面对应那行）"))
    return 0 if ok else 1


def decode(frames, swap_rg: bool):
    """返回 (samples, unknown_frames)
    samples: list of dict(t, code, raw_mv, base_mv, exc_mv, hot, band)
    """
    samples = []
    unknown = 0
    t0 = g0 = b0 = None      # 0xA5 暂存
    base_code = None         # 0xA6 暂存

    for t, r, g, b in frames:
        if swap_rg:
            r, g = g, r

        if r == MARK_TELEM0:
            t0, g0, b0 = t, g, b
            base_code = None
            continue
        if r == MARK_TELEM1:
            if t0 is None:
                unknown += 1
                continue
            base_code = (g << 4) | (b >> 4)
            continue
        if r == MARK_TELEM2:
            if t0 is None or base_code is None:
                unknown += 1
                t0 = g0 = b0 = base_code = None
                continue
            exc_code = (g0 << 4) | (b0 >> 4)
            raw_code = (g << 4) | (b >> 4)
            samples.append(dict(
                t=t0,
                code=exc_code,
                raw_mv=code_to_mv(raw_code),
                base_mv=code_to_mv(base_code),
                exc_mv=code_to_mv(exc_code),
                hot=b0 & 1,
                band=(b0 >> 1) & 0x7,
            ))
            t0 = g0 = b0 = base_code = None
            continue
        if r == MARK_STREAM:
            code = (g << 4) | (b >> 4)
            samples.append(dict(
                t=t,
                code=code,
                raw_mv=code_to_mv(code),
                base_mv=0.0,
                exc_mv=code_to_mv(code),
                hot=-1,          # -1 = stream 帧：没有 hot/band 语义 ✓
                band=-1,
            ))
            t0 = g0 = b0 = base_code = None
            continue

        # 普通显示帧：不参与统计
        t0 = g0 = b0 = base_code = None

    return samples, unknown


def print_marks(frames):
    """逐帧打印标记 ＋ 相邻间隔（`stream` 的相位标记 B1/B2/B3 ⇒ 一次采样拆成四段 ✓）

    标记：`B1` = 周期起点、`B2` = 放完电、`B3` = 充完电、`5A` = ADC 之后（带数据）、`00` = 暗蓝显示帧。
    期望间隔（设计值）：`B1→B2` 2 ms、`B2→B3` 3 ms、`B3→5A` 0.4 ms、`5A→B1` 1 ms ⇒ 合计 6.4 ms。
    """
    names = {0xB1: "B1 周期起点", 0xB2: "B2 放完电", 0xB3: "B3 充完电",
             0x5A: "5A ADC(数据)", 0x00: "00 显示帧"}
    print("　　#     t/s        R   标记            Δ前帧/ms  CODE")
    prev = None
    for i, (t, r, g, b) in enumerate(frames):
        dt = "" if prev is None else "%9.3f" % ((t - prev) * 1e3)
        code = "%4d" % ((g << 4) | (b >> 4)) if r == 0x5A else ""
        print("%5d  %9.6f  %02X  %-14s %s  %s"
              % (i, t, r, names.get(r, "?"), dt, code))
        prev = t
    print()


def pct(vals, p):
    if not vals:
        return float("nan")
    s = sorted(vals)
    k = (len(s) - 1) * (p / 100.0)
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return float(s[lo])
    return s[lo] * (hi - k) + s[hi] * (k - lo)


def stats(samples):
    if not samples:
        return
    t = [s["t"] for s in samples]
    exc = [s["exc_mv"] for s in samples]
    raw = [s["raw_mv"] for s in samples]
    dt = [b - a for a, b in zip(t, t[1:]) if b > a]

    print(f"样本数        : {len(samples)}")
    print(f"时间范围      : {t[0]:.6f} ... {t[-1]:.6f} s（{t[-1] - t[0]:.3f} s）")
    if dt:
        med = statistics.median(dt)
        print(f"采样间隔      : 中位数 {med * 1000:.2f} ms => 约 {1 / med:.1f} Hz"
              f"（min {min(dt) * 1000:.2f} / max {max(dt) * 1000:.2f} ms）")
    print(f"电平/高出零点 mV: min {min(exc):.0f}  p10 {pct(exc, 10):.0f}  "
          f"中位 {pct(exc, 50):.0f}  p90 {pct(exc, 90):.0f}  max {max(exc):.0f}  "
          f"p-p {max(exc) - min(exc):.0f}")
    print(f"原始电平 mV   : min {min(raw):.0f}  中位 {pct(raw, 50):.0f}  max {max(raw):.0f}  "
          f"p-p {max(raw) - min(raw):.0f}")

    hot_vals = [s for s in samples if s["hot"] >= 0]
    if hot_vals:
        print(f"进档样本      : {sum(1 for s in hot_vals if s['hot'])} / {len(hot_vals)}")

        # 档位跳变
        bands = [s["band"] for s in hot_vals if s["hot"]]
        changes = sum(1 for a, b in zip(bands, bands[1:]) if a != b)
        print(f"档位跳变      : {changes} 次（有场样本内）")
    else:
        print("数据流模式    : stream 帧没有 hot/band 语义 —— 直接看原始电平与漂移 ✓")

    # 线性漂移（mV/s）—— 无场时才有意义
    if len(samples) >= 10:
        x0 = statistics.mean(t)
        y0 = statistics.mean(raw)
        den = sum((x - x0) ** 2 for x in t)
        if den > 0:
            slope = sum((x - x0) * (y - y0) for x, y in zip(t, raw)) / den
            print(f"原始电平漂移  : {slope:+.2f} mV/s（{slope * 60:+.1f} mV/min）")


def write_out(path, samples):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time_s", "code", "raw_mv", "base_mv", "exc_mv", "hot", "band"])
        for s in samples:
            w.writerow([f"{s['t']:.6f}", s["code"], s["raw_mv"], s["base_mv"],
                        s["exc_mv"], s["hot"], s["band"]])
    print(f"已写入 {path}")


def _sniff_kind(path: str) -> str:
    """猜输入类型：`sr`（PulseView 会话）／`raw`（原始电平）／`frames`（解码后的 RGB 帧）"""
    if zipfile.is_zipfile(path):
        return "sr"
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        line = f.readline()
    cols = next(csv.reader([line]), [])
    if _find(cols, ("ch0", "d0", "logic", "level", "通道0")) is not None:
        return "raw"
    if _find(cols, ("rgb", "color")) is not None:
        return "frames"
    if (_find(cols, ("r", "red")) is not None
            and _find(cols, ("g", "green")) is not None
            and _find(cols, ("b", "blue")) is not None):
        return "frames"
    return "raw"        # 两列 CSV（时间 + 值）最常见的是原始采样 ✓


def main(argv=None):
    _utf8_stdout()
    ap = argparse.ArgumentParser(
        description="WS2812 遥测帧 → 12-bit 读数",
        epilog="三种输入都吃：(1) PulseView 的 .sr 会话文件（首选 ✓）；"
               "(2) 原始电平采样 CSV；(3) 解码器导出的 RGB 帧 CSV")
    ap.add_argument("src", help=".sr 会话文件 或 CSV（自动识别；--raw 可强制按原始电平解）")
    ap.add_argument("--out", help="把解码后的样本写成 CSV")
    ap.add_argument("--swap-rg", action="store_true",
                    help="解码器把 G/R 报反时用（只对「解码后的帧」输入有效）")
    ap.add_argument("--raw", action="store_true",
                    help="强制按「原始电平采样」解析（DSView/PulseView 的 Logic 导出）")
    ap.add_argument("--thresh-us", type=float, default=0.6,
                    help="原始解码的位阈值（µs），默认 0.6")
    ap.add_argument("--channel", type=int, default=0,
                    help=".sr 里用第几个通道（0 = D0，默认）")
    ap.add_argument("--marks", action="store_true",
                    help="打印每一帧的标记与相邻帧间隔（诊断 `stream` 的相位标记 B1/B2/B3 ✓）")
    ap.add_argument("--proto", choices=("ws2812", "chain"), default="ws2812",
                    help="解哪个协议：ws2812（默认，灯色遥测）｜chain（链上 IAP 的单线宽度编码 "
                         "`firmware/chain-iap` ✓）")
    ap.add_argument("--audit", action="store_true",
                    help="（配 --proto chain）一包抓包**四判**：①主控帧/READV 间隔（有没有人答）"
                         "②节点 raw ③主控解出 ④同值 ＋ 档位（`--expect` 可把屏/CDC 的数对进来）")
    ap.add_argument("--expect", type=int, metavar="N",
                    help="（配 --audit）屏第 0 格 / `cdc_read.py` 看到的那个数 ⇒ 一起判 ✓")
    args = ap.parse_args(argv)
    if (args.audit or args.expect is not None) and args.proto != "chain":
        print("`--audit` / `--expect` 只配 `--proto chain` 用（链上 `READV` 的四判）", file=sys.stderr)
        return 2

    kind = "raw" if args.raw else _sniff_kind(args.src)
    if args.proto == "chain":
        # ★ 链上 IAP 那根 DATA 线（节点 PC1 / PD2）：宽度编码，≈44 kbit/s ⇒ 2 MS/s 就够 ✓
        if kind == "sr":
            edges, rate = load_sr_edges(args.src, channel=args.channel)
            print(f"会话文件      : {rate / 1e6:.3f} MS/s、通道 D{args.channel}、"
                  f"{len(edges)} 个跳变沿")
        else:
            rate = 0.0
            edges = load_raw_edges(args.src)
            print(f"原始采样      : {len(edges)} 个跳变沿")
        frames, _bad = report_chain(edges, rate)
        if args.audit:
            print()
            return report_chain_audit(edges, rate, expect=args.expect)
        if not frames:
            print("没有解出任何帧。检查：\n"
                  "  · 夹的是不是 DATA 那条（节点 `PC1` = `(19,J)` 那条；主控在发的话一定有帧）\n"
                  "  · 采样率 ≥ 1 MS/s（脉宽 4/16/26 µs）\n"
                  "  · 线是不是一直高（= 主控没发帧）或一直低（= 接错/短路）", file=sys.stderr)
            return 1
        return 0
    if kind == "sr":
        edges, rate = load_sr_edges(args.src, channel=args.channel)
        print(f"会话文件      : {rate / 1e6:.3f} MS/s、通道 D{args.channel}、"
              f"{len(edges)} 个跳变沿")
        frames = decode_ws2812_edges(edges, thresh_us=args.thresh_us)
        print(f"解出 WS2812 帧: {len(frames)} 帧")
        if not frames:
            print("没有解出任何帧。检查：\n"
                  "  · 是不是抓到了 `PC6`（`pin23A`）而不是别的脚（`--channel`）\n"
                  "  · 采样率是否 ≥ 8 MS/s（位宽 0.375/0.75 µs，24 MHz 最稳）\n"
                  "  · 试 `--thresh-us 0.5` 或 `--thresh-us 0.7`", file=sys.stderr)
            return 1
    elif kind == "raw":
        edges = load_raw_edges(args.src)
        print(f"原始采样      : {len(edges)} 个跳变沿（按 WS2812 位流自行解码）")
        frames = decode_ws2812_edges(edges, thresh_us=args.thresh_us)
        print(f"解出 WS2812 帧: {len(frames)} 帧")
        if not frames:
            print("没有解出任何帧。检查：\n"
                  "  · 是不是抓到了 `PC6`（`pin23A`）而不是别的脚\n"
                  "  · 采样率是否 ≥ 8 MS/s（位宽 0.375/0.75 µs，24 MHz 最稳）\n"
                  "  · 试 `--thresh-us 0.5` 或 `--thresh-us 0.7`", file=sys.stderr)
            return 1
    else:
        frames = load_frames(args.src)

    samples, unknown = decode(frames, args.swap_rg)
    if args.marks:
        print_marks(frames)
    if unknown:
        print(f"WARN: 有 {unknown} 个 0xA6/0x5A 找不到配对帧（可能有丢帧）", file=sys.stderr)
    if not samples:
        print("没有找到遥测帧。检查：\n"
              "  · 是否烧的是 `min-bringup.hex` 或 `min-bringup-stream.hex`\n"
              "  · 解码器是否按 24 位输出（PulseView ws2812 ✓）\n"
              "  · 是否需要 --swap-rg", file=sys.stderr)
        return 1
    stats(samples)
    if args.out:
        write_out(args.out, samples)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())