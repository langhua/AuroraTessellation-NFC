# -*- coding: utf-8 -*-
r"""chain_audit_selftest：`bench_decode.py --proto chain --audit`（「四判」）的单元自测 ✓

钉三件事（零第三方依赖、不用任何 .sr ✓）：
  ① **常量镜像**：`bench_decode.py` 里那份 `RV_*` / `MISS_HOLD` / 50 ms·8 ms 超时 / 档位门限
     **逐条等于固件里的数字**（`chain.h` / `master_uart.c` / `node_boot.c`）
     ⇒ 改固件没改这边（或反过来）当场红 ✗（仓规 §15：一个物理量只许一处定义 ＋ 机器守）
  ② **反向应答拆得对**：正例（对齐好的 173）／**旧固件的「标记+bit7 粘住」**（抓包 13：节点 173 → 主控 90）
  ③ **READV 间隔只认同一轮内相邻**：短 = 没人答、长 = 节点答了；轮边界（idx 回绕）不算
  ④ 端到端：一包合成抓包（READV ＋ 应答）⇒ `report_chain_audit()` 给 exit 0 / 1 对得上

用法：py -X utf8 tests\chain_audit_selftest.py
"""
import contextlib
import importlib.util
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIX = os.path.dirname(HERE)
SRC = os.path.join(PIX, "chain-iap") if False else os.path.join(PIX, "firmware", "chain-iap", "src")

spec = importlib.util.spec_from_file_location("bench_decode", os.path.join(PIX, "bench_decode.py"))
bd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bd)

ok = True


def chk(name, cond, extra=""):
    global ok
    print("  %s %s %s" % ("✓" if cond else "✗", name, extra))
    if not cond:
        ok = False


def _read(name):
    with io.open(os.path.join(SRC, name), encoding="utf-8") as f:
        return f.read()


def _define(text, name):
    m = re.search(r"#define\s+%s\s+\(?(\d+)u?\)?" % name, text)
    return float(m.group(1)) if m else None


print("== ① 常量镜像（bench_decode ⇄ 固件）==")
chain_h = _read("chain.h")
master_c = _read("master_uart.c")
node_c = _read("node_boot.c")

for nm in ("RV_MARK_US", "RV_LOW0_US", "RV_LOW1_US", "RV_GAP_US", "RV_DELAY_US",
           "RV_TOTAL_US", "RV_T_MARK_MIN", "RV_T_ONE_MIN"):
    fw = _define(chain_h, nm)
    chk("chain.h %-13s = %.0f µs" % (nm, fw), fw is not None and fw == getattr(bd, nm),
        "(bench_decode %.0f)" % getattr(bd, nm))

m = re.search(r"#define\s+RV_QUIET_US\s+\(\s*RV_TOTAL_US\s*\+\s*(\d+)u?\s*\)", chain_h)
extra = float(m.group(1)) if m else None
chk("chain.h RV_QUIET_US = RV_TOTAL_US + %s" % (extra,),
    extra is not None and bd.RV_TOTAL_US + extra == bd.RV_QUIET_US, "(= %.0f)" % bd.RV_QUIET_US)

chk("master_uart.c MISS_HOLD == %g" % bd.MISS_HOLD,
    _define(master_c, "MISS_HOLD") == bd.MISS_HOLD)

body = master_c[master_c.index("static uint8_t read_value"):master_c.index("quiet_short:")]
waits = [float(x) for x in re.findall(r"get_pulse\((\d+)u", body)]
chk("read_value(): 等标记 %g µs ／ 等位 %g µs" % (bd.READV_MARK_WAIT_US, bd.READV_BIT_WAIT_US),
    len(waits) >= 2 and waits[0] == bd.READV_MARK_WAIT_US and waits[1] == bd.READV_BIT_WAIT_US,
    str(waits))

band_body = node_c[node_c.index("static void led_band_show"):node_c.index("static void led_band_show") + 1200]
edges = tuple(int(x) for x in re.findall(r"v\s*<\s*(\d+)u", band_body))
chk("node_boot.c 档位门限 == %s" % (bd.BAND_EDGES,), edges == bd.BAND_EDGES, str(edges))

short_est = bd.READV_MARK_WAIT_US / 1e3 + 5.0
long_est = bd.RV_QUIET_US / 1e3
chk("AUDIT_GAP_ANSWER_MS 落在两者之间", short_est < bd.AUDIT_GAP_ANSWER_MS < long_est,
    "%.1f < %.1f < %.1f" % (short_est, bd.AUDIT_GAP_ANSWER_MS, long_est))

print("\n== ② 反向应答拆得对 ==")


def edges_of(pulses):
    """`[(t_fall_s, 宽µs)]`（低脉冲）⇒ 电平边沿表（一开始是高 ✓）"""
    out = [(0.0, 1)]
    for t, w in pulses:
        out.append((t, 0))
        out.append((t + w * 1e-6, 1))
    return out


