# -*- coding: utf-8 -*-
r"""把台架图的 `R6` 从 **100 kΩ** 换成 **1 MΩ**（`BR+` → `GND` 的泄放，2026-12-14 用户定 ✓）

用法: py -3.13 -u swap_r6_1meg.py <in.fzz> <out.fzz>

★ 为什么换 ✓
`R6` 的静态负载 = `BR+ / R6`（2 V 时 2 V/100 kΩ = **20 µA**）。弱场（手机 2 cm）整流出来才几十 µA
⇒ 大半被它吃掉。换 1 MΩ ⇒ 负载降到 **1/10**、`C3`(100 µF) 的放电时间常数从 10 s 拉到 **100 s**
（无源"寄生供电"时能量留得住 ✓）。

★ 代价（都可接受 ✓）
1. **无场基线抬高**：`D4` 漏电 50 nA × 1 MΩ ≈ **50 mV**（原 5 mV）——仍 ≪ 500 mV 门限，
   而且固件的零点跟踪（下跟 1/4）会把它压成 `exc ≈ 0` ✓
2. **读数整体抬高 5–15%**（负载轻 ⇒ `BR+` 更高）⇒ **2 cm 的 `exc` 会从 ≈1276 mV 往上走**，
   需要重测一次基准 ✓（门限/档位**不用改** ✓）

★ 不改固件 ✓（用户定）：`R6` 只治 20 µA 级漏电，**治不了 mA 级启动电流** ⇒
  手机 2 cm 仍然不会让未上电的板子亮 ✗（要那样得改固件"闪一下就睡"或加纳安级比较器）
"""
import re
import sys
import zipfile

TITLE = "R6"
OLD, NEW = "100k", "1M"


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    ms = [m for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S)
          if "<title>%s</title>" % TITLE in m.group(0)]
    if len(ms) != 1:
        raise SystemExit("找不到唯一的 `%s` ✗（%d 个）" % (TITLE, len(ms)))
    blk = ms[0].group(0)
    if '<property name="resistance" value="%s" />' % OLD not in blk:
        raise SystemExit("`%s` 现在不是 `%s` ✗" % (TITLE, OLD))
    new = blk.replace('<property name="resistance" value="%s" />' % OLD,
                      '<property name="resistance" value="%s" />' % NEW)
    text = text[:ms[0].start()] + new + text[ms[0].end():]

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("✓ `%s`：%s → **%s**（`BR+`→`GND` 泄放；静态负载降到 1/10，C3 放电 τ 10 s → 100 s）"
          % (TITLE, OLD, NEW))
    print("★ 换完要重测 2 cm 基准（`exc` 预计比 1276 mV 高 5–15%）")
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
