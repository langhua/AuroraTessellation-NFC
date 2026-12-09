# -*- coding: utf-8 -*-
r"""面包板**整体左移 3 个孔**（27 单位 = 7.62 mm），让线圈板 `L1` 落回板子范围内 ✓

用法: py -3.13 -u shift_board_left3.py <in.fzz> <out.fzz>
      ★ 之后必须再跑 `sync_board_holes.py <out.fzz> <final.fzz>` ✓
        —— 板件那侧的孔声明是按**板件坐标**写的，板子一挪就全过期 ✗

**为什么要挪** ✓（用户 2026-12-09）：「面包板左移 3 个孔吧，让 `L1` 移动到面包板范围内」——
  `L1` 的板子 24 × 24 mm，插在 `col2` 时左缘在 `x = -15.5`，而面包板塑料左缘在 `x ≈ 4.35`
  ⇒ 探出 **~5.6 mm** ✗（实物就是挂在边上）。板子左移 3 列后左缘到 `x ≈ -22.6` ⇒ `L1` 整块在板上 ✓。

**⚠ 为什么各件的孔号要整体 +3** ✗：孔是**板件自己的 connector**（`pin<列><行>`），板子挪 27 单位
  ⇒ 同一颗孔名画在别处 ✗；而各件是**按孔名**声明"我插在哪颗孔"✓ ⇒ 板子挪几列，孔号就整体 +几 ✓。
  各件的**坐标一个都不动** ✓（只改它们脚下的孔名 ✓）。效果 = 左边多 3 列、右边少 3 列 ✓。

**⚠ 电源轨有缺口** ✗：`busZ/Y/X/W` 四条轨**每 6 列缺一颗**（`col ≡ 2 (mod 6)`：8/14/…/56 没有孔 ✓，
  板子画的就是这样 ✓）⇒ 有的引用 +3 之后会落到缺口上 ⇒ 本脚本让那颗脚/线头**沿轨挪一颗**
  （轨是**一整条铜片** ✓ 挪一颗电气上完全等价 ✓），并**打印出来**（✗ 不静默 ✗）：
    · 导线端点 ⇒ 改 `geometry` 那一端的坐标 ✓；
    · 件（`C0603` 那种**橡皮筋引线** ✓）⇒ 拉长它那条 `<leg>` 的末点 ✓（件本体不动 ✓，
      挂在脚上的导线也就不用动 ✓）。
"""
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import part_box as PB                                              # noqa: E402

DX_COL = 3                              # 列号 +3 ✓
DX_UNITS = 27.0                         # 3 × 9 = 7.62 mm ✓
ROW_Y = {"Z": 9.0, "Y": 18.0, "J": 45.0, "I": 54.0, "H": 63.0, "G": 72.0, "F": 81.0,
         "E": 108.0, "D": 117.0, "C": 126.0, "B": 135.0, "A": 144.0,
         "X": 171.0, "W": 180.0}
CANON_BOARD_X = -4.6484                 # `bb_compare.CANON_BOARD` ✓（`hole_xy` 缺省口径）
MM = 25.4 / 90.0                        # 1 sketch 单位 → mm ✓

INST_RE = re.compile(r"[ \t]*<instance\b.*?</instance>", re.S)
CELL_RE = re.compile(r'<connect\b[^>]*layer="breadboardbreadboard"[^>]*>')
HOLE_RE = re.compile(r'connectorId="(pin\d+[A-Z])"')
CONN_RE = re.compile(r'<connector connectorId="(connector\d+)"[^>]*layer="breadboard">')


def tag(e):
    return e.tag.split("}")[-1]


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def pos(col, row, off):
    return (9.0 * col + off[0], ROW_Y[row] + off[1])


def shift_wire_end(blk, cid, dx):
    """把导线的某一端沿 x 挪 dx ✓（`geometry x/y` = 起点，`x2/y2` = **相对**终点 ✓）"""
    g = re.search(r'<geometry z="([^"]*)" x="([-\d.]+)" y="([-\d.]+)" x1="([^"]*)" y1="([^"]*)" '
                  r'x2="([-\d.]+)" y2="([-\d.]+)"', blk)
    if g is None:
        raise SystemExit("导线的面包板 geometry 认不出来 ✗")
    zz, x, y, x1, y1, x2, y2 = g.groups()
    x, x2 = float(x), float(x2)
    if cid == "connector0":
        x, x2 = x + dx, x2 - dx
    else:
        x2 = x2 + dx
    new = ('<geometry z="%s" x="%s" y="%s" x1="%s" y1="%s" x2="%s" y2="%s"'
           % (zz, num(x), y, x1, y1, num(x2), y2))
    return blk[:g.start()] + new + blk[g.end():]


