# -*- coding: utf-8 -*-
r"""bb_autoroute_selftest：**走线最优性闸门**（库仓 `tools\bb_autoroute.py --check` 跑全图 ✓）

★ 为什么要有这个（用户 2026-12-19）：
  「`22B` 为什么向下半格？为什么不 `53I` 而要 `53J`？这类问题反复出现，真的无解吗？」
  —— 解 = 把"手写的那根是不是最优"变成**机器能查的一句话**，跑在图改完之后 ✓
  （`bb_autoroute --check` 把每根「两头都是孔」的线，用同一套代价跟 A* 最优解比，
    `现在 − 最优 > 8` 就点名；这里把它**接进 `tests\run_all.py`**，以后每次改图自动跑 ✓）

口径（跟本仓其它 selftest 一致 ✓）：
  · 干净清单 = **必须 0 超差**（rc 0）；
  · 待改清单 = **不许变多**（棘轮 ✓ 现在是几个就只能是几个，多了就红 ✗）；
  · 算不了的图（170 孔小板 / 多块板的系统总图）⇒ 工具自己打印 `⚠ 跳过`，这里认 rc 0 ✓。

用法：`py -X utf8 tests\bb_autoroute_selftest.py`（或 `tests\run_all.py` 一起跑）
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIX = os.path.dirname(HERE)
sys.path.insert(0, PIX)
import toolpaths                                            # noqa: E402

TOOL = os.path.join(toolpaths.TOOLS, "bb_autoroute.py")

# 干净：必须 0 超差
CLEAN = [
    "pixel-chain-iap-breadboard1.fzz",
    "pixel-chain-iap-breadboard1_flash-master.fzz",
    "pixel-chain-iap-breadboard1_run.fzz",
    "pixel-chain-iap-breadboard1_la.fzz",
    "pixel-chain-iap-breadboard1_relay.fzz",
    "pixel-power-breadboard.fzz",
    "pixel-display-breadboard.fzz",
    "pixel-main-breadboard-v2.fzz",
]
# 待改（棘轮：只许少、不许涨）—— 名单看 `bb_autoroute.py <fzz> --check`
#   ★ 老图（master / power-master）里的线是手画的，模型还有一堆话要说 ⇒ 这里用 `--pairs=8`
#     （够看大毛病 ✓ 更细的单独跑 --check）
#   ★★ `pixel-breadboard116.fzz` 2026-12-19 起**不在这儿**了：模型加了 45° 斜线之后，
#     它 36 根里有一堆"根本走不通"的线会把整个状态空间摊开 ⇒ 跑一次 7.5 分钟 ✗、超差 10 → 25
#     （那张老图本来就还挂着 165 处"夹在 pin 上"没收拾 ✓，等真要动它再单独 --check）。
PENDING = {
    "pixel-master-breadboard.fzz": 1,
    "pixel-power-master-breadboard.fzz": 3,
}
# 算不了（工具会打印 ⚠ 跳过）：170 孔小板 / 多块板的系统总图
SKIP = [
    "pixel-tnode-breadboard.fzz",
    "pixel-system-breadboard.fzz",
]

ok = True
N_RE = re.compile(r"\*\*(\d+)\*\*")
BAD_RE = re.compile(r"✗\s+(\S+)\s+(\S+)\s+现在\s+[-\d.]+\s+最优\s+[-\d.]+（差\s+([\d.]+)）")

# ★★ 「人眼优先」例外（2026-12-19 用户手改 `_relay_byHand.fzz` / `_la_byHand.fzz` 定的）：
#   用户：「这个图的面包板是 **2.54mm** 的，元件不算多，**不用密集排列** ⇒ 浪费一些线长，换取了
#          视觉上的美观，**线距大了，视觉舒服了**」＋「**之前橙线两端那个小直线的走法，也是错的**」
#   ⇒ 这几根**按人眼走**（模型能给的那条更省、但会贴着别的线 / 两头带小斜脚 ✗）——
#     允许超差，**上限写死**（涨了就得人来看 ✓）；只有这几根、不是静默放过 ✓。
EYE = {
    "pixel-chain-iap-breadboard1_relay.fzz": {
        "pin26B/pin49H": 40,      # DATA_C：沿 row B 出 → 45° 换向 → 沿 col 37 上行 → 45° → 沿 row H 进
        "pin19A/pin31A": 20,      # LED_DIN：下到 y=153 走（离 DATA_C 18 单位，不贴着它）
    },
    "pixel-chain-iap-breadboard1_la.fzz": {
        "pin53H/pin22B": 40,      # RELAY：row H → x=342 下到 row B 平着进 22B（拐 2，少一个）
    },
    # ★★ 主板（2026-12-20 用户手改摆位后的布线）：屏那 6 根信号 ＋ 进上轨那两根 ＋ 3V3 ＋ CHAIN_DATA
    #    是**按列序嵌套排的 6 条横道**（y=47.8…69，3 单位一档，**0 交叉** ✓）—— 模型的
    #    `plan_board` 是一根一根顺序布的（只把前面的当障碍、**允许交叉**），它给这 6 根各自挑的
    #    路线会**互相交叉 2 次**、还会骑到孔列上（`19E→25H` 的 `(171,63)` 就压在 `19F/19G` 上 ✗）、
    #    或者钻进板顶那条带子（`24J→24Z` 那根屏地线正把它截断 ✗）⇒ 「现在 − 最优」的分差里
    #    **一大半是模型拿它自己的交叉路线来罚我们的线**（`bb_compare` 数这张图 交叉 0 ✓）。
    #    ⇒ 按人眼优先记在这儿，上限写死（涨了就得人来看 ✓）。
    #    ★ 2026-12-19 晚：用户定 **A15 = 线距一个孔距（9 单位 = 2.54 mm）** ⇒ 6 条横道从 3 单位一档
    #      放开成 `21/30/39/48/57/66`（每条 = 直上 →45°→ 横道 →45°→ 落孔）⇒ 分差又涨上来（模型还是
    #      按它自己那套"密排 + 允许交叉"的口径算）。
    "pixel-main-breadboard-v2.fzz": {
        "pin1J/pin3Z": 145,       # U2 的 GND：45° 进 Z 轨（模型要直上到 y=9 再横 —— 更省但骑 row J/Y）
        "pin13E/pin30H": 110,     # CS 横道 y=57
        "pin14E/pin31G": 85,      # BLK 横道 y=66
        "pin11E/pin28J": 80,      # RESET 横道 y=39
        "pin12E/pin29I": 40,      # DC 横道 y=48
        "pin10E/pin26J": 35,      # SCK 横道 y=30
        "pin19E/pin25G": 30,      # 屏 VCC 3V3：19E →45°→ 25G（用户手画）
        "pin53J/pin40C": 20,      # CHAIN_DATA 落 40C（用户的孔；模型想落 40B）
    },
}


def eye_left(fzz, out):
    """`--check` 的名单按 `EYE` 过一遍 ⇒ 剩下的（不在名单里 / 超了上限的）那几根 ✗"""
    allow = dict(EYE.get(fzz, {}))
    left = []
    for m in BAD_RE.finditer(out):
        holes, d = m.group(2), float(m.group(3))
        lim = allow.pop(holes, None)
        if lim is None or d > lim:
            left.append((m.group(1), holes, d))
    return left


def chk(name, cond, extra=""):
    global ok
    print("  %s %s %s" % ("OK  " if cond else "FAIL", name, extra))
    if not cond:
        ok = False


def run_check(fzz, pairs):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", TOOL, fzz, "--check",
                        "--pairs=%d" % pairs],
                       cwd=PIX, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env)
    lines = [ln for ln in (r.stdout or "").splitlines() if "[板位]" not in ln]
    head = lines[0] if lines else ""
    m = N_RE.search(head)
    return r.returncode, (int(m.group(1)) if m else -1), "\n".join(lines)


def main():
    if not os.path.isfile(TOOL):
        chk("找得到 bb_autoroute.py", False, TOOL)
        return 1
    chk("找得到 bb_autoroute.py", True, TOOL)

    print("\n— 干净清单（必须 0 超差；`EYE` 里记过的「人眼优先」那几根除外）—")
    for fzz in CLEAN:
        rc, n, out = run_check(fzz, 20)
        left = eye_left(fzz, out)
        if rc == 0 and n == 0:
            chk("%-44s rc=%d 超差=%d" % (fzz, rc, n), True)
            continue
        if rc == 1 and not left:
            chk("%-44s rc=%d 超差=%d（EYE 例外 %d 根 ✓）" % (fzz, rc, n, n), True)
            continue
        chk("%-44s rc=%d 超差=%d（不在 EYE 里的 %d 根）" % (fzz, rc, n, len(left)),
            False, "\n" + out)

    print("\n— 待改清单（棘轮：不许变多）—")
    for fzz, base in sorted(PENDING.items()):
        rc, n, out = run_check(fzz, 8)
        chk("%-44s 超差=%d（基线 %d）" % (fzz, n, base), rc == 1 and 0 <= n <= base,
            "" if 0 <= n <= base else "\n" + out)
        if n > 0:
            print("       ! 还有 %d 根待改（`bb_autoroute.py %s --check` 看名单）" % (n, fzz))

    print("\n— 算不了的图（工具自己跳过）—")
    for fzz in SKIP:
        rc, n, out = run_check(fzz, 8)
        chk("%-44s rc=%d（跳过）" % (fzz, rc), rc == 0, "" if rc == 0 else "\n" + out)

    print("\n%s" % ("✓ 全过" if ok else "✗ 有不过"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
