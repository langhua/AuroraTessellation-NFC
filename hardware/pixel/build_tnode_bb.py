# -*- coding: utf-8 -*-
r"""**T 节点小板**（甲案，4×4 子板要做 4 块）的面包板图 —— `pixel-tnode-breadboard.fzz`

★ 2026-12-18 用户定：**T 板独立**，用**小尺寸面包板**当载体 ⇒ 用本库的
  **`SYB-170`**（170 点 = 17 列 × A-E ＋ 17 列 × F-J；`Breadboard-SYB170-ModuleID`，
  孔名 `pin{列}{行}`、孔位网格与 830 那块**完全一样** ⇒ `bb_probe`/`bb_precheck`
  一行不用改 ✓）。不直接用 Fritzing core 的 `MiniBreadboardModuleID`：它孔名是
  `A1…J17`（行在前）＋孔位刻在自己的 svg 里，本仓工具链认不了 ✗。

拓扑（`power-board.md` §0.3 / §0.3b）：

   3P 插头尾线（焊在 PIG 上，插上游 J2）
        │
   ┌────┴──────┐   3P 座（下游电缆 → 下一块的 J1）
   │ PIG ───── X1 │
   └───────────┴──┘
        X2 = 2P 座（回配电板 Jk：5V/GND）

| 件 | 落在哪颗孔（row J）| 说明 |
|---|---|---|
| `PIG` `PinHeader-1x3`（转 90°）| `J3` / `J4` / `J5` | 3P **插头尾线**的焊盘：1=5V、2=GND、3=DATA |
| `X1` `SH-1.0-3P-V` | `J9` / `J10` / `J11` | 下游 3P 座：1=5V、2=GND、3=DATA（与像素板 J1/J2 同序 ✓）|
| `X2` `MX-1.25-2P-H` | `J15` / `J16` | 2P 抽头 → 配电板 `Jk`：1=5V、2=GND |

★ 为什么插 **row J**（F-J 那半最上面一行）：这三件的转接板**本体在脚那一侧往上
  长**（脚在 PCB 下沿，本体盖住脚往上的 4 行）⇒ 插 row J 时本体**甩到板外**，
  同列只剩 row F/G/H 三颗孔还空着 ⇒ 导线插那儿 ✓。若插 row A，本体正好压住同列
  A-E 的另 4 颗孔 ⇒ **物理上插不进线** ✗。

摆法：件插 **row J**（脚），导线全插 **row F**（同列 F-J 是一条铜片 ✓）；
A-E 那半整块空着当走线区（5 根折线各占一条道：y = 93 / 112.5 / 121.5 / 130.5 / 139.5）。

用法: `py -3.13 -X utf8 build_tnode_bb.py`
      ⇒ `render_bb.py pixel-tnode-breadboard.fzz pixel-tnode-breadboard_preview.png`
      ⇒ `bb_probe.py  … --nets=tnode-nets.py` ／ `bb_precheck.py …`
"""
import importlib.util
import re
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_chain_iap_breadboard1 as B1                                     # noqa: E402

SRC = HERE / "pixel-breadboard115.fzz"          # 只借它的 `<module>` 头（title/date…）
OUT = HERE / "pixel-tnode-breadboard.fzz"
FZ_NAME = "pixel-tnode-breadboard.fz"
BUILD = HERE / "_work" / "_build_tnode_bb.fzz"
TOOLS = B1.TOOLS
# ★ 小板只有 17 列（x −4.6…167）⇒ 图例挪到板子右边紧挨着（x0=200, y0=30）；
#   830 那套的 (590, 12) 是给 63 列的大板用的，放这儿会空一大片 ✗。
LEGEND_ARGS = ["200", "30", "12", "22", "-3"]
UI = "C:/Users/huaru/Documents/Fritzing/parts/user/"

BOARD_MOD = "SYB-170"

