# -*- coding: utf-8 -*-
r"""**「主控 + 配电」**面包板图（`U2` nanoCH32V203 → `U1` CH32V003 线驱动 → 链首 `J3`）

★ 2026-12-17 用户定的方案（`firmware/chain-iap/README.md` §10 ✓）：
  **不要蓝牙**；5 V 从 `U2` 自己的 USB-C 进来（小电流台架）；`U2` 的另一只 USB-C（USBD）直连手机。
  主控 = `U2` nanoCH32V203（CH32V203C8T6）+ `U1` CH32V003F4U6（**5 V 线驱动**，现成
  `chain-master.hex` 时序已验证 ✓ —— CH32V203 只有 3.3 V，发链帧过不了 5 V 节点的 VIH 3.5 V ✗）。

| 件 | 位置 | 说明 |
|---|---|---|
| `U2` nanoCH32V203（52×30 mm）| 浮放在 col 10…29 上方 | **整块悬空**（用户：左排 A1–A4 也不用插 ✓）→ 4 根母对母杜邦线：`G`(connector46) / `5V`(49) / `A9`(29) / `A10`(30) |
| `U1` CH32V003F4U6（20 脚转接板）| col 35…44 | `chain-master.hex`；VDD=(39,G)、VSS=(41,G)、PD2=(40,C)、PD5=(43,C)、PD6=(44,C)、PD1=(38→39,C) |
| `J1` / `J2` 5 V 输出 | col 46/47、48/49（**row F**）| `PinHeader-1x2`（转 90°：pin1=5V、pin2=GND）|
| `J3` 链首 | col 51/52/53（**row F**）| `SH-1.0-3P-V`（与像素板 J1/J2 同脚序：1=5V、2=GND、3=DATA）|

★ **一孔一样东西**（2026-12-19）：件脚插 **row F**（J1/J2/J3）；导线插**同列 row J**。
  U1 转接板的脚在 row G / row C ⇒ 导线分别插同列 **row J**（`39J`/`41J`）和 **row B**（`44B`/`43B`/`40B`）。

★ 为什么 `U2` 只有一排能插：它两排排针相距 **26.25 mm ≈ 10.33 格**（不是 2.54 的整数倍）
  ⇒ 单块 830（孔条 7.62 mm）插不进 ✗；两块 SYB‑120 并排也插不进（要整数格才行 ✗，对比
  `ESP32-S3-DevKitC-1` = 22.86 mm = 9 格 ✓ 才能那样横跨）✓

用法: `py -3.13 -X utf8 build_master_bb.py`
      ⇒ `render_bb.py pixel-master-breadboard.fzz pixel-master-breadboard_preview.png`
      ⇒ `bb_probe.py  … --nets=pixel_master_nets.py` ／ `bb_precheck.py …`
"""
import os
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_chain_iap_breadboard1 as B1                                     # noqa: E402

SRC = HERE / "pixel-breadboard115.fzz"
OUT = HERE / "pixel-master-breadboard.fzz"
FZ_NAME = "pixel-master-breadboard.fz"
BUILD = HERE / "_work" / "_build_master_bb.fzz"
TOOLS = B1.TOOLS
LEGEND_ARGS = B1.LEGEND_ARGS
USER_PARTS = "C:/Users/huaru/Documents/Fritzing/parts/user/"

U1_COL0 = 35                 # 转接板：col 35..44
NANO_XY = (83.342, 38.342)   # 上排针落 row J（y=45）；x 使得 A1–A4 落 col 23/22/21/20
J1_COL, J2_COL, J3_COL = 46, 48, 51
# ★ U2 整块**悬空**（2026-12-17 用户：左边也可以悬空、用杜邦线接 ✓）⇒ 一个孔都不插
NANO_PINS = ("connector46", "connector49", "connector29", "connector30")   # G / 5V / A9 / A10