def answer(t0, bits, mark_us=None):
    """摆一次反向应答：标记 → 空档 2 ms → 8 位（'0' 0.5 ms ／ '1' 1.5 ms）⇒ 低脉冲列表"""
    if mark_us is None:
        mark_us = bd.RV_MARK_US
    ps = []
    t = t0
    ps.append((t, mark_us))
    t += mark_us * 1e-6 + bd.RV_GAP_US * 1e-6
    for b in bits:
        w = bd.RV_LOW1_US if b else bd.RV_LOW0_US
        ps.append((t, w))
        t += w * 1e-6 + bd.RV_GAP_US * 1e-6
    return ps


BITS173 = [int(c) for c in "10101101"]
ans = bd.decode_reverse_answers(edges_of(answer(0.001, BITS173)))
chk("对齐好的 173 → 节点 173 ／ 主控 173", len(ans) == 1 and ans[0]["value_node"] == 173
    and ans[0]["value_master"] == 173 and not ans[0]["glued"], str(ans)[:120])
chk("173 的档位 = 橙（< 179）", bd.band_of_value(173) == "橙", bd.band_of_value(173))
chk("90 的档位 = 黄（< 128）", bd.band_of_value(90) == "黄", bd.band_of_value(90))
chk("8 位、间隔 ≈ 2 ms", ans[0]["nbits"] == 8 and all(abs(g - 2000) < 5 for g in ans[0]["gaps"]))

# ★ 旧固件的位对齐 bug（抓包 13）：标记与 bit7 粘住 ⇒ 4.5 ms 的标记 ＋ 只剩 7 位
glued = bd.decode_reverse_answers(edges_of(answer(0.001, BITS173[1:], mark_us=4506.0)))
chk("粘住的旧固件：节点 173 → 主控 90、glued=True",
    len(glued) == 1 and glued[0]["glued"] and glued[0]["value_node"] == 173
    and glued[0]["value_master"] == 90, str(glued)[:160])

# 超长低（上电前 / 没驱动）不是应答；28 µs 的起始位也不算
chk("超长低 0.2 s ⇒ 0 次应答",
    bd.decode_reverse_answers(edges_of([(0.0, 200000.0)])) == [])
noise = [(0.0, 26.0), (0.0001, 4.0), (0.0002, 16.0)]
chk("普通帧脉冲 ⇒ 0 次应答", bd.decode_reverse_answers(edges_of(noise)) == [])

print("\n== ③ READV 间隔只认同一轮内相邻 ==")
fr = [(0.000, 0x05, [0]), (0.0566, 0x05, [1]), (0.1780, 0x05, [2]),
      (0.3402, 0x05, [0]),                      # ★ 轮边界：idx 回绕（2 → 0）⇒ 不算
      (0.3968, 0x05, [1])]
short, long_ = bd.readv_gaps(fr)
chk("短 2 个（56.6）= 没人答", len(short) == 2 and all(abs(g - 56.6) < 0.1 for g in short), str(short))
chk("长 1 个（121.4）= 节点答了", len(long_) == 1 and abs(long_[0] - 121.4) < 0.1, str(long_))
chk("轮边界（162.2）不算", len(short) + len(long_) == 3)

print("\n== ④ 端到端：合成一包 ⇒ 四判 ==")


def crc8_of(cmd, payload):
    c = bd._crc8(bd._crc8(0, cmd), len(payload))
    for b in payload:
        c = bd._crc8(c, b)
    return c


def frame_pulses(t0, cmd, payload):
    """一帧 `AA 55 CMD LEN 载荷 CRC8` ⇒ 低脉冲列表（起始 26 µs ／ '0' 4 ／ '1' 16，位周期 30 µs）"""
    bs = [0xAA, 0x55, cmd, len(payload)] + list(payload) + [crc8_of(cmd, payload)]
    ps = []
    t = t0
    for b in bs:
        bits = [1] + [(b >> i) & 1 for i in range(7, -1, -1)]     # 起始位 ＋ 8 位（MSB 先出）
        for k, bit in enumerate(bits):
            w = 26.0 if k == 0 else (16.0 if bit else 4.0)
            ps.append((t, w))
            t += 30e-6
    return ps, t


