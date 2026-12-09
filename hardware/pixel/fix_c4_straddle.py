# -*- coding: utf-8 -*-
r"""把用户手改的那版 `C4`（`col8/col11` × **只插 4 行**，中缝里挂 2 只脚）收成能过闸门的一版

用法: py -3.13 -u fix_c4_straddle.py <in.fzz> <out.fzz>
      ★ 之后跑一次 `sync_board_holes.py <out.fzz> <final.fzz>` ✓（孔声明换了一遍）

用户 2026-12-09 实测 ✓：10 只脚全插孔时 `col8/col11` 的 5 个孔全被占满 ⇒ **接线没地方插** ✗；
中缝**容不下两排针**（4 只脚），但**一排（2 只脚）能插进去** ✓ ⇒ 插 8 只、2 只挂中缝 ✓。
⇒ 这里只做三件事（**一个字都不动他的走线** ✓）：

① `C4` 的实例**转回来**（他去掉了 180° 旋转之前先转过 ⇒ 丝印文字现在**倒着** ✗）：
   - `loc = (76.5, 112.5)`、**不带 `<transform>`**（正着放）✓
   - 10 只脚全补回来（他那版少了 `connector4`/`connector5` 两个块 ✗ —— 正好是中缝那两只）
   - 8 只声明插孔：`pin8E/D/C/B`（左列）+ `pin11B/C/D/E`（右列）✓
   - 中缝那 2 只（`connector0` / `connector9`）**空 `<connects/>`** ⇒ `bb_precheck` ① 会列在
     「悬空（设计如此）」里 ✓ 不算违规 ✓
   ★ 转回来之后 `col8` = 脚 `1..5` 那侧 ⇒ **`connector2`（丝印 `3`）落在 `COIL_A`** ✓、
     `col11` = 脚 `6..10` 那侧 ⇒ **`connector7`（丝印 `8`）落在 `COIL_B`** ✓
     ⇒ `pixel_bench_nets.py` 的 `EXPECT` **一个字都不用改** ✓（他那版是 180° 的，正好对调了）

② `Wire90016333` 的终点被带偏了 **+18 单位（5.08 mm）** ⇒ 端点离开 `U1.connector20`（EPAD）✗
   ⇒ `x2` 改回 `4.74032` ✓（`bb_precheck` ⑦ 的那一处红 ✓）

③ 其余连线（`pin2G→pin7G`、`pin7F↔pin7B`、`pin7H↔pin12H`、`pin8A↔pin7B`、
   `pin11A → 下方两条平行线 → pin14C / pin2A`）**原样保留** ✓
"""
import re
import sys
import zipfile

CAP_TITLE = "C4"
CAP_MODULE = "Cap-Adapter-SOT23-10"
CAP_FZP = "C:/Users/huaru/Documents/Fritzing/parts/user/Cap-Adapter-SOT23-10.fzp"
CAP_MI = 90018140
BOARD_MI = 5785
LOC = (76.5, 112.5)                 # 正着放（✗ 不带 transform ✗）
ROW_Y = {27: "Z", 36: "Y", 63: "J", 72: "I", 81: "H", 90: "G", 99: "F",
         126: "E", 135: "D", 144: "C", 153: "B", 162: "A"}
W_EPAD_MI = 90016333
EPAD_X2 = "4.74032"                 # 原来那版（端点在 `U1.connector20` 上 ✓）

# 件的两只列：左列 x=+4.5（`connector0..4`）、右列 x=+31.5（`connector5..9`，自下往上 ✓）
PINS = [("connector0", 4.5, 4.5), ("connector1", 4.5, 13.5), ("connector2", 4.5, 22.5),
        ("connector3", 4.5, 31.5), ("connector4", 4.5, 40.5),
        ("connector5", 31.5, 40.5), ("connector6", 31.5, 31.5), ("connector7", 31.5, 22.5),
        ("connector8", 31.5, 13.5), ("connector9", 31.5, 4.5)]


def num(v):
    return ("%.6f" % float(v)).rstrip("0").rstrip(".")


def hole_name(x, y):
    col = int(round((x - 9) / 9.0))
    row = ROW_Y.get(int(round(y)))
    if row is None:
        return None                       # 中缝里 ⇒ 没孔 ✓
    return "pin%d%s" % (col, row)


def blocks(text):
    out = {}
    for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S):
        t = re.search(r"<title>([^<]*)</title>", m.group(0))
        if t:
            out[t.group(1)] = (m.start(), m.end(), m.group(0))
    return out


def sub_block(text, title, fn):
    i, j, blk = blocks(text)[title]
    return text[:i] + fn(blk) + text[j:]


def cap_block():
    cons = []
    for cid, gx, gy in PINS:
        wx, wy = LOC[0] + gx, LOC[1] + gy
        h = hole_name(wx, wy)
        links = ('<connect connectorId="%s" modelIndex="%d" layer="breadboardbreadboard" />'
                 % (h, BOARD_MI)) if h else ""
        cons.append(
            '                        <connector connectorId="%s" layer="breadboard">\n'
            '                            <geometry x="%s" y="%s" />\n'
            '                            <connects>%s</connects>\n'
            '                        </connector>\n'
            % (cid, num(gx), num(gy), links))
    return (
        '        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
        '            <property name="family" value="Capacitor" />\n'
        '            <property name="capacitance" value="254 pF" />\n'
        '            <property name="composition" value="160 pF + 47 pF + 47 pF" />\n'
        '            <property name="part number" value="Cap-Adapter-SOT23-10" />\n'
        '            <property name="package" value="0603 x3 on 10.16 x 12.7 mm carrier" />\n'
        '            <title>%s</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.5048" x="%s" y="%s" />\n'
        '                    <connectors>\n'
        '%s'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (CAP_MODULE, CAP_MI, CAP_FZP, CAP_TITLE, num(LOC[0]), num(LOC[1]), "".join(cons)))


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    insts = [(m.start(), m.end(), m.group(0))
             for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S)]
    old = [b for _s, _e, b in insts if "<title>%s</title>" % CAP_TITLE in b]
    if len(old) != 1:
        raise SystemExit("找不到唯一的 `%s` ✗" % CAP_TITLE)
    s, e, blk = [t for t in insts if "<title>%s</title>" % CAP_TITLE in t[2]][0]
    text = text[:s] + cap_block() + text[e:]

    # ② `U1` EPAD 那根线的终点（被带偏了 18 单位）—— 只在这条导线自己的块里改 ✓
    def fix_epad(blk):
        if 'x2="22.7414"' not in blk:
            raise SystemExit("`Wire%d` 里没有 `x2=\"22.7414\"` ✗" % W_EPAD_MI)
        return blk.replace('x2="22.7414"', 'x2="%s"' % EPAD_X2, 1)
    text = sub_block(text, "Wire%d" % W_EPAD_MI, fix_epad)

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("`%s` loc=%s、**不带 transform**（正着放 ✓）、10 只脚全补回" % (CAP_TITLE, LOC))
    print("  插孔 8 只：pin8E/D/C/B ＋ pin11B/C/D/E ✓；中缝 2 只（connector0/9）空 connects ✓")
    print("  ⇒ `connector2`（丝印 3）= 左列 = `COIL_A` ✓、`connector7`（丝印 8）= 右列 = `COIL_B` ✓")
    print("Wire%d 的 x2：22.7414 → %s（端点回到 `U1.connector20` ✓）" % (W_EPAD_MI, EPAD_X2))
    print("⇒ 写出 %s（记得再跑 sync_board_holes.py ✓）" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
