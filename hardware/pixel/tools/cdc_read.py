"""cdc_read.py —— 读主板主控 U2（CH32V203）的 USB-CDC 上报：**64 字节/帧 = 8×8 读数**

用法：
    py -X utf8 tools\\cdc_read.py                  # 自动找（VID 0x1a86 / PID 0x8021）
    py -X utf8 tools\\cdc_read.py COM7             # 指定串口
    py -X utf8 tools\\cdc_read.py --n 5            # 只收 5 帧就退（默认一直收）
    py -X utf8 tools\\cdc_read.py --cell 0 --n 40  # ★ 只看 0 格：一行一帧 ＋ 末尾统计（40 帧 ≈ 20 s）
    py -X utf8 tools\\cdc_read.py --ports          # 只列串口

★ 依赖 `pyserial`（`py -m pip install pyserial`；本机 3.5 已在 ✓）。
★ 帧格式（这一版 = 假数据）：行优先 8×8，一字节一格，值 = 档位 × 51（0/51/102/153/204/255）。
  真读数（U1 那条链回来之后）会换成 0…255 的实测值，**帧长仍然是 64**。
"""
import argparse
import sys
import time

try:
    import serial
    from serial.tools import list_ports
except ImportError:                                                   # pragma: no cover
    sys.exit("✗ 没有 pyserial：py -m pip install pyserial")


VID, PID = 0x1A86, 0x8021
FRAME = 64


def find_port():
    for p in list_ports.comports():
        if p.vid == VID and p.pid == PID:
            return p.device
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port", nargs="?", help="串口名（缺省：按 VID/PID 自动找）")
    ap.add_argument("--n", type=int, default=0, help="收这么多帧就退（0 = 一直收）")
    ap.add_argument("--cell", type=int, default=-1,
                    help="只看第 N 格（0…63）：一行一帧 ＋ 末尾统计（默认 -1 = 打整张 8×8）")
    ap.add_argument("--ports", action="store_true", help="只列串口")
    a = ap.parse_args()
    if a.cell >= FRAME:
        sys.exit("✗ --cell 只能在 0…%d" % (FRAME - 1))

    if a.ports:
        for p in list_ports.comports():
            print("%-8s %04x:%04x  %s" % (p.device, p.vid or 0, p.pid or 0, p.description))
        return 0

    port = a.port or find_port()
    if not port:
        sys.exit("✗ 找不到 %04x:%04x 的串口 —— 板子上电了吗？烧的是带 USB-CDC 的固件吗？"
                 "（`--ports` 看看都有谁）" % (VID, PID))
    print("打开 %s（%d 字节/帧，Ctrl-C 退）" % (port, FRAME))

    trace = []
    try:
        with serial.Serial(port, 115200, timeout=1.0) as s:
            buf = b""
            t0 = time.time()
            got = 0
            while True:
                buf += s.read(FRAME - len(buf))
                if len(buf) < FRAME:
                    continue
                f, buf = buf[:FRAME], buf[FRAME:]
                got += 1
                if a.cell >= 0:
                    v = f[a.cell]
                    trace.append(v)
                    print("t=%6.2f  %3d" % (time.time() - t0, v))
                else:
                    print("--- #%d  t=%.2f s" % (got, time.time() - t0))
                    for r in range(8):
                        print("   " + " ".join("%3d" % b for b in f[r * 8:(r + 1) * 8]))
                if a.n and got >= a.n:
                    break
    except KeyboardInterrupt:
        pass
    if trace:
        n = len(trace)
        print("\n%d 帧（%.1f s）：min=%d  max=%d  均值=%.0f  | 0 值 %d 帧 · 非 0 %d 帧" % (
            n, n * 0.5, min(trace), max(trace), sum(trace) / float(n),
            sum(1 for v in trace if v == 0), sum(1 for v in trace if v != 0)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