p1, t = frame_pulses(0.010, 0x05, [0])                 # READV(0)
ans_ps = answer(t + 0.002, BITS173)                    # 被点名的那块答 173
p2, _ = frame_pulses(t + 0.002 + 0.121, 0x05, [1])     # 121 ms 后 READV(1)（= 有答的间隔 ✓）
edges = edges_of(p1 + ans_ps + p2)

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = bd.report_chain_audit(edges, 0.0, expect=173)
out = buf.getvalue()
chk("--expect 173 ⇒ exit 0", rc == 0, "rc=%s" % rc)
chk("① 认出 2 个 READV、坏帧 0", "READV 2" in out and "坏帧 0" in out, "")
chk("② 节点值 173 ／ 档 橙", "节点值 173" in out and "橙" in out)
chk("④ 同值 ＋ 期望 一致", "节点 raw == 主控解出（1/1 次）" in out and "= 173 ↔ 节点值 173" in out)
chk("结论 = 四判全过", "✓ 四判全过" in out)

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc2 = bd.report_chain_audit(edges, 0.0, expect=175)
chk("--expect 175（屏/CDC 对不上）⇒ exit 1", rc2 == 1 and "✗" in buf.getvalue())

print("\n== ⑤ 链路脉宽一档（`link.c` 的三档 ／ 门限）自洽 ＋ 解码器兜底门限 ==")

link_c = _read("link.c")
W = {nm: _define(link_c, nm) for nm in
     ("W_START", "W_ZERO", "W_ONE", "W_BIT", "W_START_GAP",
      "T_START_MIN", "RX_T_ONE_FLOOR", "RX_T_START_FLOOR")}
chk("link.c 三档 = %g / %g / %g µs、位周期 %g µs" %
    (W["W_START"], W["W_ZERO"], W["W_ONE"], W["W_BIT"]),
    all(v is not None for v in W.values()) and W["W_BIT"] > W["W_ONE"] > W["W_ZERO"])

# `rx_byte()` 里那两个「由起始位反推」的偏移（两处赋值必须一样 ✓）
o_one = sorted(set(int(m) for s in link_c.splitlines() if "t_one =" in s
                   for m in re.findall(r"w_start\s*-\s*(\d+)u", s)))
o_start = sorted(set(int(m) for s in link_c.splitlines() if "t_start =" in s
                     for m in re.findall(r"w_start\s*-\s*(\d+)u", s)))
exp_one = W["W_START"] - (W["W_ZERO"] + W["W_ONE"]) / 2.0
exp_start = (W["W_START"] - W["W_ONE"]) / 2.0
chk("rx_byte 偏移 = w_start − %s ／ w_start − %s（应为 %.0f ／ %.0f）"
    % (o_one, o_start, exp_one, exp_start),
    o_one == [int(exp_one)] and o_start == [int(exp_start)])

# 收端量到的宽度 = 名义 + K（K = 线上开销 ~2.5 ＋ 收端延迟 ~1.5⇒ 3…6 µs）；
# 起始位还可能被 `bg_sample()` 截短 1…1.5 µs ⇒ 三个门限必须始终落在正确的那一侧 ✓
bad = []
for i in range(13):
    K = 3.0 + 0.25 * i
    for trunc in (0.0, 1.0, 1.5):
        ws = W["W_START"] + K - trunc
        w0, w1 = W["W_ZERO"] + K, W["W_ONE"] + K
        t_one = max(ws - o_one[0], W["RX_T_ONE_FLOOR"])
        t_start = max(ws - o_start[0], W["RX_T_START_FLOOR"])
        if not (w0 + 0.75 < t_one < w1 - 0.75):
            bad.append(("t_one", K, trunc, t_one, w0, w1))
        if not (w1 + 0.75 < t_start < ws - 0.75):
            bad.append(("t_start", K, trunc, t_start, w1, ws))
        if not (w1 + 0.75 < W["T_START_MIN"] < ws - 0.75):
            bad.append(("T_START_MIN", K, trunc, W["T_START_MIN"], w1, ws))
chk("三个门限在 K 3…6 µs、起始位截短 0…1.5 µs 下都留 ≥0.75 µs 余量", not bad, str(bad[:3]))


def wire_pulses(t0, b):
    """按线上实测的开销（低 +2.5 ／ 位周期 +7.5 ／ 起始位后高 +8）摆一个字节的低脉冲 ✓"""
    ps = [(t0, W["W_START"] + 2.5)]
    t = t0 + (W["W_START"] + W["W_START_GAP"] + 6.0) * 1e-6
    for i in range(7, -1, -1):
        ps.append((t, (W["W_ONE"] if (b >> i) & 1 else W["W_ZERO"]) + 2.5))
        t += (W["W_BIT"] + 7.5) * 1e-6
    ps.append((t, W["W_START"] + 2.5))       # 下一字节的起始位（凑够 10 个脉冲）
    return ps


bad2 = []
for b in (0xAA, 0x55, 0x00, 0xFF, 0x3C):
    out, _w, th = bd.decode_chain_edges(edges_of(wire_pulses(0.001, b)))
    if [v for _t, v in out] != [b]:
        bad2.append((hex(b), out, th))
chk("新档脉宽经解码器兜底门限（< 30 个脉冲）仍解得出字节", not bad2, str(bad2)[:160])

print("\n⇒ %s" % ("✓ 全过" if ok else "✗ 有不过"))
sys.exit(0 if ok else 1)
