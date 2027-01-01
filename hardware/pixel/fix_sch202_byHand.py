# -*- coding: utf-8 -*-
r"""`pixel-node-sch-v202_byHand.fzz`（用户 2027-01-02 手改）→ 检查后转正用的**一处小修**。

用法: py -3.13 fix_sch202_byHand.py <in_byHand.fzz> <out.fzz>
      （随后 `finalize_byhand.py <out.fzz> pixel-node-sch-v202.fzz` 补内嵌件 + 改名）

改了什么（**只动这一处**，电路 / 网表一字不动 ✓）：
  `TP4` 的**走线拐点**离它的脚只有 **6.29 单位 = 1.78 mm** ✗ —— 撞的是 `render_sch` 的
  「导线贴近不相连的引脚」闸门（门限 7.2 单位 = 2.03 mm）。那两根线是 `DATA_IN` 的
  `Wire91100125`（横段）＋ `Wire91100171`（竖段），公共拐点在 `(471.608, 105.463)`；
  `TP4` 的脚在 `(477.9, 105.3)`；`Wire91100172` 是「拐点 → TP4 脚」那一小截。
  ⇒ **`TP4` 整体往右挪 1.5 单位**（`477.55 → 479.05`，脚 → `479.4`，离拐点 **7.79 单位** ✓），
    `Wire91100172` 的 `x2` 跟着 +1.5，位号文字（`titleGeometry`）的 `x` / `xOffset` 一起 +1.5。
"""
import io
import re
import sys
import zipfile

DX = 1.5            # TP4 往右挪多少（sketch 单位；1 单位 = 1/90 in）


def _block(text, title):
    """按 `<title>X</title>` 把它的 `<instance …>…</instance>` 抠出来 → (a, b, 文本)"""
    i = text.index("<title>%s</title>" % title)
    a = text.rindex("<instance", 0, i)
    b = text.index("</instance>", i)
    return a, b, text[a:b]


def main(argv):
    src, out = argv[0], argv[1]
    zin = zipfile.ZipFile(io.BytesIO(open(src, "rb").read()))
    items = [(i.filename, zin.read(i.filename), i.date_time, i.compress_type)
             for i in zin.infolist()]
    fz_name, raw = next((n, d) for n, d, _, _ in items if n.endswith(".fz"))
    text = raw.decode("utf-8")

    # ① TP4 本体：`<geometry x>` + `<titleGeometry x / xOffset>`
    a, b, blk = _block(text, "TP4")
    m = re.search(r'(<geometry z="[\d.]+" x=")(-?[\d.]+)(" y=")', blk)
    assert m, "TP4 没有 geometry"
    x0 = float(m.group(2))
    blk = blk[:m.start(2)] + ("%g" % (x0 + DX)) + blk[m.end(2):]
    m = re.search(r'(<titleGeometry[^>]*\sx=")(-?[\d.]+)("[^>]*\sxOffset=")(-?[\d.]+)(")', blk)
    assert m, "TP4 没有 titleGeometry"
    blk = (blk[:m.start(2)] + ("%g" % (float(m.group(2)) + DX)) + blk[m.end(2):m.start(4)]
           + ("%g" % (float(m.group(4)) + DX)) + blk[m.end(4):])
    text = text[:a] + blk + text[b:]
    print("  TP4  body x %.2f → %.2f ｜ 位号 x/xOffset 同 +%.1f" % (x0, x0 + DX, DX))

    # ② 「拐点 → TP4 脚」那一小截（Wire91100172）：只改 x2
    a, b, blk = _block(text, "Wire91100172")
    pat = (r'(<geometry z="[\d.]+" x="-?[\d.]+" y="-?[\d.]+" x1="0" y1="0" '
           r'x2=")(-?[\d.]+)(" y2="-?[\d.]+" wireFlags=)')
    m = re.search(pat, blk)
    assert m, "Wire91100172 的 geometry 形状不对"
    x2 = float(m.group(2))
    blk = blk[:m.start(2)] + ("%.5f" % (x2 + DX)) + blk[m.end(2):]
    text = text[:a] + blk + text[b:]
    print("  Wire91100172 x2 %.5f → %.5f" % (x2, x2 + DX))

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
