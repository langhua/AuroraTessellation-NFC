# -*- coding: utf-8 -*-
r"""`pixel-node-sch-v202_byHand.fzz`（用户 2027-01-02 **第 2 轮**手改）→ 转正前的**一处小修**。

用法: py -3.13 fix_sch202_byHand2.py <in_byHand.fzz> <out.fzz>
      （随后 `finalize_byhand.py <out.fzz> pixel-node-sch-v202.fzz` 补内嵌件 + 改名）

第 1 轮那处（`TP4` +1.5）**这版文件里已经带了** ⇒ 不用再跑 `fix_sch202_byHand.py`（再跑就多挪 1.5 ✗）。

本轮只改这一处（电路 / 网表一字不动 ✓）：
  `DATA_IN_C` 那根 `Wire91100120` 的**上端悬空**（它的下端在原处接 `Wire91100111`/`91100121` ✓）。
  —— 第 2 轮布局把左半张图压紧、并用**网标签 `信号`** 替掉原来绕大圈的三根线
  （`Wire91100117/118/119`）；右边那个 `信号` 标签（mi 91100658）**没吸到线端上**：
     · 线端       (589.500, 211.500)
     · 标签脚     (586.441, 214.567)   ⇒ 差 **4.332 单位 = 1.222 mm**
     · `render_sch` / `check_fake_wires` 第 (A) 条报「表里声明接了 `信号.connector0`，
       而线**没画到**那只脚上」+「贴近不相连的引脚 1 处」✗
     · Fritzing 按**几何**认连接 ⇒ 在它眼里这根线头是悬空的 ⇒ `DATA_IN_C` 会断成两段 ✗
  ⇒ **把标签挪到线端上**（反解用库仓 `sch_net.label_geom` ✓ 唯一实现）：
     实例 `geometry` (580.695, 215.804) → **(583.7539, 212.7371)**；
     变换矩阵 (0,−1,1,0) / `go_left=False` 都不动 ⇒ 脚 = (589.500, 211.500) ✓，
     旗标盒 (585.15,211.64→593.85,222.83) 仍在线下方、不压线 ✓。
"""
import io
import re
import sys
import zipfile

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import sch_net as SN                                                  # noqa: E402

MI = "91100658"                     # 右边那个 `信号` 网标签
WIRE = "91100120"                   # 它的线（下端接 91100111/91100121）
WIRE_END = (589.5, 211.5)           # 线端（= 标签脚该落在哪）
MATRIX = (0.0, -1.0, 1.0, 0.0)      # 该标签的 transform（m11,m12,m21,m22）
OLD_GEOM = (580.695, 215.804)
ZW_MI = "91100649"                  # 零长导线 Wire91100183 的 modelIndex
ZW_AT = "(152.242, -12.993)"        # 它所在的那个 `5V` 结点


def block(text, title, mi=None):
    """按 `<title>X</title>`（＋ 可选的 `modelIndex`）抠出 `<instance …>…</instance>` → (a, b, 文本)"""
    hits = [m.start() for m in re.finditer(r"<title>%s</title>" % re.escape(title), text)]
    assert hits, "找不到实例 %s" % title
    for i in hits:
        a, b = text.rindex("<instance", 0, i), text.index("</instance>", i)
        if mi is None or ('modelIndex="%s"' % mi) in text[a:b]:
            return a, b
    raise AssertionError("找不到 %s（mi=%s）" % (title, mi))


def drop_zero_wire(text):
    """删掉**零长导线** `Wire91100183`（`ZW_MI`，`ZW_AT` 那个 `5V` 结点）＋把它的两头对接上。

    它是 Fritzing 存盘时留下的「退化为点的导线」（长 0.000 单位）：在 `schematic` 里横在
    `Wire91100051.connector1` 与 `Wire91100162.connector0` 之间（两根本来就在同一点上 ✓）。
    ⇒ ① 删整个 `<instance … modelIndex="ZW_MI">…</instance>`；
      ② `Wire91100162.connector0`（schematic）里那条 `<connect … 91100649 …>` 改指 `91100051.connector1`；
      ③ `Wire91100051.connector1`（schematic）那条改指 `91100165.connector0`；
      ④ `Wire91100162` 的 **breadboard / pcb 视图**里指向它的两条 → 直接删（那两视图的线是占位，
         且这条引用**上一版就已经是悬空**的 —— 那两个视图里本来就没有 mi 91100649）。
    """
    a, b = block(text, "Wire91100183", ZW_MI)
    assert 'x2="0" y2="0"' in text[a:b], "Wire91100183 不是零长导线？"
    text = text[:a] + text[b + len("</instance>"):]

    def _splice(title, mi, fn):
        x, y = block(text, title, mi)
        return text[:x] + fn(text[x:y]) + text[y:]

    def fix_162(blk):
        old = '<connect connectorId="connector1" modelIndex="%s" layer="schematicTrace"/>' % ZW_MI
        new = '<connect connectorId="connector1" modelIndex="91100051" layer="schematicTrace"/>'
        assert blk.count(old) == 1, "Wire91100162 的 schematic 引用不是 1 条"
        blk = blk.replace(old, new)
        for lay in ("breadboardWire", "copper1trace"):
            o = ('<connects>\n                                    '
                 '<connect connectorId="connector1" modelIndex="%s" layer="%s"/>\n'
                 '                                </connects>' % (ZW_MI, lay))
            if o not in blk:                       # 缩进/换行不敏感的回退写法
                o = re.search(r"<connects>\s*<connect connectorId=\"connector1\" modelIndex=\"%s\" "
                              r"layer=\"%s\"/>\s*</connects>" % (ZW_MI, lay), blk).group(0)
            blk = blk.replace(o, "<connects/>")
        return blk

    def fix_051(blk):
        old = '<connect connectorId="connector0" modelIndex="%s" layer="schematicTrace"/>' % ZW_MI
        new = '<connect connectorId="connector0" modelIndex="91100165" layer="schematicTrace"/>'
        assert blk.count(old) == 1, "Wire91100051 的 schematic 引用不是 1 条"
        return blk.replace(old, new)

    text = _splice("Wire91100162", "91100165", fix_162)
    text = _splice("Wire91100051", "91100051", fix_051)
    assert ZW_MI not in text, "还有地方指着被删的零长导线 %s ✗" % ZW_MI
    print("  ⇒ 删零长导线 Wire91100183（mi %s，%s）⇒ Wire91100051.1 ↔ Wire91100162.0 直接对接"
          "（schematic ✓）；breadboard/pcb 两条悬空引用一并清掉 ✓" % (ZW_MI, ZW_AT))
    return text


