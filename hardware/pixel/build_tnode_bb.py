# -*- coding: utf-8 -*-
r"""**T 节点小板**（甲案，4×4 子板要做 4 块）的面包板图 —— `pixel-tnode-breadboard.fzz`

拓扑（`power-board.md` §0.3 / §0.3b ✓）：
```
   3P 插头尾线（焊在 PIG 上，插上游 J2）
        │
   ┌────┴─────┐   3P 座（下游电缆 → 下一块的 J1）
   │ PIG ──── X1 │
   └──────────┴──┘
        X2 = 2P 座（回配电板 Jk：5V/GND）
```
| 件 | 落地孔（row F） | 说明 |
|---|---|---|
| `PIG` `PinHeader-1x3`（转 90°）| (3,F) / (4,F) / (5,F) | 3P **插头尾线**的焊盘：1=5V、2=GND、3=DATA |
| `X1` `SH-1.0-3P-V` | (9,F) / (10,F) / (11,F) | 下游 3P 座：1=5V、2=GND、3=DATA（与像素板 J1/J2 同序 ✓）|
| `X2` `MX-1.25-2P-H` | (15,F) / (16,F) | 2P 抽头 → 配电板 `Jk`：1=5V、2=GND |

网：`NODE_5V` = PIG.1+X1.1+X2.1（row G 两段）｜`NODE_GND` = PIG.2+X1.2+X2.2（row H 两段）｜
`NODE_DATA` = PIG.3+X1.3（row F 一段，直通 ✓）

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

SRC = HERE / "pixel-breadboard115.fzz"
OUT = HERE / "pixel-tnode-breadboard.fzz"
FZ_NAME = "pixel-tnode-breadboard.fz"
BUILD = HERE / "_work" / "_build_tnode_bb.fzz"
TOOLS = B1.TOOLS
LEGEND_ARGS = B1.LEGEND_ARGS
UI = "C:/Users/huaru/Documents/Fritzing/parts/user/"

MI = {"PIG": 90025001, "X1": 90025002, "X2": 90025003}
MI_WIRE0 = 90025101

# ── 摆位：件 → 各脚的孔（connector 顺序与 .fzp 一致 ✓）──────────────────────────
#   `PIG` 是竖排（本地脚 (6.27,6.27)/(6.27,15.27)/(6.27,24.27)）⇒ 转 90° 才横过来
PLACE = [
    ("PIG", "PinHeader-1x3", ["pin3F", "pin4F", "pin5F"], True),
    ("X1", "SH-1.0-3P-V", ["pin9F", "pin10F", "pin11F"], False),
    ("X2", "MX-1.25-2P-H", ["pin15F", "pin16F"], False),
]

# ── 导线（三张网各占一行，互不重叠）────────────────────────────────────────────
WIRES = [
    ("NODE_DATA", "pin5F", "pin11F"),     # PIG.3 → X1.3（row F 直通）
    ("NODE_5V", "pin3G", "pin9G"),        # PIG.1 → X1.1（row G）
    ("NODE_5V", "pin9G", "pin15G"),       # X1.1 → X2.1（row G 续）
    ("NODE_GND", "pin4H", "pin10H"),      # PIG.2 → X1.2（row H）
    ("NODE_GND", "pin10H", "pin16H"),     # X1.2 → X2.2（row H 续）
]

NOTES = [
    "★ T 节点小板（甲案 ×4）：插在链上每个注入点（链首→板1、板4 J2→板5 之前…）",
    "① PIG = PinHeader-1x3（转 90°）：3P 插头**尾线**焊这儿 → 插上游板的 J2（第一块插主控链首 3P）",
    "② X1 = SH-1.0-3P-V：下游 3P 电缆插进来 → 下一块（或板1/5/9/13）的 J1；脚序 1=5V、2=GND、3=DATA",
    "③ X2 = MX-1.25-2P-H：2 芯线回配电板 Jk（1=5V、2=GND）—— 5V/GND 从这里补进链里",
    "④ 接线：DATA 直通（row F）；5V = PIG.1-X1.1-X2.1（row G 两段）；GND = PIG.2-X1.2-X2.2（row H 两段）",
    "⑤ DATA 不碰 5V/GND ✓；网表定义见 power-board-nets.py 的 TNODE_NETS（本图判据 tnode-nets.py 只是投影）",
]


def hole_xy(hid):
    return B1.hole_xy(hid)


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


def _nets():
    spec = importlib.util.spec_from_file_location("tn_nets", str(HERE / "tnode-nets.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    z = zipfile.ZipFile(SRC)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(fz).decode("utf-8")
    blocks = B1.src_blocks(text)
    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)"', blocks["Breadboard1"])
    B1.BOFF = (B1.CANON_BOARD_XY[0] - float(geo.group(1)),
               B1.CANON_BOARD_XY[1] - float(geo.group(2)))
    B1.BOARD_PATH = re.search(r'path="([^"]+)"', blocks["Breadboard1"]).group(1)

    anc_cache = {}
    peers = {}
    parts = []

    def plug(hole, cid, mi, layer="breadboard"):
        peers.setdefault(hole, []).append((cid, mi, layer))

    for title, module, holes, rotated in PLACE:
        if module not in anc_cache:
            anc_cache[module] = anchors(module)
        anc = anc_cache[module]
        h0 = hole_xy(holes[0])
        a0 = anc["connector0"]
        if rotated:
            # 本地脚是**竖**的（x 相同、y 递增）⇒ 用 master 那套 m11=0 m12=-1 m21=1 m22=0：
            #   apply(tf, x, y) = (y + m31, -x + m32)  ⇒ 三只脚横过来、同一行 ✓
            tf = ('m11="0" m12="-1" m13="0" m21="1" m22="0" m23="0" '
                  'm31="%s" m32="%s" m33="1"' % (num(h0[0] - a0[1]), num(h0[1] + a0[0])))
            for i, h in enumerate(holes):
                ax, ay = anc["connector%d" % i]
                got = (ay + (h0[0] - a0[1]), -ax + (h0[1] + a0[0]))
                want = hole_xy(h)
                if abs(got[0] - want[0]) > 0.6 or abs(got[1] - want[1]) > 0.6:
                    raise SystemExit("✗ %s connector%d 落不到 %s（算得 %s）" % (title, i, h, got))
            parts.append(lib_part(module, title, MI[title], holes, tf=tf))
        else:
            xy = (h0[0] - a0[0], h0[1] - a0[1])
            for i, h in enumerate(holes):
                ax, ay = anc["connector%d" % i]
                got = (xy[0] + ax, xy[1] + ay)
                want = hole_xy(h)
                if abs(got[0] - want[0]) > 0.6 or abs(got[1] - want[1]) > 0.6:
                    raise SystemExit("✗ %s connector%d 落不到 %s（算得 %s）" % (title, i, h, got))
            parts.append(lib_part(module, title, MI[title], holes, xy=xy))
        for i, h in enumerate(holes):
            plug(h, "connector%d" % i, MI[title])

    col = _nets().COLOR
    wires = []
    mi = MI_WIRE0
    for net, a, b in WIRES:
        wires.append(B1.wire_block(mi, a, b, col[net]))
        plug(a, "connector0", mi, "breadboardWire")
        plug(b, "connector1", mi, "breadboardWire")
        mi += 1

    head = text[:text.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    body = (head + "\n" + B1.board_block(peers) + "".join(parts) + "".join(wires)
            + "\n    </instances>\n</module>\n")

    embed = ["PinHeader-1x3", "SH-1.0-3P-V", "MX-1.25-2P-H"]
    part_files = []
    for mod in embed:
        cands = list((TOOLS.parent / "svg").glob("*/part.%s.fzp" % mod))
        if not cands:
            raise SystemExit("✗ 库仓里缺 part.%s.fzp" % mod)
        d = cands[0].parent
        part_files.append((cands[0], cands[0].name))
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

    print("零件 %d 个（板子 1 + 件 %d）｜导线 %d 根｜用到的孔 %d 颗"
          % (len(parts) + 1, len(parts), len(wires), len(peers)))
    for net, a, b in WIRES:
        print("   %-9s %s → %s" % (net, a, b))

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
    B1.add_notes(OUT, NOTES, y0=250.0)
    print("wrote %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
