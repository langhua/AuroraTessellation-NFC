# -*- coding: utf-8 -*-
r"""`D4`（BAT54）改成 **K → `pin30J`**（`bus30F-J` = 5 V ✓）—— 整块挪到上半、贴着 Y 轨，更好接线

用法: py -3.13 -u move_d4_30j.py <in.fzz> <out.fzz>

**为什么不是 `pin30F`** ✗（用户 2026-11-27 问 ✓）：
SOT-23 的三角是「A 与 NC 同一行、隔 1 列；K 在 NC 那一列、往上 3 行」✓
⇒ `K` 落 `30F` 会逼着 `A` 落 `pin29E` ✗ —— 而 `bus29A-E` 是 **`R5` 的那条**（`R5` 一只脚在 `pin29A` ✓，
`LED_DIN_L` 网 ✗）⇒ 等于把钳位的阳极并到 LED 数据线上 ✗。
`bus30F-J` 里三个候选孔的处境：

| `K` 落 | 逼出来的 `A` | 能不能用 |
|---|---|---|
| `pin30F` | `pin29E` | ✗ `bus29A-E` = `LED_DIN_L`（`R5`）|
| `pin30I` | `pin29F` | ✗ `pin30I` 被 **`R2` 的 5 V 脚**占着 |
| **`pin30J`** | **`pin29G`** | ✓ 两个孔都空、bus 也都干净 ✓ |

⇒ 落 `pin30J`（**同一条 5 孔铜片 `bus30F-J`**，`R2` 的 5 V 脚就在上面 ✓ ⇒ 5 V 侧**仍然不要任何跳线** ✓）。

```
K  pin30J   ⇒ bus30F-J（5 V ✓，`R2` 在 pin30I）
NC pin30G   （同一条 bus，空脚 ✓）
A  pin29G   ⇒ bus29F-J（空 ✓）→ 跳线 pin29I → pin27D ⇒ bus27A-E = RC ✓（沿用上一版那根斜线 ✓）
```

★ 只把 `D4` 的 `y` **下移 27 单位**（3 行）✓，三只脚的孔名 `29J/30J/30Y` → `29G/30G/30J` ✓；
  跳线（`pin29I ↔ pin27D`）**不用动** ✓ —— `pin29I` 与 `A` 仍在同一条 `bus29F-J` 上 ✓。
只动 `breadboardView` ✓；`schematicView` / `pcbView` 的几何一个字不碰 ✗。
"""
import re
import sys
import zipfile

DY = 27.0                       # 3 行（Y→J 也是 27 ✓）
HOLES_NEW = {"connector0": "pin29G", "connector1": "pin30G", "connector2": "pin30J"}
HOLES_OLD = {"connector0": "pin29J", "connector1": "pin30J", "connector2": "pin30Y"}


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def find_instance(text, title):
    for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S):
        if "<title>%s</title>" % title in m.group(0):
            return m
    return None


def board_block(text):
    m = re.search(r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>',
                  text, re.S)
    if m is None:
        raise SystemExit("找不到板件实例")
    return m


def board_rename_hole(bblk, old, new, mi):
    i = bblk.find('connectorId="%s" layer="breadboardbreadboard"' % old)
    if i < 0:
        raise SystemExit("板件里没有孔 %s" % old)
    j = bblk.find("</connector>", i)
    seg = bblk[i:j + 12]
    if 'modelIndex="%s"' % mi not in seg:
        raise SystemExit("孔 %s 上没有 modelIndex=%s" % (old, mi))
    return bblk[:i] + seg.replace('"%s"' % old, '"%s"' % new) + bblk[j + 12:]


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    m = find_instance(text, "D4")
    if m is None:
        raise SystemExit("找不到 D4")
    dblk = m.group(0)
    dm = re.search(r'modelIndex="(\d+)"', dblk).group(1)

    geo = re.search(r'<geometry z="([^"]*)" x="([^"]+)" y="([^"]+)"/>', dblk)
    if geo is None:
        raise SystemExit("D4 的 breadboardView geometry 形状不认识")
    y = float(geo.group(3))
    nd = dblk.replace(geo.group(0),
                      '<geometry z="%s" x="%s" y="%s"/>'
                      % (geo.group(1), geo.group(2), num(y + DY)), 1)
    for cid, old in HOLES_OLD.items():
        if ('connectorId="%s"' % old) not in nd:
            raise SystemExit("D4 里找不到孔 %s" % old)
        nd = nd.replace('connectorId="%s"' % old, 'connectorId="%s"' % HOLES_NEW[cid])
    text = text.replace(dblk, nd)

    bm = board_block(text)
    bblk = bm.group(0)
    nb = bblk
    for cid, old in HOLES_OLD.items():
        nb = board_rename_hole(nb, old, HOLES_NEW[cid], dm)
    text = text.replace(bblk, nb)

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("D4 : A %s / NC %s / K %s（下移 %s 单位 = 3 行）"
          % (HOLES_NEW["connector0"], HOLES_NEW["connector1"], HOLES_NEW["connector2"], num(DY)))
    print("跳线 pin29I <-> pin27D 不动（与 A 同在 bus29F-J ✓）⇒ 写出 %s" % out)
    return 0


sys.exit(main(sys.argv[1:]))
