# -*- coding: utf-8 -*-
r"""把**板件实例里的孔声明**重写成与各件自己的 `<connect>` 一致（修"点一个孔、另一排也亮"✗）

用法: py -3.13 -u sync_board_holes.py <in.fzz> <out.fzz>

**症状（2026-12-08 用户发现 ✓）**：在 Fritzing 里点 `pin29A`，`pin29F` 那片也一起高亮 ✗。
原因不是面包板元件本身的 bus 定义（`breadboard2.fzp` 的 `bus29A-E` / `bus29F-J` 是对的 ✓），
而是 `.fz` 里**同一件事写了两遍**：

| 谁写 | 内容 |
|---|---|
| 每只件自己的 `<connect>`（`layer="breadboardbreadboard"`）| "我插在 `pin29F`" ✓ |
| 板件实例里那颗孔的 `<connect>` | "我这颗孔里插着 `D4.connector0`" ✓ |

早先的改图脚本（`pin27D→pin27A`、`pin20E→pin20B`、这次 `D4` 换位 …）**只改前一遍** ✗
⇒ 板件里留下**过期声明**：`pin29D` 还写着那根 `RC` 跳线、`pin27D` 也还写着、`pin29E` 还写着 `D4` ✗
⇒ Fritzing **按孔建网** ⇒ `bus29A-E` 被**假连接**并进 `RC`/`D4` ⇒ 点 `pin29A` 时 `pin29F` 一起亮 ✓✓

**修法**：以**各件自己**的声明为唯一真相 ✓，重写板件三个视图里每颗孔的 `<connects>`：
孔里该有谁就写谁、多出来的一律删掉、板件漏登记的补上 ✓（没有内容的孔块整块删掉 ✓）。
⇒ 之后 `bb_precheck` 的 **⑧** 会一直盯着这条 ✓。
"""
import sys
import xml.etree.ElementTree as ET
import zipfile

VIEWS = ("breadboardView", "schematicView", "pcbView")


def is_board(e):
    return (e.get("moduleIdRef") or "").startswith("Breadboard")


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    raw = z.read(name).decode("utf-8")

    root = ET.fromstring(raw)
    boards = [e for e in root.iter("instance") if is_board(e)]
    if len(boards) != 1:
        raise SystemExit("板件实例不是 1 个（%d 个）✗" % len(boards))
    board = boards[0]
    bmi = (board.get("modelIndex") or "").strip()

    # ① 真相：各件在三个视图里指向这块板的 <connect>
    want = {}
    for e in root.iter("instance"):
        if is_board(e):
            continue
        views = e.find("views")
        if views is None:
            continue
        for vt in VIEWS:
            v = views.find(vt)
            if v is None:
                continue
            for cm in v.iter("connector"):
                for cc in cm.iter("connect"):
                    if (cc.get("layer") or "") != "breadboardbreadboard":
                        continue
                    if (cc.get("modelIndex") or "").strip() != bmi:
                        continue
                    want.setdefault((vt, cc.get("connectorId")), set()).add(
                        ((e.get("modelIndex") or "").strip(),
                         cm.get("connectorId") or "",
                         cm.get("layer") or ""))

    # ② 重写板件那一遍
    removed, added, touched = [], [], []
    views = board.find("views")
    for vt in VIEWS:
        v = views.find(vt) if views is not None else None
        if v is None:
            continue
        cs = v.find("connectors")
        if cs is None:
            cs = ET.SubElement(v, "connectors")
        have = {}
        for cm in list(cs.findall("connector")):
            have[cm.get("connectorId")] = cm

        holes = sorted({h for (t, h) in want if t == vt} | set(have))
        for h in holes:
            pairs = sorted(want.get((vt, h), set()))
            cm = have.get(h)
            if not pairs:
                if cm is not None:                      # 过期块 ⇒ 整块删掉 ✓
                    cs.remove(cm)
                    removed.append("%s.%s" % (vt.replace("View", ""), h))
                continue
            if cm is None:                              # 漏登记 ⇒ 补一块 ✓
                cm = ET.SubElement(cs, "connector")
                cm.set("connectorId", h)
                cm.set("layer", "breadboardbreadboard")
                g = ET.SubElement(cm, "geometry")
                g.set("x", "0")
                g.set("y", "0")
                added.append("%s.%s" % (vt.replace("View", ""), h))
            for old in list(cm.findall("connects")):
                cm.remove(old)
            con = ET.SubElement(cm, "connects")
            for mi, cid, lay in pairs:
                c = ET.SubElement(con, "connect")
                c.set("connectorId", cid)
                c.set("modelIndex", mi)
                c.set("layer", lay)
            touched.append("%s.%s" % (vt.replace("View", ""), h))

    text = ET.tostring(root, encoding="unicode")
    text = '<?xml version="1.0" encoding="UTF-8"?>\n' + text.lstrip()

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("重写孔声明 %d 个｜删掉过期孔块 %d 个%s｜补上漏登记 %d 个%s"
          % (len(touched), len(removed), ("（%s）" % ", ".join(removed[:6])) if removed else "",
             len(added), ("（%s）" % ", ".join(added[:6])) if added else ""))
    print("⇒ 写出 %s" % out)
    return 0


sys.exit(main(sys.argv[1:]))
