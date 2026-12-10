# -*- coding: utf-8 -*-
r"""把台架图里的 `C4` **转 180°** —— 让 `1–10` 那对脚朝下（插进孔）、`5/6` 那对朝上（挂中缝）✓

用法: py -3.13 -u rotate_c4_180.py <in.fzz> <out.fzz>

**为什么要转** ✓（2026-12-10 用户实物确认 ✓）：
  用户原话：「板子旋转 180°，`1–10` 在最下面，8 脚只插孔」，电容焊在丝印 `1–10`、`2–9` 两对上 ✓。

  图上原来是**正着放**（`1–10` 朝上）⇒ 那对脚正好落在**中缝**里（`y = 117`，而孔行是 `F = 99` / `E = 126`）✗
  ⇒ 图上看：`160 pF`（`1–10`）**悬空**，回路里只剩 `30 pF`（`2–9`）✗ —— 用户看预览图一眼指出来了 ✓。
  而台架实测 `190 pF`、`f0 = 13.48 MHz`（§B2c-9）说明**实物上 160 pF 是接通的** ✓ ⇒ 图错了，物没错 ✓。

  转 180° 之后（绕件心 `(94.5, 135)` 转，等价于 `m11=m22=-1`）：
  | 脚 | 转到 | 落在 |
  |---|---|---|
  | `connector0`（丝印 1）| `(108, 153)` | `pin14B` ✓ |
  | `connector1`（2）| `(108, 144)` | `pin14C` ✓ |
  | `connector2`（3）| `(108, 135)` | `pin14D` ✓ |
  | `connector3`（4）| `(108, 126)` | `pin14E` ✓ |
  | `connector4`（5）| `(108, 117)` | **中缝**（悬空 ✓）|
  | `connector5`（6）| `( 81, 117)` | **中缝**（悬空 ✓）|
  | `connector6`（7）| `( 81, 126)` | `pin11E` ✓ |
  | `connector7`（8）| `( 81, 135)` | `pin11D` ✓ |
  | `connector8`（9）| `( 81, 144)` | `pin11C` ✓ |
  | `connector9`（10）| `( 81, 153)` | `pin11B` ✓ |

  ⇒ `1–10`（160 pF）在这一行**两端都插进孔** ✓、`2–9`（30 pF）也在 ✓ ⇒ 图与实物一致 ✓；
  ⇒ `row A`（`pin11A`/`pin14A`）**仍然空着** ✓ ⇒ **两根抽头线一根都不用改** ✓✓

★ 代价：丝印文字在图上**倒过来** ✓ —— 这正是实物现在的样子（用户把板子转过去了 ✓），不是缺陷 ✓。
★ 副作用（必须一起改 ✗）：转 180° 会**左右互换** ⇒ `connector2`（丝印 3）落到 `col14`（= `COIL_B` 那侧）、
  `connector7`（丝印 8）落到 `col11`（= `COIL_A` 那侧）⇒ `pixel_bench_nets.py` 里那两条 `EXPECT`
  要跟着对调 ✓（电容无极性 ⇒ 电气完全等价 ✓）。
"""
import re
import sys
import zipfile

TITLE = "C4"
BOARD_MI = "5785"
# 绕件心转 180°：`sketch = loc + M·local + t`，`M = -I`、`t = (36, 45)` ⇒ 见上面的对照表 ✓
T_MATRIX = 'm11="-1" m12="0" m13="0" m21="0" m22="-1" m23="0" m31="36" m32="45" m33="1"'
# 转完以后每只脚落在哪颗孔（`None` = 落中缝、悬空 ✓）
NEW_HOLE = {
    "connector0": "pin14B", "connector1": "pin14C", "connector2": "pin14D",
    "connector3": "pin14E", "connector4": None,      "connector5": None,
    "connector6": "pin11E", "connector7": "pin11D", "connector8": "pin11C",
    "connector9": "pin11B",
}
ORDER = ["connector%d" % i for i in range(10)]


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    ms = [m for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S)
          if "<title>%s</title>" % TITLE in m.group(0)]
    if len(ms) != 1:
        raise SystemExit("找不到唯一的 `%s` ✗（%d 个）" % (TITLE, len(ms)))
    blk = ms[0].group(0)
    if "m11=\"-1\"" in blk:
        raise SystemExit("`%s` 已经转过 180° 了 ✓（不用再转）" % TITLE)

    bb = re.search(r'[ \t]*<breadboardView layer="breadboard">\s*'
                   r'<geometry[^>]*/>\s*<connectors>.*?</connectors>', blk, re.S)
    if bb is None:
        raise SystemExit("`%s` 的 breadboardView 结构认不出来 ✗" % TITLE)
    old = bb.group(0)

    geo = re.search(r'<geometry[^>]*/>', old).group(0).rstrip()
    assert geo.endswith("/>")
    new_geo = (geo[:-2].rstrip() + ">\n                        <transform %s/>\n"
               "                    </geometry>" % T_MATRIX)

    conns = []
    for cid in ORDER:
        hole = NEW_HOLE[cid]
        inner = ('<connects><connect connectorId="%s" modelIndex="%s" '
                 'layer="breadboardbreadboard"/></connects>' % (hole, BOARD_MI)) if hole else ""
        conns.append('                        <connector connectorId="%s" layer="breadboard">'
                     '<geometry x="0" y="0"/>%s</connector>' % (cid, inner))
    new = ('                <breadboardView layer="breadboard">\n'
           '                    %s\n'
           '                    <connectors>\n%s\n'
           '                    </connectors>' % (new_geo, "\n".join(conns)))

    text = text[:ms[0].start()] + blk.replace(old, new, 1) + text[ms[0].end():]

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("`%s` 转了 180°（`m11=m22=-1`、`t=(36,45)`）✓" % TITLE)
    for cid in ORDER:
        h = NEW_HOLE[cid]
        print("  %-11s → %s" % (cid, ("**" + h + "**") if h else "中缝（悬空 ✓）"))
    print("⇒ `1–10` = 160 pF 与 `2–9` = 30 pF **两端都在孔里** ✓ ⇒ 图上也是 190 pF ✓")
    print("⇒ `pin11A` / `pin14A` 仍空 ✓ ⇒ 抽头线一根都不用动 ✓")
    print("⚠ 别忘了 `pixel_bench_nets.py` 的 `EXPECT` 要对调 `connector2` ↔ `connector7` ✓")
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
