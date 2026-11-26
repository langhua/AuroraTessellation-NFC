# -*- coding: utf-8 -*-
r"""`R6` 从 `col15` 挪到 **`col13`（`pin13J` ↔ `pin13Z`）** —— 省掉那根 `13G → 15G` 的跳线

用法: py -3.13 -u move_r6_col13.py <in.fzz> <out.fzz>

**为什么挪** ✓（用户 2026-11-27 提 ✓）：
`col13` 上半 bus **本来就是 `BR+`**（`D3` 在 `pin13F`、`R1` 在 `pin13H` ✓），
而 `Z` 轨就是 `GND` ✓ ⇒ `R6` 直接插 `pin13J` ↕ `pin13Z` 就完事 ✓。
原来放在 `col15` 时，得靠一根跳线 `pin13G → pin15G` 才接得到 `BR+` ✗ ⇒ 连跳线带它的两个孔一起删 ✓。

★ 本体（0603，10.9 mm ≈ 38.6 单位）比两脚跨距（36 单位 = 4 个孔距）略长 ⇒ 会**压住 `pin13Y`** ✓；
  这一列的 `Y` 孔**没人用**（Y 轨 5 V 在别的列取 ✓）⇒ 只是"压在空孔上"，不影响插拔 ✓。
  `pin13I`/`pin13H` 在正文那侧、离得很远（18 单位以上）⇒ 不遮 ✓。

只改 `R6` 自己那块（`breadboardView` 的 `m31` 左移 2 列 ＋ 两个孔名）✓
＋ 删掉跳线实例 `Wire90018131` 与它在板件里的两条孔回指 ✓。
`schematicView` / `pcbView` 一个字不碰 ✓。
"""
import re
import sys
import zipfile

BOARD_MI = "5785"
DCOL = -2                       # col15 → col13（2 列 = 18 单位 ✓）
OLD = ("pin15J", "pin15Z")
NEW = ("pin13J", "pin13Z")
JMP = "Wire90018131"            # 13G → 15G


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def find_instance(text, title):
    for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S):
        if "<title>%s</title>" % title in m.group(0):
            return m
    return None


def drop_instance(text, title):
    m = find_instance(text, title)
    if m is None:
        raise SystemExit("找不到实例 %s" % title)
    end = m.end()
    while end < len(text) and text[end] in "\r\n":
        end += 1
    return text[:m.start()] + text[end:]


def board_block(text):
    m = re.search(r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>',
                  text, re.S)
    if m is None:
        raise SystemExit("找不到板件实例")
    return m


def board_drop_connect(bblk, hole, mi):
    """删掉"某孔里接的某实例"这条 connect；孔条目空了就整块收掉 ✓"""
    anchor = 'connectorId="%s" layer="breadboardbreadboard"' % hole
    if anchor not in bblk:
        return bblk
    i = bblk.index(anchor)
    j = bblk.index("</connector>", i) + len("</connector>")
    seg = re.sub(r'<connect connectorId="connector\d+" modelIndex="%s" layer="[^"]*"/>' % mi,
                 "", bblk[i:j])
    bblk = bblk[:i] + seg + bblk[j:]
    return re.sub(r'[ \t]*<connector connectorId="pin\d+[A-Z]" layer="breadboardbreadboard">'
                  r'\s*<geometry[^>]*/>\s*<connects>\s*</connects>\s*</connector>\s*', "", bblk)


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    m = find_instance(text, "R6")
    if m is None:
        raise SystemExit("找不到 R6")
    rblk = m.group(0)
    if ('connectorId="%s"' % NEW[0]) in rblk:
        raise SystemExit("看起来已经挪过了（已经是 %s）" % NEW[0])

    tr = re.search(r'<transform m11="([^"]+)" m12="([^"]+)" m13="([^"]+)" '
                   r'm21="([^"]+)" m22="([^"]+)" m23="([^"]+)" m31="([^"]+)" m32="([^"]+)"',
                   rblk)
    if tr is None:
        raise SystemExit("R6 的 breadboardView 里没有 transform")
    m31 = float(tr.group(7)) + DCOL * 9.0
    nblk = rblk.replace(
        tr.group(0),
        '<transform m11="%s" m12="%s" m13="%s" m21="%s" m22="%s" m23="%s" '
        'm31="%s" m32="%s"'
        % (tr.group(1), tr.group(2), tr.group(3), tr.group(4), tr.group(5), tr.group(6),
           num(m31), tr.group(8)), 1)
    for old, new in zip(OLD, NEW):
        if ('connectorId="%s"' % old) not in nblk:
            raise SystemExit("R6 里找不到孔 %s" % old)
        nblk = nblk.replace('connectorId="%s"' % old, 'connectorId="%s"' % new)
    text = text.replace(rblk, nblk)

    # 板件里那根跳线的两条孔回指删掉（★ R6 的两个孔不在板件里声明，不用改 ✓）
    bm = board_block(text)
    bblk = bm.group(0)
    nb = bblk
    for hole in ("pin13G", "pin15G"):
        nb = board_drop_connect(nb, hole, int(JMP[4:]))
    text = text.replace(bblk, nb)
    text = drop_instance(text, JMP)

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("R6 : %s/%s -> %s/%s（左移 %d 列 = %s 单位）"
          % (OLD[0], OLD[1], NEW[0], NEW[1], -DCOL, num(DCOL * 9.0)))
    print("删跳线 %s（连同 pin13G / pin15G 两条孔回指）⇒ 写出 %s" % (JMP, out))
    return 0


sys.exit(main(sys.argv[1:]))
