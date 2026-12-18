# -*- coding: utf-8 -*-
r"""**配电板（4 路）** 面包板图 —— `pixel-power-breadboard.fzz`

★ 2026-12-18（`power-board.md` §0 定案）：路数 = **4**、抽头 = **甲案 T 节点小板**。
  按 AGENTS §2b 的次序：网表（`power-board-nets.py` ✓）→ **面包板（本图）** → 原理图 → PCB。
★ 这是**台架验证版**：4 路接满 = 4 × 0.248 A ≈ 1.0 A（4×4 子板口径）。

| 件 | 落地孔（**row J**，脚） | 说明 |
|---|---|---|
| `JIN` `KF301-5.08-2P` | `3J` / `5J` | 5V 输入端子：1=5V_IN、2=GND |
| `C_BULK` 470 µF 电解（core medium）| `9J`(−) / `10J`(+) | 入口储能 |
| `C_HF` `C 0603`（100 nF）| `12J` / `13J` | 高频去耦 |
| `F1…F4` `PPTC-0.5A-0603`（两根排针跨焊）| 18/19、25/26、36/37、43/44（row J）| 每路 0.5 A（0603 贴片 PTC，脚距 1 格）|
| `J1…J4` `MX-1.25-2P-H` | 21/22、28/29、39/40、46/47（row J）| 每路 2P 出线座：1=CHk_5V、2=GND |

★ **导线插同列 row F**（`pin{列}F`）—— 同列 F–J 是一条 5 孔铜片 ⇒ 电气上同一张网 ✓，
  但**没有哪个孔插了两样** ✓（`bb_precheck` ⑩；原来件/线都落 row F ⇒ 22 颗「一孔两样」✗）。

轨（下轨）：**`W` = 5V_IN** ｜ **`X` = GND**（与 master 那套同约定：5V=W、GND=X ✓）

用法: `py -3.13 -X utf8 build_power_bb.py`
      ⇒ `render_bb.py pixel-power-breadboard.fzz pixel-power-breadboard_preview.png`
      ⇒ `bb_probe.py  … --nets=power-board-nets.py` ／ `bb_precheck.py …`
"""
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_chain_iap_breadboard1 as B1                                     # noqa: E402

SRC = HERE / "pixel-breadboard115.fzz"
OUT = HERE / "pixel-power-breadboard.fzz"
FZ_NAME = "pixel-power-breadboard.fz"
BUILD = HERE / "_work" / "_build_power_bb.fzz"
TOOLS = B1.TOOLS
LEGEND_ARGS = B1.LEGEND_ARGS
UI = "C:/Users/huaru/Documents/Fritzing/parts/user/"
CORE_ELEC = "F:/Program Files/Fritzing/fritzing-parts/core/capacitor_electrolytic_medium.fzp"
# ★ 2026-12-18 用户定：PPTC 用**库件 `PPTC-0.5A-0603`**（0603 / 0.5A / 16V；
#   **两根排针跨着焊**、1 格 = 2.54 mm 脚距 —— 就是实际接法 ✓，不用转接板）。
#   （core 的 SparkFun-PTC-0603 画的是隔 3 格的板子，对不上 ✗；1206 那颗已删）
PTC_MI = "PPTC-0.5A-0603"
ELEC_MI = "MediumElectrolyticCapacitorModuleID"
C0603 = "C0603_9f24e6d13a8b57c0e92d4f6a1b3c8e70_1-CapacitorModuleID"

MI = {"JIN": 90024001, "C_BULK": 90024002, "C_HF": 90024003,
      "F1": 90024004, "F2": 90024005, "F3": 90024006, "F4": 90024007,
      "J1": 90024008, "J2": 90024009, "J3": 90024010, "J4": 90024011}
MI_WIRE0 = 90024101

# ★★ 2026-12-19 用户：「面包板的每个孔，只允许接一根线」—— 一颗孔只能插**一样**东西 ✓
#   ⇒ 件脚插 **row J**、导线插**同列 row F**（同列 F–J 是一条 5 孔铜片 ⇒ 电气上还是同一张网 ✓）。
#   （原来件和线都落 row F ⇒ 22 颗孔「一孔两样」✗，`bb_precheck` 新加的 ⑩ 会报红）
ROW = "J"
# ★ 轨孔不是每列都有（`breadboard2.fzp` 的 busW/busX = 3..61，**跳过 8/14/20/26/32/38/44/50/56** ✗）
#   ⇒ 摆位专门避开这些列（下面校验会拦「线落到不存在的孔」✗）
# ── 摆位：件 → 各脚的孔（按 connector 顺序，与 .fzp 连接器号一一对应 ✓）───────────
PLACE = [
    ("JIN", "KF301-5.08-2P", "JIN", ["pin3J", "pin5J"]),
    ("C_BULK", ELEC_MI, "C_BULK", ["pin9J", "pin10J"]),         # connector0=-  1=+
    ("C_HF", C0603, "C_HF", ["pin12J", "pin13J"]),
    ("F1", PTC_MI, "F1", ["pin18J", "pin19J"]),      # 0603 PTC：两根排针 = 1 格脚距 ✓
    ("F2", PTC_MI, "F2", ["pin25J", "pin26J"]),
    ("F3", PTC_MI, "F3", ["pin36J", "pin37J"]),
    ("F4", PTC_MI, "F4", ["pin43J", "pin44J"]),
    ("J1", "MX-1.25-2P-H", "J1", ["pin21J", "pin22J"]),
    ("J2", "MX-1.25-2P-H", "J2", ["pin28J", "pin29J"]),
    ("J3", "MX-1.25-2P-H", "J3", ["pin39J", "pin40J"]),
    ("J4", "MX-1.25-2P-H", "J4", ["pin46J", "pin47J"]),
]