MI = {"U1": 90023001, "U2": 90023002, "J1": 90023003, "J2": 90023004, "J3": 90023005}
MI_WIRE0 = 90023101

COLOR_NET = {"5V": "#cc1414", "GND": "#404040", "UA": "#1f9d9d", "UB": "#8f4fd6",
             "CHAIN_DATA": "#418dd9"}

# ★★ 2026-12-19「一孔一样东西」：**件脚一行、导线同一铜片的另一颗孔** ✓
#   J1/J2/J3 的脚改插 **row F**（原来 row J）⇒ 导线插同列 **row J**（这两条就是原来那些孔 ✓）；
#   U1 转接板脚在 row G → 导线插同列 **row J**（`pin39J` / `pin41J`）；
#   它的 row C 脚 → 导线插同列 **row B**（见下面 `BENT` 的终点 `pin44B/43B/40B`）。
# ── 孔 → 孔 的直跳线 ───────────────────────────────────────────────────────────
HOLE_WIRES = [
    ("5V",  "pin46J", "pin46Y"),      # J1.1（J1 的脚在 46F）
    ("GND", "pin47J", "pin47Z"),      # J1.2（47F）
    ("5V",  "pin48J", "pin48Y"),      # J2.1（48F）
    ("GND", "pin49J", "pin49Z"),      # J2.2（49F）
    ("5V",  "pin51J", "pin51Y"),      # J3.1（51F）
    ("GND", "pin52J", "pin52Z"),      # J3.2（52F）
    ("5V",  "pin39J", "pin39Y"),      # U1 VDD（脚在 39G）
    ("GND", "pin41J", "pin41Z"),      # U1 VSS（脚在 41G）
    ("5V",  "pin58W", "pin58Y"),      # 5V 轨：下轨 W 并到上轨 Y
    ("GND", "pin60X", "pin60Z"),      # GND 轨：下轨 X 并到上轨 Z
]

# ── 折线（起点 = U2 的脚 / 孔，终点 = 孔）─────────────────────────────────────────
#   (网, 起点, [拐点…], 终点)
BENT = [
    # 5 V（右排第 2 脚）→ 下轨 W（col 33）：沿 y=148.5 走（板底 144.6 下面）
    ("5V",  ("pin", "U2", "connector49"),
     [(99.0, 148.5), (297.0, 148.5)], (297.0, 180.0), "pin33W"),
    # G（右排第 1 脚）→ 下轨 X（col 34）
    ("GND", ("pin", "U2", "connector46"),
     [(90.0, 163.0), (306.0, 163.0)], (306.0, 171.0), "pin34X"),
    # UA = A9 → U1.PD6 那一列（col 44）的同片孔 **row B**（脚在 44C）
    ("UA",  ("pin", "U2", "connector29"),
     [(153.0, 153.0), (396.0, 153.0)], (396.0, 135.0), "pin44B"),
    # UB = A10 → U1.PD5 那列（col 43）的 row B（脚在 43C）
    ("UB",  ("pin", "U2", "connector30"),
     [(162.0, 158.0), (387.0, 158.0)], (387.0, 135.0), "pin43B"),
    # CHAIN_DATA = J3.3（53F）→ 同列 53J → 绕到 U1.PD2 那列（col 40）的 row B（脚在 40C）
    ("CHAIN_DATA", ("hole", "pin53J"),
     [(477.0, 49.5), (400.5, 49.5), (400.5, 141.0), (360.0, 141.0)], (360.0, 135.0),
     "pin40B"),
]

