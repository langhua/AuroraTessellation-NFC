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
]
# 待改（棘轮：只许少、不许涨）—— 名单看 `bb_autoroute.py <fzz> --check`
#   ★ 老图（master / power-master / 116）里的线是手画的，模型还有一堆话要说；
#     116 特别慢（36 根 × 组合）⇒ 这三张在这里用 `--pairs=8`（够看大毛病 ✓ 更细的单独 --check）
#   ★ 2026-12-19 模型改成**顺序布线**（短的先布 ＋ 贴边 HUG 按长度算 ＋ 打分切栅格边）之后：
#     power-master 5 → 3 ✓；116 7 → **10**（老图上那 3 根长线现在得给短线让路 ⇒ 被点名 ✗，
#     是模型更严了、不是图坏了 —— 116 本来的 165 处夹脚还没收拾 ✓ 先记着）
PENDING = {
    "pixel-master-breadboard.fzz": 1,
    "pixel-power-master-breadboard.fzz": 3,
    "pixel-breadboard116.fzz": 10,
}
# 算不了（工具会打印 ⚠ 跳过）：170 孔小板 / 多块板的系统总图
SKIP = [
    "pixel-tnode-breadboard.fzz",
    "pixel-system-breadboard.fzz",
]

ok = True
N_RE = re.compile(r"\*\*(\d+)\*\*")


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

    print("\n— 干净清单（必须 0 超差）—")
    for fzz in CLEAN:
        rc, n, out = run_check(fzz, 20)
        chk("%-44s rc=%d 超差=%d" % (fzz, rc, n), rc == 0 and n == 0,
            "" if rc == 0 and n == 0 else "\n" + out)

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
