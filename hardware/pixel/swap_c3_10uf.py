# -*- coding: utf-8 -*-
r"""把台架图的 `C3` 从 **100 µF** 换成 **10 µF**（2026-12-18 用户定 ✓）

用法: py -3.13 -u swap_c3_10uf.py <in.fzz> <out.fzz>
      ⇒ `pixel-breadboard115.fzz` → `pixel-breadboard116.fzz`

★ 为什么换 ✓（用户实测：100 µF → 33 µF，**断电（无源感应）亮灯灵敏度变好**）
`C3` 是 `5V` 轨上的储能/去耦（跨 `pin55Y` / `pin55Z`）。无源时线圈经 `D4` 把能量灌进 `5V` 轨，
MCU 要 `VDD ≥ 2.7 V` 才起来 ⇒ 要攒 `E = ½·C·V²`：

| `C3` | 攒到 2.7 V 要的能量 | 和一包（手机 NFC）能量 0.25–0.4 mJ 比 |
|---|---|---|
| 100 µF | 0.365 mJ | 一包不够 ⇒ 只有贴很近（0.7–1 cm）才亮 |
| 33 µF | 0.120 mJ | 一包就够 ✓（用户实测灵敏度变好 ✓）|
| **10 µF** | **0.036 mJ** | ✓ 更灵敏（这次换这个）|

★ 最小值的三条约束（反过来算 ✓）：
1. **无源 hold-up**：`t = C·(V_pk − 2.7 V)/I`（`V_pk` 取 `D4` 钳位 ≈5.3 V、`I ≈ 10.5 mA`
   = MCU 1–1.8 mA + 灯 16% 亮度 ≈9 mA）⇒ 10 µF ≈ **2.6 ms**（33 µF 8.6 ms、2.2 µF 0.57 ms ✗）；
2. **有源 LED 60 mA 阶跃**（`Vref = VDD` ⇒ 10 bit 下 1 LSB = 4.88 mV）：
   10 µF ⇒ 跌落 ≈ **6 mV ≈ 1.2 LSB** ✓（33 µF 1.9 mV、4.7 µF 13 mV 压线、2.2 µF 27 mV ✗）；
3. **电解容差 −20%**（＋老化/低温）⇒ 标称要留 ≥1.5×。

⇒ **硬下限 2.2 µF ／ 工程下限 10 µF**（这次取 10 µF ✓，原来 33 µF 也很好）
★ 别再往上抬钳位：强场时 `5V` 轨被 `D4` 钳在 ≈5.3 V ⇒ 离 `WS2812B`/`CH213` 的绝对最大 5.5 V
   只剩 0.2 V 余量 ⚠（与"减小 C"是两件事 ✓）。
★ 只改属性值（`capacitance` `100 µF` → `10 µF`）⇒ 摆位/网表一个字不动 ✓（`bb_probe` 仍 15/15 ✓）。
"""
import re
import sys
import zipfile

TITLE = "C3"
OLD, NEW = "100 µF", "10 µF"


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
    old_prop = '<property name="capacitance" value="%s" />' % OLD
    if old_prop not in blk:
        raise SystemExit("`%s` 现在不是 `%s` ✗" % (TITLE, OLD))
    new = blk.replace(old_prop, '<property name="capacitance" value="%s" />' % NEW)
    text = text[:ms[0].start()] + new + text[ms[0].end():]

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("✓ `%s`：**%s → %s**（`5V` 轨储能；无源灵敏度变好 ✓、有源跌落仍 ≈1.2 LSB ✓）"
          % (TITLE, OLD, NEW))
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
