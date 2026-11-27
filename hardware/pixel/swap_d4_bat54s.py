# -*- coding: utf-8 -*-
r"""`D4` 从 **`BAT54`（KL1）** 换成 **`BAT54S`（KL4，双串联）** —— **接线一个字不动** ✓

用法: py -3.13 -u swap_d4_bat54s.py <in.fzz> <out.fzz>

**为什么能直接替** ✓（用户 2026-11-27：「只找到 BAT54S，能不能不变接线替掉？」）：

```
BAT54 （单管，KL1）      1 = A           2 = n.c.      3 = K
BAT54S（双串联，KL4）    1 = A1          2 = K2        3 = K1+A2（中点）
```

我们这只钳位要的是 **`A→|>|→K`、阴极接 5 V** ✓：

| 落点（不变 ✓）| 旧 `BAT54` | 新 `BAT54S` | 结果 |
|---|---|---|---|
| `pin29E` → RC | **A** | **A1** | ✓ D1 就是那只钳位（`RC → 5 V`）|
| `pin30F` = `bus30F-J` = 5 V | **K** | **K1+A2**（中点）| ✓ D1 阴极仍在 5 V 上，钳位方向不变 ✓ |
| `pin30E` = `bus30A-E`（空 bus）| **n.c.** | **K2** | ✓ 悬空 ⇒ D2 没有回路、不导通也不往 `RC` 漏 ✓ |

★ **`pin2`（`K2`）绝不能接 GND** ✗ —— D2 是 `pin3(5V) → pin2` 正向，一碰地就是把 5 V
  经二极管硬短到地 ✗。图上它落在 `bus30A-E` 那条**空 bus** 上 ✓（与 `RC` 的 `bus29A-E`
  是两条不同的铜片 ✓）。
★ 连接器号**完全对应**（0 = A/A1、1 = NC/K2、2 = K/中点）⇒ `EXPECT` 里的
  `D4.connector0`（`RC`）/`D4.connector2`（`5V`）**一个都不用改** ✓；
  挂在 A、K 上的那 10 条 legacy 线也照旧 ✓。
★ 只改实例的**身份**（`moduleIdRef` / `path` / `part number`）✗，几何、孔名、导线一律不动 ✓。
"""
import re
import sys
import zipfile

OLD_ID, NEW_ID = "BAT54_SOT23_1", "BAT54S_SOT23_1"


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    m = None
    for cand in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S):
        if "<title>D4</title>" in cand.group(0):
            m = cand
            break
    if m is None:
        raise SystemExit("找不到 D4")
    blk = m.group(0)
    if ('moduleIdRef="%s"' % NEW_ID) in blk:
        raise SystemExit("D4 已经是 %s" % NEW_ID)
    if ('moduleIdRef="%s"' % OLD_ID) not in blk:
        raise SystemExit("D4 不是 %s —— 先看清楚是什么再换" % OLD_ID)

    nb = blk.replace('moduleIdRef="%s"' % OLD_ID, 'moduleIdRef="%s"' % NEW_ID)
    nb = nb.replace("%s.fzp" % OLD_ID, "%s.fzp" % NEW_ID)
    nb, n = re.subn(r'(<property name="part number" value=")BAT54(")',
                    r"\g<1>BAT54S\g<2>", nb)
    if n != 1:
        raise SystemExit("part number 属性没改到（命中 %d 次）" % n)
    text = text.replace(blk, nb)

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("D4 : BAT54(KL1) -> BAT54S(KL4)；连接器 0=A1 / 1=K2 / 2=中点（落点不变 ✓）")
    print("⇒ 写出 %s" % out)
    return 0


sys.exit(main(sys.argv[1:]))
