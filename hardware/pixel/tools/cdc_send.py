"""cdc_send.py —— 电脑**当「假 U1」**：通过 USB-CDC 给 U2 灌一帧 8×8 读数

用法：
    py -X utf8 tools\\cdc_send.py                   # 默认发一帧「从左到右渐亮」的图
    py -X utf8 tools\\cdc_send.py --pattern dot     # 只有右下角亮
    py -X utf8 tools\\cdc_send.py --pattern rand --n 5 --interval 1
    py -X utf8 tools\\cdc_send.py COM14             # 指定串口

★ 帧格式 ＝ U1 ↔ U2 那份（和链上同一套，`firmware/main-mcu/src/pixlink.c` 解析）：
      [0xAA][0x55][0x40][0x40][64 字节读数][CRC8]
      CMD = 0x40（读数），LEN = 0x40 = 64，读数行优先 8×8、一字节一格（0…255）
      CRC8 = poly 0x07 / 初值 0，覆盖 CMD、LEN、payload
★ ★ 2026-12-22 加**年龄帧**（U1 每轮紧跟读数帧发的那条）：
      [0xAA][0x55][0x41][0x20][32 字节][CRC8]
      CMD = 0x41，LEN = 0x20 = 32 ⇒ 64 格 × 4 bit（**低 4 位 = 偶数格、高 4 位 = 奇数格**）
      值：0 = 本轮刚答｜1…8 = 没答、还在保持上一次｜15 = 开机到现在一次都没答过
      ⇒ 屏上：新鲜的按档位色｜旧的压暗一半｜没答过的画深灰
      用 `--age fresh|stale|never|mixed` 让「假 U1」也发这一条（缺省 `skip` = 不发）
★ U1 还没换新固件时，就是靠这个脚本验「真数据上屏」：发完看 U2 的屏 / `cdc_read.py`
"""
import argparse
import random
import sys
import time

try:
    import serial
    from serial.tools import list_ports
except ImportError:                                                   # pragma: no cover
    sys.exit("✗ 没有 pyserial：py -m pip install pyserial")

VID, PID = 0x1A86, 0x8021
CELLS = 64
CMD_READINGS = 0x40
CMD_AGE = 0x41
AGE_BYTES = 32


def crc8(data, crc=0):
    for d in data:
        crc ^= d
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def build_frame(values):
    body = bytes([CMD_READINGS, CELLS]) + bytes(values)
    return bytes([0xAA, 0x55]) + body + bytes([crc8(body)])


def age_pattern(name):
    """64 个 nibble（0…15）—— 对应 CMD 0x41 的年龄帧"""
    if name == "fresh":
        return [0] * CELLS
    if name == "stale":
        return [2] * CELLS
    if name == "never":
        return [15] * CELLS
    if name == "mixed":                                  # 每两行一档：0 / 2 / 8 / 15
        return [[0, 2, 8, 15][r // 2] for r in range(8) for _ in range(8)]
    return None


def build_age_frame(vals):
    out = bytearray(AGE_BYTES)
    for i in range(CELLS):
        v = vals[i] & 0x0F
        if i & 1:
            out[i >> 1] |= v << 4
        else:
            out[i >> 1] |= v
    body = bytes([CMD_AGE, AGE_BYTES]) + bytes(out)
    return bytes([0xAA, 0x55]) + body + bytes([crc8(body)])


def pattern(name, arg):
    if name == "grad":                                   # 从左到右 0 → 255
        return [min(255, c * 36) for _ in range(8) for c in range(8)]
    if name == "ramp":                                   # 0,4,8,…,252 顺排
        return [min(255, i * 4) for i in range(CELLS)]
    if name == "dot":                                    # 只有一格亮
        v = [0] * CELLS
        v[arg if 0 <= arg < CELLS else 63] = 255
        return v
    if name == "rand":
        return [random.randrange(256) for _ in range(CELLS)]
    if name == "zero":
        return [0] * CELLS
    return [arg] * CELLS                                 # value


def find_port():
    for p in list_ports.comports():
        if p.vid == VID and p.pid == PID:
            return p.device
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port", nargs="?", help="串口名（缺省：按 VID/PID 自动找）")
    ap.add_argument("--pattern", default="grad",
                    choices=["grad", "ramp", "dot", "rand", "zero", "value"])
    ap.add_argument("--arg", type=int, default=0, help="value 的数值 / dot 的格号(0…63)")
    ap.add_argument("--n", type=int, default=1, help="发几帧（默认 1）")
    ap.add_argument("--interval", type=float, default=1.0, help="两帧间隔秒（默认 1.0）")
    ap.add_argument("--age", default="skip", choices=["skip", "fresh", "stale", "never", "mixed"],
                    help="读数年龄帧 0x41（skip = 不发）")
    a = ap.parse_args()

    port = a.port or find_port()
    if not port:
        sys.exit("✗ 找不到 %04x:%04x 的串口（`cdc_read.py --ports` 看看）" % (VID, PID))

    with serial.Serial(port, 115200, timeout=1.0) as s:
        for i in range(a.n):
            v = pattern(a.pattern, a.arg)
            f = build_frame(v)
            s.write(f)
            s.flush()
            print("%s 第 %d 帧 %d B  pattern=%s  前 16 个数: %s"
                  % (port, i + 1, len(f), a.pattern, v[:16]))
            av = age_pattern(a.age)
            if av is not None:
                fa = build_age_frame(av)
                s.write(fa)
                s.flush()
                print("    ＋ 年龄帧 %d B  age=%s（前 16 格: %s）" % (len(fa), a.age, av[:16]))
            if i + 1 < a.n:
                time.sleep(a.interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
