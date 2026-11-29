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

输入（两种格式都吃 ✓ 自动识别，`--raw` 可强制）
  ① **解码后的 RGB 帧**（推荐：PulseView / DSView 里挂 `ws2812` 协议解码器再导出）
     需要表头；列名不区分大小写：
       · 时间：`time` / `Time [s]` / `timestamp` / `t`
       · 颜色：`r,g,b` 三列；或一列 `rgb` / `value`（`0xRRGGBB`、`#RRGGBB`、十进制）
  ② **原始电平采样**（不装协议解码器也能用 ✓ 见 §"为什么加这条路"）
     表头：时间列（同 ①）＋ 电平列（`ch0` / `d0` / `logic` / `level` / `value` / `data`）
     值可以是 `0`/`1`，也可以是电压（`0.02`/`3.28`）⇒ 用 (min+max)/2 自动定阈值 ✓
     本脚本**自己解 WS2812 位流**：高电平 ≥ 0.6 µs 记 1、否则记 0；低电平 > 280 µs = 复位；
     每 24 位一帧，线上顺序 **G→R→B** ✓

  ★ 为什么加 ②：2026-11-29 用户换了 nanoDLA，DSView / 各家软件的解码器导出格式各不相同 ✗，
    而"原始电平 CSV"是**所有**逻辑分析仪都能导的 ✓ ⇒ 走 ② 就再也不依赖具体软件 ✓

用法
  py -3.13 bench_decode.py capture.csv
  py -3.13 bench_decode.py capture.csv --out decoded.csv
  py -3.13 bench_decode.py capture.csv --raw             # 强制按原始电平解
  py -3.13 bench_decode.py capture.csv --thresh-us 0.55  # 位阈值微调
  py -3.13 bench_decode.py capture.csv --swap-rg         # 解码器把 G/R 报反了时用
"""
from __future__ import annotations

import argparse
import csv
import math
import re
import statistics
import sys

MARK_TELEM0 = 0xA5
MARK_TELEM1 = 0xA6
MARK_TELEM2 = 0xA7
MARK_STREAM = 0x5A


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


def decode_ws2812_edges(edges, thresh_us: float = 0.6, reset_us: float = 280.0):
    """原始电平边沿 → WS2812 帧 `(t_end, r, g, b)`

    位判定：高电平宽度 ≥ `thresh_us` 记 1，否则记 0 ✓
      （本固件 1 位 = '1' 高 0.83 µs / '0' 高 0.33 µs ⇒ 0.6 µs 正好在中间 ✓）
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
    """看表头猜这是「解码后的 RGB 帧」还是「原始电平采样」"""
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
    ap = argparse.ArgumentParser(
        description="WS2812 遥测帧 → 12-bit 读数",
        epilog="两种输入都吃：(1) 解码器导出的 RGB 帧 CSV；"
               "(2) 原始电平采样 CSV（自行解 WS2812 位流，--raw 强制）")
    ap.add_argument("csv", help="逻辑分析仪导出的 CSV")
    ap.add_argument("--out", help="把解码后的样本写成 CSV")
    ap.add_argument("--swap-rg", action="store_true",
                    help="解码器把 G/R 报反时用（只对「解码后的帧」输入有效）")
    ap.add_argument("--raw", action="store_true",
                    help="强制按「原始电平采样」解析（DSView/PulseView 的 Logic 导出）")
    ap.add_argument("--thresh-us", type=float, default=0.6,
                    help="原始解码的位阈值（µs），默认 0.6")
    args = ap.parse_args(argv)

    kind = "raw" if args.raw else _sniff_kind(args.csv)
    if kind == "raw":
        edges = load_raw_edges(args.csv)
        print(f"原始采样      : {len(edges)} 个跳变沿（按 WS2812 位流自行解码）")
        frames = decode_ws2812_edges(edges, thresh_us=args.thresh_us)
        print(f"解出 WS2812 帧: {len(frames)} 帧")
        if not frames:
            print("没有解出任何帧。检查：\n"
                  "  · 是不是抓到了 `PC6`（`pin20A`）而不是别的脚\n"
                  "  · 采样率是否 ≥ 4 MS/s（位宽 0.33/0.83 µs）\n"
                  "  · 试 `--thresh-us 0.5` 或 `--thresh-us 0.7`", file=sys.stderr)
            return 1
    else:
        frames = load_frames(args.csv)

    samples, unknown = decode(frames, args.swap_rg)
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