NOTES = [
    "★ 主控 + 配电（2026-12-17）：U2 nanoCH32V203 → U1 CH32V003（5 V 线驱动，避开 VIH 3.5 V）→ J3 链首",
    "① U2：5 V 从它自己的 USB-C 进来（台架小电流）；另一只 USB-C（USBD PA11/PA12）接手机只传数据、不取电",
    "② U2 整块悬空（不插孔）→ 4 根母对母杜邦线：G→X 轨(34,X) ｜ 5V→W 轨(33,W) ｜ A9→U1.PD6(44,B) ｜ "
    "A10→U1.PD5(43,B)",
    "③ U1 CH32V003 转接板（col 35–44）：脚 VDD=(39,G)、VSS=(41,G)、PD2=(40,C)、PD5=(43,C)、PD6=(44,C)；"
    "导线接同片孔 (39,J)/(41,J) 和 (40,B)/(43,B)/(44,B)；SWIO 烧录孔 =(39,C)",
    "④ J1/J2 = 2 路 5 V 输出（PinHeader-1x2，脚在 46F/47F、48F/49F，线在 46J..49J）；"
    "J3 = 链首 SH-1.0-3P-V（脚 51F/52F/53F，线 51J/52J/53J；1=5V、2=GND、3=DATA）",
    "⑤ 上下轨要并：5V (58,W)->(58,Y) ｜ GND (60,X)->(60,Z)（X/Z、W/Y 本来是两张网）",
    "⑥ U2 两排排针 26.25 mm ≈ 10.33 格（非 2.54 整数倍）→ 插不进 830 的孔条；两块 SYB-120 并排也不行",
    "⑦ 链协议/时序见 firmware/chain-iap/README.md §5；U2↔U1 的 UART 桥（UA/UB）固件还没写",
]


def hole_xy(hid):
    return B1.hole_xy(hid)


def num(v):
    return B1.num(v)


def lib_conn(cid, hole, wires=()):
    out = ['                        <connector connectorId="%s" layer="breadboard">' % cid,
           '                            <geometry x="0" y="0"/>']
    if hole or wires:
        out.append('                            <connects>')
        if hole:
            out.append('                                <connect connectorId="%s" '
                       'modelIndex="%s" layer="breadboardbreadboard"/>'
                       % (hole, B1.BOARD_MI))
        for wcid, wmi, wlayer in wires:                      # 不插孔的脚：接导线 ✓
            out.append('                                <connect connectorId="%s" '
                       'modelIndex="%s" layer="%s"/>' % (wcid, wmi, wlayer))
        out.append('                            </connects>')
    out.append('                        </connector>')
    return "\n".join(out)


def lib_part(module, title, mi, xy, conns, transform=None, z="2.50446"):
    """库件（用户目录里那件）的面包板实例；`conns` = [(connectorId, hole_or_None[, wires])]"""
    x, y = xy
    if transform:
        geo = ('<geometry z="%s" x="%s" y="%s">\n'
               '                        <transform %s/>\n'
               '                    </geometry>' % (z, num(x), num(y), transform))
    else:
        geo = '<geometry z="%s" x="%s" y="%s"/>' % (z, num(x), num(y))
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
            % (module, mi, USER_PARTS, module, title, geo,
               "\n".join(lib_conn(*c) if len(c) == 3 else lib_conn(c[0], c[1])
                         for c in conns)))


def anchors(module):
    sys.path.insert(0, str(TOOLS))
    import bb_precheck as BPC                                            # noqa: E402
    import part_box as pbox                                              # noqa: E402
    anc = BPC.anchors(pbox.localize_fzp(USER_PARTS + module + ".fzp"))
    if not anc:
        raise SystemExit("✗ 量不到 `%s` 的脚（先跑库仓 `tools\\check_deploy.py --fix`）" % module)
    return anc


def poly_wire(mi0, pts, color, c_start, c_end):
    segs = []
    for k in range(len(pts) - 1):
        mi = mi0 + k
        c0 = c_start if k == 0 else ("connector1", mi0 + k - 1, "breadboardWire")
        c1 = c_end if k == len(pts) - 2 else ("connector0", mi0 + k + 1, "breadboardWire")
        segs.append(B1.wire_seg(mi, pts[k], pts[k + 1], color, c0, c1))
    return "".join(segs), len(pts) - 1


