# -*- coding: utf-8 -*-
r"""把台架图的 `C4` 从 **`Cap-Adapter-SOT23-10`（254 pF）** 换成 **`Cap-Adapter-SOT23-10-190pF`（190 pF）**。

用法: py -3.13 -u swap_c4_190p.py <in.fzz> <out.fzz>

**为什么能直接换** ✓：两件是同一个模子生成的（`svg/Cap-Adapter-SOT23-10{-190pF}/gen_part.py`），
几何、10 个过孔、10 个连接器**逐字节相同** ⇒ 孔名、导线、`pixel_bench_nets.py` 的 `EXPECT` 全不用改 ✓。

**换的是什么**（2026-12-10 台架实测定的值，见 `bench-instruments.md` §B2c-9）：
`L = 0.695 µH`（四种电容、四次读数互差 1%）、`D3` 自己 ≈10.3 pF
⇒ `C4` 目标 ≈188 pF ⇒ 手上 `160 ∥ 30 = 190 pF` 实测 `f0 = 13.48 MHz`（13.56 处只损 0.3 dB）。

★ **只改实例的身份**（`moduleIdRef` / `path` / `capacitance` / `composition` / `part number` /
  `package`），几何与连线一个字不动 ✓。
"""
import re
import sys
import zipfile

TITLE = "C4"
OLD_ID, NEW_ID = "Cap-Adapter-SOT23-10", "Cap-Adapter-SOT23-10-190pF"
NEW_PROPS = {"capacitance": "190 pF",
             "composition": "160 pF + 30 pF",
             "part number": NEW_ID,
             "package": "0603 on 10.16 x 12.7 mm carrier"}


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
    if NEW_ID in blk:
        raise SystemExit("`%s` 已经是 `%s` 了 ✓（不用再换）" % (TITLE, NEW_ID))
    if OLD_ID not in blk:
        raise SystemExit("`%s` 现在不是 `%s` ✗" % (TITLE, OLD_ID))

    new = blk.replace('moduleIdRef="%s"' % OLD_ID, 'moduleIdRef="%s"' % NEW_ID)
    new = new.replace('/%s.fzp"' % OLD_ID, '/%s.fzp"' % NEW_ID)
    for k, v in NEW_PROPS.items():
        pat = r'<property name="%s" value="[^"]*" */>' % re.escape(k)
        if not re.search(pat, new):
            raise SystemExit("实例里没有 `%s` 这条 property ✗" % k)
        new = re.sub(pat, '<property name="%s" value="%s"/>' % (k, v), new)
    text = text[:ms[0].start()] + new + text[ms[0].end():]

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("`%s`：%s（254 pF）→ **%s（190 pF）** ✓" % (TITLE, OLD_ID, NEW_ID))
    print("  几何 / 孔名 / 导线一律不动 ✓（两件锚点逐字节相同 ⇒ 落点与连线不变 ✓）")
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
