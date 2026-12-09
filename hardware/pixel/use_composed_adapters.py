# -*- coding: utf-8 -*-
r"""把台架图里的**两块"裸转接板 + 板上贴片件"**换成**合成整体件**（2026-12-09 ✓）

用法: py -3.13 -u use_composed_adapters.py <in.fzz> <out.fzz>
      ★ 之后必须再跑一次 `sync_board_holes.py <out.fzz> <final.fzz>` ✓
        —— `C4` 的 10 只脚都新插进了孔，板件那边的孔声明要跟着补 ✓（不然 `bb_precheck` ⑧ 会报 ✗）

**为什么换** ✓（用户定，见 `data-acquisition.md` §10.24）：
Fritzing 面包板视图**不能把 SMD 直接贴到转接板上** ✗（也许将来可以 ✓）。之前只能画成
「`SOT23-10-Adapter`（转接板）＋ `C0603`（电容）＋ 两根线」，图上电容**悬在板上**，
而 `D4` 更离谱：只有一块绿板，`BAT54S` 本体根本没画 ✗ ⇒ 看着像器件其实是空板。

⇒ 库里新做两个**整体件**（板 ＋ 芯片画在丝印层 ✓），换上去：

| 图上 | 换成 | 说明 |
|---|---|---|
| `A1`（`SOT23-10-Adapter`）＋ `C4`（`C0603` 250 pF） | `C4` = **`Cap-Adapter-SOT23-10`** | 一个实例、2 只脚（就是原来接线的 `pin5`/`pin6` 两个过孔 ✓ 坐标分毫不动 ✓） |
| `D4`（`SOT23-Adapter-7510`） | `D4` = **`BAT54S-Ada7510`** | `moduleIdRef`/`path` 换、落点/`modelIndex`/`connector0..2` 全不动 ✓ |

★ 两只新件的板尺寸与孔位 = 各自的裸转接板**完全一致** ✓ ⇒ 坐标、导线、网表**都不用改** ✓
  （`C4` 的 **10 只脚**全登记插在 `pin2J..pin2F` / `pin5F..pin5J` ✓；接线的仍是
  `connector4`(丝印 `5`)/`connector5`(丝印 `6`)，导线端点点位分毫不动 ✓）。
"""
import re
import sys
import zipfile

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_precheck as BPC                                          # noqa: E402
import part_box as pbox                                            # noqa: E402

CAP_MODULE = "Cap-Adapter-SOT23-10"
CAP_FZP = "C:/Users/huaru/Documents/Fritzing/parts/user/Cap-Adapter-SOT23-10.fzp"
CAP_MI = 90018140                     # 沿用原 `A1` 的 modelIndex ✓（导线里已经写着它）
CAP_TITLE, CAP_VALUE = "C4", "254 pF"

OLD_ADAPTER_MODULE = "SOT23-10-Adapter"          # 原来的 `A1`
OLD_ADAPTER_TITLE = "A1"
OLD_CAP_MODULE = "C0603_9f24e6d13a8b57c0e92d4f6a1b3c8e70_1-CapacitorModuleID"
OLD_CAP_TITLE = "C4"

BAT_MODULE = "BAT54S-Ada7510"                    # `D4` 换成这个
OLD_BAT_MODULE = "SOT23-Adapter-7510"

W_A_MI, W_B_MI = 90018131, 90018132
L1_MI = 86333565
COIL0, COIL1 = (63.0, 99.0), (63.0, 126.0)      # `L1.0`（内圈）/ `L1.1`（外圈）✓

CAP_LOC = (22.5, 58.5)                # 与原 `A1` 相同 ✓（换算后两只脚 = (27,99) / (54,99) ✓）
#   ★★ 2026-12-09 之后**台架图已经改摆法了** ✗：线圈左移 4 列（`pin6F/pin6E` → `pin2F/pin2E`），
#      `C4` 落到 `(76.5, 121.5)` = `col8/col11` × 下排 `row E..A` ✓ —— 见 `move_l1_c4.py` /
#      `data-acquisition.md` §10.25。本脚本只用于"从那版旧图迁移"，重跑会回到旧摆法 ✗。
# ★ 2026-12-09 用户定（A 方案 ✓）：件里 **10 只脚全是真的** ⇒ 图上要把 10 只脚都登记"插在哪个孔"，
#   否则它们还会是金色 ✗（用户截图指的就是这个）。
# ★★ 再纠正 ✗：板上**没有 bus** —— 电容是 `1–10`(160 pF)、`2–9`(47)、`3–8`(47)，
#   `4/5/6/7` 是**空脚**（原来导线接的正是 `connector4`/`connector5` = 脚 `5`/`6` ✗ 得挪 ✓）。
WIRED = {"connector2": W_A_MI, "connector7": W_B_MI}     # 脚 `3`（左）/ 脚 `8`（右）✓ 都真接在电容上
BOARD_MI = 5785                                          # 面包板的 modelIndex
ROW_Y = {27: "Z", 36: "Y", 63: "J", 72: "I", 81: "H", 90: "G", 99: "F",
         126: "E", 135: "D", 144: "C", 153: "B", 162: "A"}


