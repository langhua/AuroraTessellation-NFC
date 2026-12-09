# -*- coding: utf-8 -*-
r"""把台架图的 `D4` 从 **`BAT54S-Ada7510`（KL4）** 换成 **`BAT54-Ada7510`（KL1）** —— 接线一个字不动 ✓

用法: py -3.13 -u swap_d4_bat54_ada.py <in.fzz> <out.fzz>

**为什么能直接换** ✓（两个转接小板是同一个模子做的 ✓）：

```
BAT54S-Ada7510（双串联，KL4）：  1 = A1     2 = K2      3 = 中点（K1+A2）
BAT54-Ada7510 （单管，KL1）  ：  1 = A      2 = n.c.    3 = K
```

我们这只钳位要的是 **`RC →|>|→ 5V`（阳极接 `RC`、阴极接 5 V）** ✓：

| 落点（不动 ✓）| 旧 `BAT54S-Ada7510` | 新 `BAT54-Ada7510` | 结果 |
|---|---|---|---|
| `pin29F` → `RC`（`connector0`）| **A1** | **A** | ✓ 阳极仍在 `RC` 上 |
| `pin31F` → `5V`（`connector2`）| **中点** | **K** | ✓ 阴极仍在 5 V 上，钳位方向不变 ✓ |
| `pin30F` = `bus30F-J` = 5 V（`connector1`）| **K2** | **n.c.** | ⚠ 这只脚现在**空着** ✓（`BAT54` 的 pin2 本来就是 n.c. ✓）|

★ **只改实例的身份**（`moduleIdRef` / `path` / `part number` / `package` / `family`）＋ 去掉
  `flippedSMD`（SMD 件才要的旗标 ⇒ 留着 Fritzing 会把丝印镜像过来 ✗），
  **几何、孔名、导线一律不动** ✓（两个件的面包板锚点逐字节相同 ✓ 实测 `(4.284, 4.5)` 等）。
★ `connector1`（n.c.）仍插在 `pin30F` —— 那颗孔属 `bus30F-J` = **5 V** ⚠ 但 n.c. 脚**内部
  跟谁都不通** ✓ ⇒ 电气上等于悬空 ✓（`BAT54` 的 pin2 就是"什么都不接"，插哪儿都不会错 ✓）。
  ⇒ `pixel_bench_nets.py` 里 `D4.connector1` 本来就不在任何网里 ✓（`EXPECT` 一个字不用改 ✓）。
"""
import re
import sys
import zipfile

TITLE = "D4"
OLD_ID, NEW_ID = "BAT54S-Ada7510", "BAT54-Ada7510"
OLD_PROPS = {"family": "breakout board", "part number": OLD_ID,
             "package": "SOT-23 on 7.5 x 10 mm carrier"}
NEW_PROPS = {"family": "Diode", "part number": NEW_ID,
             "package": "SOT-23 on 7.5 x 10 mm carrier"}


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
    if OLD_ID not in blk:
        raise SystemExit("`%s` 现在不是 `%s` ✗" % (TITLE, OLD_ID))

    new = blk.replace('moduleIdRef="%s"' % OLD_ID, 'moduleIdRef="%s"' % NEW_ID)
    new = new.replace('/%s.fzp"' % OLD_ID, '/%s.fzp"' % NEW_ID)
    for k, v in NEW_PROPS.items():
        new = re.sub(r'<property name="%s" value="[^"]*" />' % re.escape(k),
                     '<property name="%s" value="%s" />' % (k, v), new)
    # `flippedSMD`：属性与 property 两处都去掉 ✓（Fritzing 会照它把丝印镜像过来 ✗）
    new = new.replace(' flippedSMD="true"', "")
    new = re.sub(r'[ \t]*<property name="flippedSMD" value="[^"]*" />\n', "", new)
    if "flippedSMD" in new:
        raise SystemExit("`flippedSMD` 没清干净 ✗")
    text = text[:ms[0].start()] + new + text[ms[0].end():]

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("`%s`：%s（KL4）→ **%s（KL1）** ✓" % (TITLE, OLD_ID, NEW_ID))
    print("  接线不动：`connector0`=`RC`（A ✓）、`connector2`=`5V`（K ✓）、`connector1`=n.c.（空 ✓）")
    print("  顺手去掉 `flippedSMD` ✓（不然 Fritzing 把丝印镜像过来 ✗）")
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