def main(argv):
    src, out = argv[0], argv[1]
    zin = zipfile.ZipFile(io.BytesIO(open(src, "rb").read()))
    items = [(i.filename, zin.read(i.filename), i.date_time, i.compress_type)
             for i in zin.infolist()]
    fz_name, raw = next((n, d) for n, d, _, _ in items if n.endswith(".fz"))
    text = raw.decode("utf-8")

    # ① 认门：这版必须是「第 2 轮」那份 —— 线端在 (589.5,211.5)、标签还差 4.332
    a, b = block(text, "Wire" + WIRE)
    m = re.search(r'x="(-?[\d.]+)" y="(-?[\d.]+)" x1="0" y1="0" x2="(-?[\d.]+)" y2="(-?[\d.]+)"',
                  text[a:b])
    assert m, "Wire%s 的 geometry 形状不对" % WIRE
    wx, wy = float(m.group(1)), float(m.group(2))
    assert abs(wx - WIRE_END[0]) < 0.01 and abs(wy - WIRE_END[1]) < 0.01, \
        "Wire%s 的起端是 (%.3f,%.3f)、不是 (%.1f,%.1f) —— 这不是第 2 轮那份文件？" \
        % (WIRE, wx, wy, WIRE_END[0], WIRE_END[1])

    # ② 定位标签实例、核它的几何与变换
    a, b = block(text, "信号", MI)
    blk = text[a:b]
    mg = re.search(r'(<geometry[^>]*\bx=")(-?[\d.]+)("[^>]*\by=")(-?[\d.]+)(")', blk)
    assert mg, "标签没有 geometry"
    gx, gy = float(mg.group(2)), float(mg.group(4))
    assert abs(gx - OLD_GEOM[0]) < 0.01 and abs(gy - OLD_GEOM[1]) < 0.01, \
        "标签 geometry 是 (%.3f,%.3f)、不是 (%.3f,%.3f) —— 已被别人挪过？" \
        % (gx, gy, OLD_GEOM[0], OLD_GEOM[1])
    mm = re.search(r'm11="(-?\d)" m12="(-?\d)"\s+m13="[-\d.e]+"\s+m21="(-?\d)" m22="(-?\d)"', blk)
    assert mm and tuple(float(v) for v in mm.groups()) == MATRIX, \
        "标签的变换矩阵变了：%s" % (mm.groups() if mm else None)

    pin0 = SN.label_pin((gx, gy), "信号", MATRIX, False)
    d0 = ((WIRE_END[0] - pin0[0]) ** 2 + (WIRE_END[1] - pin0[1]) ** 2) ** 0.5
    print("  现状：标签脚 (%.3f,%.3f) ↔ 线端 (%.3f,%.3f) ⇒ 差 **%.3f 单位 = %.3f mm** ✗"
          % (pin0[0], pin0[1], WIRE_END[0], WIRE_END[1], d0, d0 * 25.4 / 90.0))

    # ③ 反解新 geometry（脚正好落在线上）
    nx, ny = SN.label_geom(WIRE_END, "信号", MATRIX, False)
    pin1 = SN.label_pin((nx, ny), "信号", MATRIX, False)
    assert abs(pin1[0] - WIRE_END[0]) < 1e-6 and abs(pin1[1] - WIRE_END[1]) < 1e-6
    nblk = blk[:mg.start(2)] + ("%.4f" % nx) + blk[mg.end(2):mg.start(4)] \
        + ("%.4f" % ny) + blk[mg.end(4):]
    text = text[:a] + nblk + text[b:]
    print("  ⇒ 标签 geometry (%.3f, %.3f) → (%.4f, %.4f) ⇒ 脚 = (%.3f, %.3f) ✓（差 0）｜旗标盒 %s"
          % (gx, gy, nx, ny, pin1[0], pin1[1],
             tuple(round(v, 2) for v in SN.label_box((nx, ny), "信号", MATRIX))))

    text = drop_zero_wire(text)

    body = text.encode("utf-8")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for n, d, dt, ct in items:
            zi = zipfile.ZipInfo(n, date_time=dt)
            zi.compress_type = ct or zipfile.ZIP_DEFLATED
            zo.writestr(zi, body if n == fz_name else d)
    print("⇒ 写出 %s（%d 个条目）" % (out, len(items)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
