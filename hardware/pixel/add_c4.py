# -*- coding: utf-8 -*-
r"""往台架图里加 **`C4`（并联谐振电容板 254 pF）** —— 一个**整体件**，两根短线接到线圈焊盘

用法: py -3.13 -u add_c4.py <in.fzz> <out.fzz>     （`in.fzz` = **还没加 C4** 的台架图 ✓）
      ★ 之后必须再跑一次 `sync_board_holes.py <out.fzz> <final.fzz>` ✓
        —— 10 只脚都新插进了孔，板件那边的孔声明要跟着补 ✓（不然 `bb_precheck` ⑧ 会报 ✗）

★ 2026-12-09 改口径 ✓（用户定，见 `data-acquisition.md` §10.24）：
  以前画成「`SOT23-10-Adapter`（转接板）＋ `C0603`（电容）＋ 两根线」✗ —— 面包板视图
  **不能把 SMD 直接贴到转接板上** ✗，图上电容悬在板上、不是"一块插得进面包板的板子" ✗。
  ⇒ 库仓新做整体件 `Cap-Adapter-SOT23-10`（板 ＋ 板上芯片画在丝印层 ✓）⇒ 本脚本只加**一个实例** ✓。
  已经画好的图用 `use_composed_adapters.py` 迁移 ✓（本脚本用于**从零重建** ✓）。

```
        线圈板（绿色 PCB）
   (63, 99) ●──── L1.0 = pin6F = COIL_A（内圈焊盘）
              ╎  ← Wire90018131（棕 #8c3b00）
     ┌────────● connector0 = pin5（左列最下一只）┐
     │  1 2 3 4 5  ▮ C4 ▮  10 9 8 7 6            │  ← `Cap-Adapter-SOT23-10`（10.16 × 12.7 mm）
     └────────● connector1 = pin6（右列最下一只）┘      两列过孔相距 7.62 mm = 3 × 2.54 ✓
              ╎  ← Wire90018132（品红 #fa50e6）
   (63,126) ●──── L1.1 = pin6E = COIL_B（外圈焊盘）
```

★ 落点全部用**闸门自己的实现**算（`bb_precheck.anchors` = Fritzing `calcTerminalPoint` 口径 ✓）
  —— ✗ 别手算 svg 偏移 ✗（元件 svg 用 0.001 in、sketch 用 1/90 in，差 0.09 倍 ⇒ 手算必错 ✗）。
★ 两只脚 = 同一排上相距 3 格（7.62 mm）的两个孔 ⇒ 插进面包板正好跨 3 列 ✓；
  其余 8 个过孔**悬空是设计如此** ✓（只是"板子的形状"，`bb_precheck` 会列在"悬空 ⇒ 设计如此"里 ✓）。
★ `C4` 的定值改库仓 `svg/Cap-Adapter-SOT23-10/gen_part.py` 的 `VALUE` 常量、重跑即可 ✓；
  本文件里的 `CAP_VALUE` 只是写进实例属性（给人看的 ✓）。
"""
import re
import sys
import zipfile

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_precheck as BPC                                          # noqa: E402
import part_box as pbox                                            # noqa: E402

CAP_MODULE = "Cap-Adapter-SOT23-10"
CAP_FZP = "C:/Users/huaru/Documents/Fritzing/parts/user/Cap-Adapter-SOT23-10.fzp"
CAP_MI, CAP_TITLE, CAP_VALUE = 90018140, "C4", "254 pF"

W_A_MI, W_B_MI = 90018131, 90018132
L1_MI = 86333565

CAP_LOC = (22.5, 58.5)                # 板子左上角（sketch 单位）—— 落在线圈板上 ✓
#   ★★ 2026-12-09 之后**台架图已经改摆法了** ✗：线圈左移 4 列（`pin6F/pin6E` → `pin2F/pin2E`），
#      `C4` 落到 `(76.5, 121.5)` = `col8/col11` × 下排 `row E..A` ✓ —— 见 `move_l1_c4.py` 与
#      `data-acquisition.md` §10.25。本脚本的这组常量是**当时（重叠那次）**的位置 ✓，
#      重跑它只会把 `C4` 放回线圈板上 ✗（本脚本只用于"从零重建"且之后还要再跑 `move_l1_c4.py` ✓）。
#   ★ 取 (22.5, 58.5) ⇒ 两列过孔落在 `col2` / `col5` 的 `pin?J`…`pin?F` 上 ✓
#     件里 **10 只脚全是真的**（2026-12-09 用户定 ✓）⇒ **10 只都要登记插在哪个孔** ✓，
#     其中接线的是**真接了电容**的两只：`connector2`（丝印 `3`，`pin2H`）/ `connector7`（丝印 `8`，`pin5H`）✓
WIRED = {"connector2": W_A_MI, "connector7": W_B_MI}   # 脚 3(左) / 脚 8(右) ✓ 都真接了电容
BOARD_MI = 5785
ROW_Y = {27: "Z", 36: "Y", 63: "J", 72: "I", 81: "H", 90: "G", 99: "F",
         126: "E", 135: "D", 144: "C", 153: "B", 162: "A"}