MI = {"PIG": 90025001, "X1": 90025002, "X2": 90025003}
MI_WIRE0 = 90025101

# ── 摆位：件 → 各脚的孔（connector 顺序与 .fzp 一致 ✓）＋ 是否转 90° ────────────
#   `PIG` 是竖排（本地脚 (6.27,6.27)/(6.27,15.27)/(6.27,24.27)）⇒ 转 90° 才横过来
PLACE = [
    ("PIG", "PinHeader-1x3", ["pin3J", "pin4J", "pin5J"], True),
    ("X1", "SH-1.0-3P-V", ["pin9J", "pin10J", "pin11J"], False),
    ("X2", "MX-1.25-2P-H", ["pin15J", "pin16J"], False),
]

# ── 导线：(网, 起点孔, 终点孔, 道 y) ────────────────────────────────────────────
#   ★★ 2026-12-19「一孔一样东西」：原来 `pin9F` / `pin10F` 各接**两根线**（X1 那一端串了两段）✗
#   ⇒ 第二段（X1 → X2）改从同列**另一颗孔**出发：`pin9G` / `pin10G`（同一 F–J 铜片 ✓），
#     走板顶那条空带（y=50 / 58.5，在件本体下面、row J 孔上面）⇒ 不再回头压 `9F/10F` ✓
BENT = [
    ("NODE_5V",   "pin3F", "pin9F",  93.0),      # PIG.1 → X1.1（道在板中缝）
    ("NODE_GND",  "pin4F", "pin10F", 112.5),     # PIG.2 → X1.2
    ("NODE_DATA", "pin5F", "pin11F", 121.5),     # PIG.3 → X1.3（直通 ✓）
    ("NODE_5V",   "pin9G", "pin15G", 50.0),      # X1.1 → X2.1（顶带）
    ("NODE_GND",  "pin10G", "pin16G", 58.5),     # X1.2 → X2.2（顶带，另一条道）
]

NOTES = [
    "★ T 节点小板（甲案 ×4）：独立一块 **SYB-170 迷你面包板（170 点，17 列 × A-E / F-J，无电源轨）** 当载体",
    "① PIG = PinHeader-1x3（转 90°）落 J3/J4/J5：3P 插头**尾线**焊这儿 → 插上游板的 J2（第一块插主控链首 3P）",
    "② X1 = SH-1.0-3P-V 落 J9/J10/J11：下游 3P 电缆插进来 → 下一块（或板1/5/9/13）的 J1；脚序 1=5V、2=GND、3=DATA",
    "③ X2 = MX-1.25-2P-H 落 J15/J16：2 芯线回配电板 Jk（1=5V、2=GND）—— 5V/GND 从这里补进链里",
    "④ 接线：DATA = PIG.3-X1.3；5V = PIG.1-X1.1-X2.1；GND = PIG.2-X1.2-X2.2 —— 导线在 row F（第一段）和 row G（第二段，另一颗孔）",
    "⑤ 件插 row J（本体往板外甩），每颗孔只插一样东西；导线道 y = 93/112.5/121.5（下方）+ 50/58.5（顶带）",
    "⑥ DATA 不碰 5V/GND；判据 tnode-nets.py（定义仍在 power-board-nets.py 的 TNODE_NETS）",
]


def num(v):
    return B1.num(v)


def anchors(module):
    sys.path.insert(0, str(TOOLS))
    import bb_precheck as BPC                                            # noqa: E402
    import part_box as pbox                                              # noqa: E402
    anc = BPC.anchors(pbox.localize_fzp(UI + module + ".fzp"))
    if not anc:
        raise SystemExit("✗ 量不到 `%s` 的脚（先跑库仓 tools\\check_deploy.py --fix）" % module)
    return anc


def lib_conn(cid, hole):
    return "\n".join([
        '                        <connector connectorId="%s" layer="breadboard">' % cid,
        '                            <geometry x="0" y="0"/>',
        '                            <connects>',
        '                                <connect connectorId="%s" modelIndex="%s" '
        'layer="breadboardbreadboard"/>' % (hole, B1.BOARD_MI),
        '                            </connects>',
        '                        </connector>'])