# ── 直跳线（同一行，短）＋ 到轨的竖线 ──────────────────────────────────────────
WIRES = [
    # 5V_IN 轨（W）
    ("5V_IN", "pin3F", "pin3W"),        # JIN.1
    ("5V_IN", "pin10F", "pin10W"),      # C_BULK +
    ("5V_IN", "pin12F", "pin12W"),      # C_HF.1
    ("5V_IN", "pin18F", "pin18W"),      # F1.1
    ("5V_IN", "pin25F", "pin25W"),      # F2.1
    ("5V_IN", "pin36F", "pin36W"),      # F3.1
    ("5V_IN", "pin43F", "pin43W"),      # F4.1
    # GND 轨（X）
    ("GND", "pin5F", "pin5X"),          # JIN.2
    ("GND", "pin9F", "pin9X"),          # C_BULK −
    ("GND", "pin13F", "pin13X"),        # C_HF.2
    ("GND", "pin22F", "pin22X"),        # J1.2
    ("GND", "pin29F", "pin29X"),        # J2.2
    ("GND", "pin40F", "pin40X"),        # J3.2
    ("GND", "pin47F", "pin47X"),        # J4.2
    # 每路：PPTC 出 → 2P 座 1 脚（同列 row F 直连 ✓）
    ("CH1_5V", "pin19F", "pin21F"),
    ("CH2_5V", "pin26F", "pin28F"),
    ("CH3_5V", "pin37F", "pin39F"),
    ("CH4_5V", "pin44F", "pin46F"),
]

NOTES = [
    "★ 像素链配电板（4 路，2026-12-18 定案）：5V_IN 进 → 470µF+100nF → 4 路各 1 颗 0.5A PPTC → 4 个 2P 座",
    "① 件脚插 row J、导线插同列 row F（F–J 是一条 5 孔铜片，同一张网）；一孔只插一样东西",
    "② 轨：下轨 W = 5V_IN ｜ X = GND（与 master 那套同约定）；轨孔跳过 8/14/20/26/32/38/44/50/56 列",
    "③ JIN = KF301-5.08-2P：1=5V_IN ｜ 2=GND（脚 3J/5J，线 3F/5F）",
    "④ C_BULK 470µF/10V：-=(9J) ｜ +=(10J)；C_HF 100nF 0603：(12J)/(13J) —— 线在 9F/10F/12F/13F",
    "⑤ F1..F4 = PPTC-0.5A-0603（0603 / 0.5A / 16V，**两根排针跨焊 = 1 格脚距**）：18/19 ｜ 25/26 ｜ 36/37 ｜ 43/44（row J）",
    "⑥ J1..J4 = MX-1.25-2P-H（1=CHk_5V、2=GND）：21/22 ｜ 28/29 ｜ 39/40 ｜ 46/47（row J）",
    "⑦ 每路：PPTC 右脚 → 2P 座 1 脚（线 19F-21F 等）；2P 座 2 脚 → X 轨（GND）；4 路满 = 1.0 A",
]


def hole_xy(hid):
    return B1.hole_xy(hid)


def num(v):
    return B1.num(v)


def anchors(module, path=None):
    """量某件的面包板脚位（sketch 单位）；`path` 给定时用它（core 件）。"""
    sys.path.insert(0, str(TOOLS))
    import bb_precheck as BPC                                            # noqa: E402
    import part_box as pbox                                              # noqa: E402
    p = path or (UI + module + ".fzp")
    anc = BPC.anchors(pbox.localize_fzp(p))
    if not anc:
        raise SystemExit("✗ 量不到 `%s` 的脚（先跑库仓 tools\\check_deploy.py --fix）" % module)
    return anc


def lib_conn(cid, hole):
    out = ['                        <connector connectorId="%s" layer="breadboard">' % cid,
           '                            <geometry x="0" y="0"/>',
           '                            <connects>',
           '                                <connect connectorId="%s" modelIndex="%s" '
           'layer="breadboardbreadboard"/>' % (hole, B1.BOARD_MI),
           '                            </connects>',
           '                        </connector>']
    return "\n".join(out)