def main():
    z = zipfile.ZipFile(SRC)
    fz = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(fz).decode("utf-8")
    blocks = B1.src_blocks(text)

    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)"', blocks["Breadboard1"])
    B1.BOFF = (B1.CANON_BOARD_XY[0] - float(geo.group(1)),
               B1.CANON_BOARD_XY[1] - float(geo.group(2)))
    geo = re.search(r'<geometry z="[-\d.]+" x="([-\d.]+)" y="([-\d.]+)">', blocks["U1"])
    B1.SRC_ADAPTER_XY = (float(geo.group(1)), float(geo.group(2)))
    B1.SRC_ADAPTER_COL0 = 21
    B1.BOARD_PATH = re.search(r'path="([^"]+)"', blocks["Breadboard1"]).group(1)
    B1.RES_PATH = re.search(r'path="([^"]+)"', blocks["R5"]).group(1)

    anc_nano, anc_j2, anc_j3 = (anchors("CH32V203C8T6"), anchors("PinHeader-1x2"),
                                anchors("SH-1.0-3P-V"))
    peers = {}
    parts, wires = [], []

    def plug(hole, cid, mi, layer):
        peers.setdefault(hole, []).append((cid, mi, layer))

    # ── U1：CH32V003 转接板（照 115 那块的原块平移 ✓）────────────────────────────
    parts.append(B1.adapter_block(blocks["U1"], "U1", MI["U1"], U1_COL0))
    for i in range(20):
        plug(B1.adapter_pin_hole(U1_COL0, i), "connector%d" % i, MI["U1"], "breadboard")

    # ── J1 / J2：PinHeader-1x2（转 90° ⇒ 两只脚落在同一行的两列 ✓）───────────────
    #   `pbox.apply(tf, x, y) = (m11*x + m21*y + m31, m12*x + m22*y + m32)` ⇒ 转 90° 用
    #   m11=0 m12=-1 m21=1 m22=0：x' = ay + m31（随 ay 增长 ⇒ 两脚横排 ✓）、y' = -ax + m32
    for ttl, col in (("J1", J1_COL), ("J2", J2_COL)):
        ax0, ay0 = anc_j2["connector0"]
        hx = 9.0 * col
        tf = ('m11="0" m12="-1" m13="0" m21="1" m22="0" m23="0" '
              'm31="%s" m32="%s" m33="1"' % (num(hx - ay0), num(81.0 + ax0)))
        h0, h1 = "pin%dF" % col, "pin%dF" % (col + 1)      # ★ 脚落 row F（线在 row J ✓）
        parts.append(lib_part("PinHeader-1x2", ttl, MI[ttl], (0.0, 0.0),
                              [("connector0", h0), ("connector1", h1)], transform=tf))
        plug(h0, "connector0", MI[ttl], "breadboard")
        plug(h1, "connector1", MI[ttl], "breadboard")

    # ── J3：SH-1.0-3P-V 链首 ────────────────────────────────────────────────────
    ax0, ay0 = anc_j3["connector0"]
    j3_xy = (9.0 * J3_COL - ax0, 81.0 - ay0)            # ★ 脚落 row F（线在 row J ✓）
    j3_conns = []
    for k in range(3):
        hole = "pin%dF" % (J3_COL + k)
        j3_conns.append(("connector%d" % k, hole))
        plug(hole, "connector%d" % k, MI["J3"], "breadboard")
    parts.append(lib_part("SH-1.0-3P-V", "J3", MI["J3"], j3_xy, j3_conns))

    # ── 孔 → 孔 直跳线 ─────────────────────────────────────────────────────────
    nx, ny = NANO_XY
    mi = MI_WIRE0
    for net, a, b in HOLE_WIRES:
        wires.append(B1.wire_block(mi, a, b, COLOR_NET[net]))
        plug(a, "connector0", mi, "breadboardWire")
        plug(b, "connector1", mi, "breadboardWire")
        mi += 1

    # ── 折线（U2 的脚 / 孔 → 孔）────────────────────────────────────────────────
    nano_links = {}
    for net, start, bends, end_xy, end_hole in BENT:
        if start[0] == "pin":
            _, part, cid = start
            p0 = (nx + anc_nano[cid][0], ny + anc_nano[cid][1])
            c_start = (cid, MI[part], "breadboard")
            nano_links.setdefault(cid, []).append(("connector0", mi, "breadboardWire"))
        else:
            p0 = hole_xy(start[1])
            c_start = (start[1], B1.BOARD_MI, "breadboardbreadboard")
            plug(start[1], "connector0", mi, "breadboardWire")
        pts = [p0] + list(bends) + [end_xy]
        xml, nseg = poly_wire(mi, pts, COLOR_NET[net], c_start,
                              (end_hole, B1.BOARD_MI, "breadboardbreadboard"))
        wires.append(xml)
        plug(end_hole, "connector1", mi + nseg - 1, "breadboardWire")
        mi += nseg

    # ── U2：nanoCH32V203（整块悬空，一个孔都不插；4 根杜邦线接出去 ✓）───────────
    parts.append(lib_part("CH32V203C8T6", "U2", MI["U2"], NANO_XY,
                          [(cid, None, nano_links[cid]) for cid in NANO_PINS]))

    # ── 组装 .fz ───────────────────────────────────────────────────────────────
    head = text[:text.index("<instances>") + len("<instances>")]
    head = re.sub(r"\s*<boards>.*?</boards>", "", head, flags=re.S)
    body = (head + "\n" + B1.board_block(peers) + "".join(parts) + "".join(wires)
            + "\n    </instances>\n</module>\n")

    keep = ("CH32V003F4U6",)
    embed = ("CH32V203C8T6", "PinHeader-1x2", "SH-1.0-3P-V")
    part_files = []
    for mod in embed:
        newpart = TOOLS.parent / "svg" / mod
        miss = [n for n in ("part.%s.fzp" % mod,) if not (newpart / n).exists()]
        if miss:
            raise SystemExit("✗ 库仓里缺 %s" % "、".join(miss))
        names = ["part.%s.fzp" % mod]
        names += [p.name for p in newpart.glob("svg.breadboard.%s_*" % mod)
                  if "byHand" not in p.name]
        names += [p.name for p in newpart.glob("svg.icon.%s_*" % mod)]
        part_files += [(newpart / n, n) for n in names]

    BUILD.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(BUILD, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.writestr(FZ_NAME, body.encode("utf-8"))
        for n in z.namelist():
            if n.endswith(".fz"):
                continue
            if any(k in n for k in keep):
                zo.writestr(n, z.read(n))
        for p_, n_ in part_files:
            zo.writestr(n_, p_.read_bytes())

    print("零件 %d 个（板子 1 + 件 %d）｜导线 %d 件｜用到的孔 %d 颗"
          % (len(parts) + 1, len(parts), len(wires), len(peers)))
    for net, a, b in HOLE_WIRES:
        print("   %-10s %s → %s" % (net, a, b))
    for net, start, bends, end_xy, end_hole in BENT:
        print("   %-10s %s →（%d 拐）→ %s" % (net, start[-1], len(bends), end_hole))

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
        except Exception:                                                  # noqa: BLE001
            continue
    if not tmpl:
        raise SystemExit("✗ 找不到带 `BreadboardLogoText` 的模板稿")
    cmd = [sys.executable, "-W", "ignore", str(TOOLS / "bb_legend3.py"),
           str(BUILD), str(OUT)] + LEGEND_ARGS + \
          [tmpl, "--nets=%s" % (HERE / "pixel_master_nets.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    print("图例:", res.stdout.strip().splitlines()[-1] if res.stdout else res.stderr.strip())
    B1.add_notes(OUT, NOTES, y0=250.0)
    print("wrote %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
