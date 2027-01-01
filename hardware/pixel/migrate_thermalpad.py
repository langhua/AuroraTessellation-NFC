# -*- coding: utf-8 -*-
r"""把 `ThermalPad-QFN20` 的实例从 **`TH1` 迁到 `HS_U1`**，并把脚位跟上新符号 ✓

用法: py -3.13 migrate_thermalpad.py <in.fzz> <out.fzz>

**为什么要迁**（2027-01-02 用户定，照 TI 的位号口径「前缀_归属元件号」：
eeworld 帖《见过么？原理图图中散热器符号表示》里的 `HS_M1` = M1 的散热器）：
  ① 位号 `TH1` → **`HS_U1`**（`HS` = Heatsink / 散热盘，`U1` = 它服务的芯片）——
     库件 `ThermalPad-QFN20` 的 `<label>` 也已由 `TH` 改 `HS` ✓；
  ② 库件的**原理图符号换了**：原来是「短引线 + 圆点」(`图标 0.35,6` ⇒ k=1)，
     现在是「8×8 方盘 + 3×3 过孔点 + 向下的引脚」(`terminal 6,13` ⇒ k=1)；
     ⇒ 脚在**用户坐标**里从 `(0.35, 6)` 变成 `(6, 13)`
     ⇒ 实例 `geometry` 要平移 `-(5.65, 7)`（`409.15,239.7 → 403.5,232.7`）**脚就还在 (409.5,245.7)** ✓
        —— 原理图上那根 GND 线一个字都不用改 ✓；
  ③ 位号块跟着挪：新本体盒 = `(405.5,233.7)→(413.5,245.7)`（原来的文字正好压在上面 ✗）
     ⇒ 搬到**本体正上方、水平居中**（`x=389.52, y=216.5`：盒 `389.52,217.75→429.48,232.5`，
        离本体 1.2 单位的净距 ✓）；`xOffset/yOffset` 同步（相对 geometry 算）✓。

★ 只动 `schematicView`（PCB 视图的摆位/铜块不受影响 ✓）；只有 **实例标题** 两边都改。
★ 认门很硬：几何不是 `(409.15,239.7)` / 标题不是 `TH1` 就报错退出 —— 免得把别的东西改了 ✗。
"""
import io
import re
import sys
import zipfile

OLD_TITLE = "TH1"
NEW_TITLE = "HS_U1"
MI = "91000010"                 # 该实例的 modelIndex
OLD_GEO = (409.15, 239.7)
NEW_GEO = (403.5, 232.7)        # = OLD_GEO −(5.65, 7)：脚 (0.35,6)→(6,13) 的补偿
NEW_LBL = (389.52, 216.5)       # 位号块左上角（正上方居中）
NEW_OFF = (-13.98, -16.2)       # = NEW_LBL − NEW_GEO


def main(argv):
    src, out = argv[0], argv[1]
    zin = zipfile.ZipFile(io.BytesIO(open(src, "rb").read()))
    items = [(i.filename, zin.read(i.filename), i.date_time, i.compress_type)
             for i in zin.infolist()]
    fz_name, raw = next((n, d) for n, d, _, _ in items if n.endswith(".fz"))
    text = raw.decode("utf-8")

    i = text.index("<instance", text.index('modelIndex="%s"' % MI) - 200)
    j = text.index("</instance>", i)
    blk = text[i:j]
    assert "ThermalPad-QFN20" in blk, "mi %s 不是 ThermalPad-QFN20 ✗" % MI

    # ① 位号
    m = re.search(r"<title>([^<]*)</title>", blk)
    assert m and m.group(1) == OLD_TITLE, "标题是 %r、不是 %s ✗" % (m and m.group(1), OLD_TITLE)
    blk = blk[:m.start(1)] + NEW_TITLE + blk[m.end(1):]

    # ② schematicView 的 geometry（只改这一处：别的视图的 geometry 不动）
    sv = blk.index("<schematicView")
    se = blk.index("</schematicView>", sv)
    part = blk[sv:se]
    mg = re.search(r'(<geometry z="[\d.]+" x=")(-?[\d.]+)(" y=")(-?[\d.]+)(")', part)
    assert mg, "schematicView 里没有 geometry ✗"
    gx, gy = float(mg.group(2)), float(mg.group(4))
    assert abs(gx - OLD_GEO[0]) < 0.01 and abs(gy - OLD_GEO[1]) < 0.01, \
        "geometry 是 (%.3f,%.3f)、不是 (%.2f,%.2f) —— 这版已迁过/被挪过 ✗" % (gx, gy, *OLD_GEO)
    part = (part[:mg.start(2)] + ("%g" % NEW_GEO[0]) + part[mg.end(2):mg.start(4)]
            + ("%g" % NEW_GEO[1]) + part[mg.end(4):])

    # ③ 位号块（`<titleGeometry …>` 里还挂着 `<displayKey>`，所以只改开始标签的属性）
    mt = re.search(r'<titleGeometry([^>]*)>', part)
    assert mt, "schematicView 里没有 titleGeometry ✗"
    attrs = mt.group(1)
    for key, val in (("x", NEW_LBL[0]), ("y", NEW_LBL[1]),
                     ("xOffset", NEW_OFF[0]), ("yOffset", NEW_OFF[1])):
        attrs, n = re.subn(r'(\b%s=")[-.\d]+(")' % key, r"\g<1>%g\2" % val, attrs)
        assert n == 1, "titleGeometry 的 %s 属性不是 1 个 ✗" % key
    part = part[:mt.start()] + "<titleGeometry%s>" % attrs + part[mt.end():]
    blk = blk[:sv] + part + blk[se:]
    text = text[:i] + blk + text[j:]

    body = text.encode("utf-8")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for n, d, dt, ct in items:
            zi = zipfile.ZipInfo(n, date_time=dt)
            zi.compress_type = ct or zipfile.ZIP_DEFLATED
            zo.writestr(zi, body if n == fz_name else d)
    print("  %s → %s ｜ schematic geometry (%.2f,%.2f) → (%.2f,%.2f)（脚仍是 (409.5,245.7) ✓）"
          % (OLD_TITLE, NEW_TITLE, gx, gy, NEW_GEO[0], NEW_GEO[1]))
    print("  位号块 → x=%.2f y=%.2f（xOffset=%.2f yOffset=%.2f）" % (NEW_LBL[0], NEW_LBL[1], *NEW_OFF))
    print("⇒ 写出 %s（%d 个条目）" % (out, len(items)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