def lib_part(module, title, mi, holes, xy=None, tf=None):
    """面包板实例；`tf` 给定时走 transform（geometry 写 0,0 ✓），否则用 `xy` ✓"""
    if tf:
        geo = ('<geometry z="2.50446" x="0" y="0">\n'
               '                        <transform %s/>\n'
               '                    </geometry>' % tf)
    else:
        geo = '<geometry z="2.50446" x="%s" y="%s"/>' % (num(xy[0]), num(xy[1]))
    conns = "\n".join(lib_conn("connector%d" % i, h) for i, h in enumerate(holes))
    return ('        <instance moduleIdRef="%s" modelIndex="%d" path="%s%s.fzp">\n'
            '            <title>%s</title>\n'
            '            <views>\n'
            '                <breadboardView layer="breadboard">\n'
            '                    %s\n'
            '                    <connectors>\n%s\n'
            '                    </connectors>\n'
            '                </breadboardView>\n'
            '            </views>\n'
            '        </instance>\n'
            % (module, mi, UI, module, title, geo, conns))


def bent_wire(mi0, hole_a, hole_b, lane_y, color):
    """一根「下潜到 lane_y、横过去、再上来」的折线：3 段（Fritzing 就是这么存折线的 ✓）"""
    pa, pb = B1.hole_xy(hole_a), B1.hole_xy(hole_b)
    bends = [(pa[0], lane_y), (pb[0], lane_y)]
    return B1.bent_wire(mi0, hole_a, bends, hole_b, color)