def lib_part(module, title, mi, xy, holes, fzp_path=None, props="", tf=None):
    """库件（或 core 件）的面包板实例：`holes` = [connector0 的孔, connector1 的孔, …]

    `tf` 给定时（转 90° 那种）geometry 写 (0,0) ＋ `<transform>` ✓（同 tnode 转 90° 那套写法）
    """
    if tf:
        geo = ('<geometry z="2.50446" x="0" y="0">\n'
               '                        <transform %s/>\n'
               '                    </geometry>' % tf)
    else:
        geo = '<geometry z="2.50446" x="%s" y="%s"/>' % (num(xy[0]), num(xy[1]))
    conns = "\n".join(lib_conn("connector%d" % i, h) for i, h in enumerate(holes))
    return ('        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
            '%s'
            '            <title>%s</title>\n'
            '            <views>\n'
            '                <breadboardView layer="breadboard">\n'
            '                    %s\n'
            '                    <connectors>\n%s\n'
            '                    </connectors>\n'
            '                </breadboardView>\n'
            '            </views>\n'
            '        </instance>\n'
            % (module, mi, fzp_path or (UI + module + ".fzp"), props, title, geo, conns))


def _nets():
    """读项目数据 `power-board-nets.py`（颜色/网名的**唯一出处** ✓）"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("pb_nets", str(HERE / "power-board-nets.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    z = zipfile.ZipFile(SRC)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(fz).decode("utf-8")
    blocks = B1.src_blocks(text)
    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)"',
                    blocks["Breadboard1"])
    B1.BOFF = (B1.CANON_BOARD_XY[0] - float(geo.group(1)),
               B1.CANON_BOARD_XY[1] - float(geo.group(2)))
    B1.BOARD_PATH = re.search(r'path="([^"]+)"', blocks["Breadboard1"]).group(1)
    col = _nets().COLOR

    anc_cache = {}
    peers = {}
    parts = []

    def plug(hole, cid, mi, layer="breadboard"):
        peers.setdefault(hole, []).append((cid, mi, layer))

    # ── 件 ─────────────────────────────────────────────────────────────────────
    for title, module, _key, holes in PLACE:
        if module not in anc_cache:
            core = CORE_ELEC if module == ELEC_MI else None
            anc_cache[module] = anchors(module, core)
        anc = anc_cache[module]
        h0 = hole_xy(holes[0])
        a0 = anc["connector0"]
        xy = (h0[0] - a0[0], h0[1] - a0[1])
        # 校验：第 i 脚算出来的点必须正好落在目标孔上（防脚距量错）
        for i, h in enumerate(holes):
            ax, ay = anc["connector%d" % i]
            want = hole_xy(h)
            got = (xy[0] + ax, xy[1] + ay)
            if abs(got[0] - want[0]) > 0.6 or abs(got[1] - want[1]) > 0.6:
                raise SystemExit("✗ %s 的 connector%d 落不到 %s（算得 %s，应为 %s）"
                                 % (title, i, h, got, want))
        props = ""
        if module == ELEC_MI:
            props = ('            <property name="capacitance" value="470 µF" />\n'
                     '            <property name="voltage" value="10V" />\n')
        parts.append(lib_part(module, title, MI[title], xy, holes,
                              fzp_path=CORE_ELEC if module == ELEC_MI else None, props=props))
        for i, h in enumerate(holes):
            plug(h, "connector%d" % i, MI[title])

    # ── 导线（颜色唯一出处 = 项目数据 `COLOR` ✓）────────────────────────────────
    wires = []
    mi = MI_WIRE0
    for net, a, b in WIRES:
        wires.append(B1.wire_block(mi, a, b, col[net]))
        plug(a, "connector0", mi, "breadboardWire")
        plug(b, "connector1", mi, "breadboardWire")
        mi += 1

    # ── 组装 .fz ───────────────────────────────────────────────────────────────
    head = text[:text.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    body = (head + "\n" + B1.board_block(peers) + "".join(parts) + "".join(wires)
            + "\n    </instances>\n</module>\n")

    # ── 要嵌进 .fzz 的库件文件（core 电解不嵌：与 115 的 C3 一样走 core ✓）───────
    embed = ["KF301-5.08-2P", "PPTC-0.5A-0603", "MX-1.25-2P-H", C0603]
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
        print("   %-8s %s → %s" % (net, a, b))

    # ── 图例 + 脚注 ────────────────────────────────────────────────────────────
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
          [tmpl, "--nets=%s" % (HERE / "power-board-nets.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    print("图例:", res.stdout.strip().splitlines()[-1] if res.stdout else res.stderr.strip())
    B1.add_notes(OUT, NOTES, y0=250.0)
    print("wrote %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