COIL0, COIL1 = (63.0, 99.0), (63.0, 126.0)
C_A, C_B = "#8c3b00", "#fa50e6"       # 官方配色：COIL_A 棕、COIL_B 品红 ✓


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def hole_name(x, y):
    """sketch 坐标 → 面包板孔名（`pin<列><行>` ✓：x=9*col+9、y=ROW_Y[row]+18）"""
    col = int(round((x - 9) / 9))
    row = ROW_Y.get(int(round(y)))
    if row is None:
        raise SystemExit("(%.2f, %.2f) 不落在任何一行面包板孔上 ✗" % (x, y))
    return "pin%d%s" % (col, row)


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    if "<title>%s</title>" % CAP_TITLE in text:
        raise SystemExit("图里已经有 `%s` 了（输入应该是**还没加 C4** 的图 ✓）" % CAP_TITLE)

    anc = BPC.anchors(pbox.localize_fzp(CAP_FZP))
    if len(anc) != 10:
        raise SystemExit("合成件锚点数不对（%d ≠ 10）✗" % len(anc))

    ax, ay = CAP_LOC
    hole = {k: (ax + v[0], ay + v[1]) for k, v in anc.items()}

    # ① 合成件本身：**10 只脚全登记插在哪个孔** ✓，其中两只再接一根导线 ✓
    cons = []
    for cid in sorted(anc):
        links = ('<connect connectorId="%s" modelIndex="%d" layer="breadboardbreadboard"/>'
                 % (hole_name(*hole[cid]), BOARD_MI))
        if cid in WIRED:
            links += ('<connect connectorId="connector0" modelIndex="%d" '
                      'layer="breadboardWire"/>' % WIRED[cid])
        cons.append(
            '                        <connector connectorId="%s" layer="breadboard">\n'
            '                            <geometry x="%s" y="%s"/>\n'
            '                            <connects>%s</connects>\n'
            '                        </connector>\n'
            % (cid, num(anc[cid][0]), num(anc[cid][1]), links))
    cap = (
        '        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
        '            <property name="family" value="Capacitor"/>\n'
        '            <property name="capacitance" value="%s"/>\n'
        '            <property name="composition" value="160 pF + 47 pF + 47 pF"/>\n'
        '            <property name="part number" value="%s"/>\n'
        '            <property name="package" value="0603 x3 on 10.16 x 12.7 mm carrier"/>\n'
        '            <title>%s</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.54" x="%s" y="%s"/>\n'
        '                    <connectors>\n'
        '%s'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (CAP_MODULE, CAP_MI, CAP_FZP, CAP_VALUE, CAP_MODULE, CAP_TITLE,
           num(ax), num(ay), "".join(cons)))

    # ② 两根短线：合成件的两只脚 → 线圈的两个焊盘 ✓
    def wire(mi, a, b, color):
        return (
            '        <instance moduleIdRef="WireModuleID" modelIndex="%d" '
            'path=":/resources/parts/core/wire.fzp">\n'
            '            <title>Wire%d</title>\n'
            '            <views>\n'
            '                <breadboardView layer="breadboardWire">\n'
            '                    <geometry z="3.6" x="%s" y="%s" x1="0" y1="0" '
            'x2="%s" y2="%s" wireFlags="64"/>\n'
            '                    <wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>\n'
            '                    <connectors>\n'
            '                        <connector connectorId="connector0" layer="breadboardWire">\n'
            '                            <geometry x="0" y="0"/>\n'
            '                            <connects>\n'
            '                                <connect connectorId="connector%d" '
            'modelIndex="%d" layer="breadboard"/>\n'
            '                            </connects>\n'
            '                        </connector>\n'
            '                        <connector connectorId="connector1" layer="breadboardWire">\n'
            '                            <geometry x="0" y="0"/>\n'
            '                            <connects>\n'
            '                                <connect connectorId="connector%d" '
            'modelIndex="%d" layer="breadboard"/>\n'
            '                            </connects>\n'
            '                        </connector>\n'
            '                    </connectors>\n'
            '                </breadboardView>\n'
            '            </views>\n'
            '        </instance>\n'
            % (mi, mi, num(a[0]), num(a[1]), num(b[0] - a[0]), num(b[1] - a[1]), color,
               {W_A_MI: 2, W_B_MI: 7}[mi], CAP_MI, {W_A_MI: 2, W_B_MI: 7}[mi], L1_MI))

    # ③ `L1` 反向登记这两根线（`connectorId` 写**导线那一端** = connector1 ✓）
    l1 = [m.group(0) for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S)
          if "<title>L1</title>" in m.group(0)][0]
    nl1 = l1
    for cid, wire_mi in (("connector0", W_A_MI), ("connector1", W_B_MI)):
        anchor = '<connector connectorId="%s" layer="breadboard">' % cid
        i = nl1.index(anchor)
        j = nl1.index("</connects>", i)
        add = ('\n                                <connect connectorId="connector1" '
               'modelIndex="%d" layer="breadboardWire"/>' % wire_mi)
        nl1 = nl1[:j] + add + nl1[j:]
    text = text.replace(l1, nl1, 1)

    j = text.rindex("</instances>")
    text = (text[:j] + cap
            + wire(W_A_MI, hole["connector2"], COIL0, C_A)
            + wire(W_B_MI, hole["connector7"], COIL1, C_B)
            + text[j:])

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("%s = %s（%s）loc=(%s, %s)｜10 只脚插在 col2/col5 的 5 个孔里 ✓"
          "（接线：`connector2`=(%.1f, %.1f)、`connector7`=(%.1f, %.1f)）"
          % (CAP_TITLE, CAP_MODULE, CAP_VALUE, num(ax), num(ay),
             hole["connector2"][0], hole["connector2"][1],
             hole["connector7"][0], hole["connector7"][1]))
    print("Wire%d：(%.0f, %.0f) → L1.0 (%.0f, %.0f)｜Wire%d：(%.0f, %.0f) → L1.1 (%.0f, %.0f)"
          % (W_A_MI, hole["connector2"][0], hole["connector2"][1], COIL0[0], COIL0[1],
             W_B_MI, hole["connector7"][0], hole["connector7"][1], COIL1[0], COIL1[1]))
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