def hole_name(x, y):
    """sketch 坐标 → 面包板孔名（`pin<列><行>` ✓：x=9*col+9、y=ROW_Y[row]+18）"""
    col = int(round((x - 9) / 9))
    row = ROW_Y.get(int(round(y)))
    if row is None:
        raise SystemExit("(%.2f, %.2f) 不落在任何一行面包板孔上 ✗" % (x, y))
    return "pin%d%s" % (col, row)


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def instances(text):
    """[(title, modelIndex, start, end, block)]"""
    out = []
    for m in re.finditer(r"[ \t]*<instance\b.*?</instance>\n?", text, re.S):
        b = m.group(0)
        t = re.search(r"<title>([^<]*)</title>", b)
        mi = re.search(r'modelIndex="(\d+)"', b)
        out.append((t.group(1) if t else "", mi.group(1) if mi else "",
                    m.start(), m.end(), b))
    return out


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    ins = instances(text)
    a1 = [x for x in ins if x[0] == OLD_ADAPTER_TITLE and OLD_ADAPTER_MODULE in x[4]]
    c4 = [x for x in ins if x[0] == OLD_CAP_TITLE and OLD_CAP_MODULE in x[4]]
    d4 = [x for x in ins if x[0] == "D4" and OLD_BAT_MODULE in x[4]]
    if not (a1 and c4 and d4):
        raise SystemExit("输入图不对 ✗（要「A1=裸转接板 ＋ C4=0603 ＋ D4=裸转接板」那张）"
                         "：A1=%d C4=%d D4=%d" % (len(a1), len(c4), len(d4)))
    if [x for x in ins if x[0] == CAP_TITLE and CAP_MODULE in x[4]]:
        raise SystemExit("图里已经是合成件了 ✓（不用再换）")

    anc = BPC.anchors(pbox.localize_fzp(CAP_FZP))
    if len(anc) != 10:
        raise SystemExit("合成件锚点数不对（%d ≠ 10）✗" % len(anc))
    ax, ay = CAP_LOC
    hole = {k: (ax + v[0], ay + v[1]) for k, v in anc.items()}
    for cid, want in (("connector2", (27.0, 81.0)), ("connector7", (54.0, 81.0))):
        got = hole[cid]
        if abs(got[0] - want[0]) > 0.01 or abs(got[1] - want[1]) > 0.01:
            raise SystemExit("%s 落在 (%.2f, %.2f)，导线端点在 %s ✗（板几何变了？）"
                             % (cid, got[0], got[1], want))

    # ① 删掉旧 `A1`（裸转接板）与旧 `C4`（0603）—— 从后往前删，下标不失效 ✓
    for title, mi, s, e, blk in sorted(a1 + c4, key=lambda x: -x[2]):
        text = text[:s] + text[e:]

    # ② 插一个合成件 `C4`：**10 只脚全都登记插在哪个孔** ✓（只登记 2 只的话另外 8 只仍是金色 ✗），
    #    其中 `connector4`/`connector5`（丝印 5/6）各再接一根已有的导线 ✓
    cons = []
    for cid in sorted(anc):
        links = ('<connect connectorId="%s" modelIndex="%d" layer="breadboardbreadboard" />'
                 % (hole_name(*hole[cid]), BOARD_MI))
        if cid in WIRED:
            links += ('<connect connectorId="connector0" modelIndex="%d" '
                      'layer="breadboardWire" />' % WIRED[cid])
        cons.append(
            '                        <connector connectorId="%s" layer="breadboard">\n'
            '                            <geometry x="%s" y="%s" />\n'
            '                            <connects>%s</connects>\n'
            '                        </connector>\n'
            % (cid, num(anc[cid][0]), num(anc[cid][1]), links))
    cap = (
        '        <instance moduleIdRef="%s" modelIndex="%d" path="%s">\n'
        '            <property name="family" value="Capacitor" />\n'
        '            <property name="capacitance" value="%s" />\n'
        '            <property name="composition" value="160 pF + 47 pF + 47 pF" />\n'
        '            <property name="part number" value="%s" />\n'
        '            <property name="package" value="0603 x3 on 10.16 x 12.7 mm carrier" />\n'
        '            <title>%s</title>\n'
        '            <views>\n'
        '                <breadboardView layer="breadboard">\n'
        '                    <geometry z="2.54" x="%s" y="%s" />\n'
        '                    <connectors>\n'
        '%s'
        '                    </connectors>\n'
        '                </breadboardView>\n'
        '            </views>\n'
        '        </instance>\n'
        % (CAP_MODULE, CAP_MI, CAP_FZP, CAP_VALUE, CAP_MODULE, CAP_TITLE,
           num(ax), num(ay), "".join(cons)))
    j = text.rindex("</instances>")
    text = text[:j] + cap + text[j:]

    # ★ 两根导线要**挪起点 ＋ 改"接在 C4 哪只脚"** ✓（原来接脚 `5`/`6`，现在是空脚 ✗）：
    #   `Wire90018131`：`C4.3`(27,81) → `L1.0`(63,99)；`Wire90018132`：`C4.8`(54,81) → `L1.1`(63,126) ✓
    for mi, cid, start, end in ((W_A_MI, "connector2", hole["connector2"], COIL0),
                                (W_B_MI, "connector7", hole["connector7"], COIL1)):
        blk = [m.group(0) for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S)
               if ("<title>Wire%d</title>" % mi) in m.group(0)]
        if len(blk) != 1:
            raise SystemExit("找不到唯一的 `Wire%d` 实例 ✗" % mi)
        newgeo = ('<geometry z="3.6" x="%s" y="%s" x1="0" y1="0" x2="%s" y2="%s" '
                  'wireFlags="64"/>'
                  % (num(start[0]), num(start[1]),
                     num(end[0] - start[0]), num(end[1] - start[1])))
        nb = re.sub(r'<geometry z="[^"]*" x="[^"]*" y="[^"]*" x1="0" y1="0" '
                    r'x2="[^"]*" y2="[^"]*" wireFlags="64"/>', newgeo, blk[0], count=1)
        nb = re.sub(r'<connect connectorId="connector\d+" modelIndex="%d" layer="breadboard" ?/>'
                    % CAP_MI,
                    '<connect connectorId="%s" modelIndex="%d" layer="breadboard"/>'
                    % (cid, CAP_MI), nb, count=1)
        text = text.replace(blk[0], nb, 1)

    # ③ 两根导线"接到谁"的 connector 号**不用改** ✓ —— 裸转接板 `A1` 当时也是 `connector4`/`connector5`
    #    （= 丝印 `5`/`6`），与合成件的编号一致 ✓（换件后脚位、编号都没动 ✓）

    # ④ `D4` 换件：moduleIdRef / path / 属性名，落点与 `modelIndex` 不动 ✓
    if text.count(OLD_BAT_MODULE) != 3:
        raise SystemExit("`%s` 出现 %d 次（应是 3：moduleIdRef/path/part number）✗"
                         % (OLD_BAT_MODULE, text.count(OLD_BAT_MODULE)))
    text = text.replace(OLD_BAT_MODULE, BAT_MODULE)
    text = text.replace('<property name="package" value="THT 3-pin (2.54mm)" />',
                        '<property name="package" value="SOT-23 on 7.5 x 10 mm carrier" />')
    # ★ 转接小板是**过孔件** ⇒ 去掉 SMD 翻转旗标 ✓（否则 Fritzing 把丝印镜像过来 ✗，
    #   与 `swap_d4_to_adapter.py` 同一口径 ✓）
    text = text.replace('            <property name="flippedSMD" value="true" />\n', "")

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("%s = %s（%s）loc=(%s, %s)｜10 只脚 = (27…54, 63…99) 那两列 5 个孔 ✓"
          "（接线的 `connector2`=(%.1f, %.1f)、`connector7`=(%.1f, %.1f) ✓）"
          % (CAP_TITLE, CAP_MODULE, CAP_VALUE, num(ax), num(ay),
             hole["connector2"][0], hole["connector2"][1],
             hole["connector7"][0], hole["connector7"][1]))
    print("D4 = %s（原来 %s）—— 3 只脚编号不变 ✓" % (BAT_MODULE, OLD_BAT_MODULE))
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