def _nets():
    spec = importlib.util.spec_from_file_location("tn_nets", str(HERE / "tnode-nets.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    z = zipfile.ZipFile(SRC)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(fz).decode("utf-8")

    # 板子件换成 SYB-170；板实例几何写基准板位 (-4.6484, 0) ⇒ 孔坐标 = (9*列, ROW_Y[行]) ✓
    #   用户目录里的 fzp 文件名 = moduleId（不是部件名）⇒ `Breadboard-SYB170-ModuleID.fzp` ✓
    B1.BOARD_MODULE_ID = "Breadboard-SYB170-ModuleID"
    B1.BOARD_PATH = UI + B1.BOARD_MODULE_ID + ".fzp"

    anc_cache = {}
    peers = {}
    parts = []

    def plug(hole, cid, mi, layer="breadboard"):
        peers.setdefault(hole, []).append((cid, mi, layer))

    for title, module, holes, rotated in PLACE:
        if module not in anc_cache:
            anc_cache[module] = anchors(module)
        anc = anc_cache[module]
        h0 = B1.hole_xy(holes[0])
        a0 = anc["connector0"]
        if rotated:
            # 本地脚是**竖**的（x 相同、y 递增）⇒ 用 master 那套 m11=0 m12=-1 m21=1 m22=0：
            #   apply(tf, x, y) = (y + m31, -x + m32)  ⇒ 三只脚横过来、同一行 ✓
            tf = ('m11="0" m12="-1" m13="0" m21="1" m22="0" m23="0" '
                  'm31="%s" m32="%s" m33="1"' % (num(h0[0] - a0[1]), num(h0[1] + a0[0])))
            for i, h in enumerate(holes):
                ax, ay = anc["connector%d" % i]
                got = (ay + (h0[0] - a0[1]), -ax + (h0[1] + a0[0]))
                want = B1.hole_xy(h)
                if abs(got[0] - want[0]) > 0.6 or abs(got[1] - want[1]) > 0.6:
                    raise SystemExit("✗ %s connector%d 落不到 %s（算得 %s）" % (title, i, h, got))
            parts.append(lib_part(module, title, MI[title], holes, tf=tf))
        else:
            xy = (h0[0] - a0[0], h0[1] - a0[1])
            for i, h in enumerate(holes):
                ax, ay = anc["connector%d" % i]
                got = (xy[0] + ax, xy[1] + ay)
                want = B1.hole_xy(h)
                if abs(got[0] - want[0]) > 0.6 or abs(got[1] - want[1]) > 0.6:
                    raise SystemExit("✗ %s connector%d 落不到 %s（算得 %s）" % (title, i, h, got))
            parts.append(lib_part(module, title, MI[title], holes, xy=xy))
        for i, h in enumerate(holes):
            plug(h, "connector%d" % i, MI[title])

    col = _nets().COLOR
    wires = []
    mi = MI_WIRE0
    segs = 0
    for net, a, b, lane in BENT:
        xml, n = bent_wire(mi, a, b, lane, col[net])
        wires.append(xml)
        segs += n
        plug(a, "connector0", mi, "breadboardWire")
        plug(b, "connector1", mi + n - 1, "breadboardWire")
        mi += n

    head = text[:text.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    body = (head + "\n" + B1.board_block(peers) + "".join(parts) + "".join(wires)
            + "\n    </instances>\n</module>\n")

    embed = [BOARD_MOD, "PinHeader-1x3", "SH-1.0-3P-V", "MX-1.25-2P-H"]
    part_files = []
    for mod in embed:
        cands = list((TOOLS.parent / "svg").glob("*/part.%s.fzp" % mod))
        if not cands:
            raise SystemExit("✗ 库仓里缺 part.%s.fzp" % mod)
        d = cands[0].parent
        #  包里的 fzp 文件名要跟实例 `path=` 的 basename 一致（Fritzing 自己存也是这么写 ✓）：
        #  用户目录里 SYB-170 落成的名字是 moduleId ⇒ `part.Breadboard-SYB170-ModuleID.fzp` ✓
        part_files.append((cands[0],
                           "part." + (B1.BOARD_MODULE_ID if mod == BOARD_MOD else mod) + ".fzp"))
        for pat in ("svg.breadboard.%s_*" % mod, "svg.icon.%s_*" % mod):
            for p in d.glob(pat):
                if "byHand" in p.name:
                    continue
                part_files.append((p, p.name))

    BUILD.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(BUILD, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr(FZ_NAME, body.encode("utf-8"))
        for p_, n_ in part_files:
            zo.writestr(n_, p_.read_bytes())

    print("零件 %d 个（板子 1 + 件 %d）｜折线 %d 根 / %d 段｜用到的孔 %d 颗"
          % (len(parts) + 1, len(parts), len(BENT), segs, len(peers)))
    for net, a, b, lane in BENT:
        print("   %-9s %s → %s（道 y=%g）" % (net, a, b, lane))

    tmpl = None
    for cand in sorted(HERE.glob("pixel-*.fzz")):
        if cand.name == OUT.name:
            continue
        try:
            with zipfile.ZipFile(cand) as zc:
                n = [x for x in zc.namelist() if x.endswith(".fz")]
                if n and "BreadboardLogoTextModuleID" in zc.read(n[0]).decode("utf-8", "replace"):
                    tmpl = str(cand)
                    break
        except Exception:                                                # noqa: BLE001
            continue
    if not tmpl:
        raise SystemExit("✗ 找不到带 `BreadboardLogoText` 的模板稿")
    cmd = [sys.executable, "-W", "ignore", str(TOOLS / "bb_legend3.py"),
           str(BUILD), str(OUT)] + LEGEND_ARGS + \
          [tmpl, "--nets=%s" % (HERE / "tnode-nets.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    print("图例:", res.stdout.strip().splitlines()[-1] if res.stdout else res.stderr.strip())
    B1.add_notes(OUT, NOTES, y0=172.0)      # 小板的板子下沿在 y=154 ⇒ 脚注紧贴它下面 ✓
    print("wrote %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())