def stretch_leg(blk, cid, dx):
    """把某只脚的**橡皮筋引线末点**沿世界 x 挪 dx ✓（件的本体与脚位都不动 ✓）"""
    tfm = re.search(r'<transform ([^/]*)/>', blk)
    m11 = 1.0
    if tfm:
        d = dict(re.findall(r'(\w+)="([-\d.eE+]+)"', tfm.group(1)))
        m11 = float(d.get("m11", 1.0))
    if abs(m11) < 1e-9:
        raise SystemExit("引线件的 transform 把 x 转没了（m11=0）✗")
    dlx = dx / m11
    cm = None
    for mm in CONN_RE.finditer(blk):
        if mm.group(1) == cid:
            end = blk.find("</connector>", mm.end())
            cm = (mm.end(), end)
    if cm is None:
        raise SystemExit("找不到 `%s` 的 connector 块 ✗" % cid)
    body = blk[cm[0]:cm[1]]
    pts = list(re.finditer(r'<point x="([-\d.]+)" y="([-\d.]+)" />', body))
    if not pts:
        raise SystemExit("`%s` 没有 `<leg><point>` ⇒ 不是橡皮筋引线件 ✗" % cid)
    last = pts[-1]
    newp = '<point x="%s" y="%s" />' % (num(float(last.group(1)) + dlx), last.group(2))
    body2 = body[:last.start()] + newp + body[last.end():]
    return blk[:cm[0]] + body2 + blk[cm[1]:]


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")
    root = ET.fromstring(text)

    boards = [e for e in root.iter("instance")
              if (e.get("moduleIdRef") or "").startswith("Breadboard")]
    if len(boards) != 1:
        raise SystemExit("板件实例不是 1 个（%d）✗" % len(boards))
    board = boards[0]
    fzp = (board.get("path") or "").replace("/", os.sep)
    if not os.path.isfile(fzp):
        raise SystemExit("板件 `.fzp` 不在磁盘 ✗：%s" % fzp)

    # ① 孔表 + 四条电源轨
    broot = ET.parse(fzp).getroot()
    holes, rail_of, rail_cols = set(), {}, {}
    for c in broot.iter("connector"):
        cid = c.get("id") or ""
        if re.fullmatch(r"pin\d+[A-Z]", cid):
            holes.add(cid)
    for b in broot.iter("bus"):
        ids = [m.get("connectorId") for m in b.iter("nodeMember")]
        if len(ids) == 50:
            rail_cols[b.get("id")] = sorted(int(re.fullmatch(r"pin(\d+)([A-Z])", i).group(1))
                                            for i in ids)
            for i in ids:
                rail_of[i] = b.get("id")

    # ② 板位
    g = None
    for c in board:
        if tag(c) == "views":
            for v in c:
                if tag(v) == "breadboardView":
                    for gg in v:
                        if tag(gg) == "geometry":
                            g = gg
    bx, by = float(g.get("x")), float(g.get("y"))
    off_old = (bx - CANON_BOARD_X, by)
    off_new = (off_old[0] - DX_UNITS, off_old[1])
    at_pos = {}
    for h in holes:
        m = re.fullmatch(r"pin(\d+)([A-Z])", h)
        at_pos[h] = pos(int(m.group(1)), m.group(2), off_new)

    nudges, hit = [], 0

    # ★ 候选孔还要避开**别的件的本体框** ✓（实测：`pin55Z` 正好落在 `C3` 那颗大电解的身子底下 ✗）
    boxes = []

    def collect_boxes(root_):
        for e in root_.iter("instance"):
            mid = e.get("moduleIdRef") or ""
            ttl = (e.findtext("title") or "").strip()
            if mid.startswith("Wire") or "readboard" in mid or (ttl or "").startswith("TXT"):
                continue
            sub = None
            for c in e:
                if tag(c) == "views":
                    for v in c:
                        if tag(v) == "breadboardView":
                            sub = v
            if sub is None:
                continue
            fzp_ = (e.get("path") or "").replace("/", os.sep)
            if not os.path.isfile(fzp_):
                continue
            lay = ET.parse(fzp_).getroot().find(".//breadboardView/layers")
            svg = PB.resolve_svg(fzp_, lay.get("image") if lay is not None else None)
            bx_ = PB.body_box(svg) if svg else None
            if bx_ is None:
                continue
            gg = None
            for c in sub:
                if tag(c) == "geometry":
                    gg = c
            if gg is None:
                continue
            boxes.append((ttl, PB.place((float(gg.get("x") or 0), float(gg.get("y") or 0)),
                                        PB.tf_of(gg), bx_)))
    collect_boxes(root)

    def in_body(p, title):
        for ttl_, r in boxes:
            if ttl_ == title:
                continue
            if r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3]:
                return True
        return False

    def remap(hid, target, title=""):
        m = re.fullmatch(r"pin(\d+)([A-Z])", hid)
        cand = "pin%d%s" % (int(m.group(1)) + DX_COL, m.group(2))
        if cand in holes and abs(at_pos[cand][0] - target[0]) < 1e-6:
            return cand, 0.0
        bus = rail_of.get(hid)
        if bus is None:
            raise SystemExit("孔 `%s` +%d 之后不存在、又不在电源轨上 ✗（没地方挪）"
                             % (hid, DX_COL))
        best = None
        for col in rail_cols[bus]:
            p = pos(col, hid[-1], off_new)
            key = (1 if in_body(p, title) else 0, abs(p[0] - target[0]))
            if best is None or key < best[0]:
                best = (key, "pin%d%s" % (col, hid[-1]), p[0] - target[0])
        return best[1], best[2]

    # ③ 逐实例：孔名 +3（需要时挪那一端）
    pieces = []
    last_end = 0
    for m in INST_RE.finditer(text):
        pieces.append(text[last_end:m.start()])
        last_end = m.end()
        blk = m.group(0)
        ttl = (re.search(r"<title>([^<]*)</title>", blk) or [None, "?"])[1]
        if blk.find('moduleIdRef="%s"' % board.get("moduleIdRef")) >= 0:
            pieces.append(blk)                       # 板件自己：connector 名不动 ✓
            continue
        cells = []
        bstart = blk.find("<breadboardView")
        bend = blk.find("</breadboardView>", bstart) if bstart >= 0 else -1
        for cm in CELL_RE.finditer(blk):
            hm = HOLE_RE.search(cm.group(0))
            if not hm:
                continue
            in_bb = bstart <= cm.start() < bend
            cid = None
            for mm in CONN_RE.finditer(blk, bstart, cm.start() if in_bb else bend):
                cid = mm.group(1)
            old_h = hm.group(1)
            om = re.fullmatch(r"pin(\d+)([A-Z])", old_h)
            target = pos(int(om.group(1)), om.group(2), off_old)   # 件不动 ⇒ 目标 = 旧位置 ✓
            new_h, dx = remap(old_h, target, ttl)
            hit += 1
            cells.append((cm.start(), cm.end(),
                          cm.group(0).replace('connectorId="%s"' % old_h,
                                              'connectorId="%s"' % new_h),
                          cid if in_bb else None, dx if in_bb else 0.0))
            if in_bb and abs(dx) > 1e-9 and (ttl, cid) not in {c[3] for c in cells[:-1]}:
                nudges.append((ttl, old_h, new_h, dx))
        done = set()
        for st, en, cell, cid, dx in sorted(cells, key=lambda t: -t[0]):
            blk = blk[:st] + cell + blk[en:]
        for st, en, cell, cid, dx in sorted(cells, key=lambda t: -t[0]):
            # ★ 同一个脚在**原理图视图里也会写一条同样的孔声明** ⇒ 只能挪一次 ✗（不然腿被拉两次 ✗）
            if abs(dx) > 1e-9 and (ttl, cid) not in done:
                done.add((ttl, cid))
                blk = shift_wire_end(blk, cid, dx) if ttl.startswith("Wire") \
                    else stretch_leg(blk, cid, dx)
        pieces.append(blk)
    pieces.append(text[last_end:])
    new_text = "".join(pieces)

    # ④ 板件 x 减 27
    bs = new_text.index('moduleIdRef="%s"' % board.get("moduleIdRef"))
    be = new_text.index("</instance>", bs)
    seg = new_text[bs:be]
    old_xy = 'x="%s" y="%s"' % (g.get("x"), g.get("y"))
    if old_xy not in seg:
        raise SystemExit("板件 geometry 写法不是预期的 `%s` ✗" % old_xy)
    seg2 = seg.replace(old_xy, 'x="%s" y="%s"' % (num(bx - DX_UNITS), g.get("y")), 1)
    new_text = new_text[:bs] + seg2 + new_text[be:]

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = new_text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("面包板 x %s → %s（左移 %g 单位 = 3 个孔 = 7.62 mm ✓）"
          % (g.get("x"), num(bx - DX_UNITS), DX_UNITS))
    print("孔号整体 +%d：改了 %d 处引用 ✓" % (DX_COL, hit))
    if nudges:
        print("⚠ %d 处落在**电源轨缺口**上（`col ≡ 2 mod 6` 没孔）⇒ 沿轨挪一颗 ✓（轨是整条铜片 ⇒ 等价 ✓）："
              % len(nudges))
        for ttl, o, n, dx in nudges:
            print("   %-14s %s → %s（x %+g 单位 = %+.2f mm）" % (ttl, o, n, dx, dx * MM))
    print("各件坐标**一个没动** ✓（只改孔名／腿长／线头）⇒ `L1` 的板子落回面包板范围内 ✓")
    print("⇒ 写出 %s（记得再跑 sync_board_holes.py ✓）" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
