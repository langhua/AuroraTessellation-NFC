# -*- coding: utf-8 -*-
r"""`SOT-23` 转接小板的**丝印 1/2 是反的** —— 按实物把 `D4` 的三只脚重新落到孔上

用法: py -3.13 -u fix_d4_mirror.py <in.fzz> <out.fzz>

**用户 2026-12-08 量实物发现**：转接板丝印左→右是 **`1 3 2`**，而第一版元件图照图纸画成了 `2 3 1`
⇒ **pad 1 和 pad 2 的位置是镜像的** ✗。后果不是"图不好看"，是**钳位管接反**：

| 位置 | 图上一贯以为 | **实物其实** | 电气后果 |
|---|---|---|---|
| `pin31F`（`bus31F-J`，接 `RC` 那根线）| pad 1 = `A1` | **pad 2 = `K2`** | ✗ |
| `pin30F`（`bus30F-J`，= `5V`）| pad 3 = 中点 `K1+A2` | pad 3 ✓ 对 | — |
| `pin29F`（`bus29F-J`，空着）| pad 2 = `K2` | **pad 1 = `A1`** | ✗ |

⇒ 实际接成 `A2`(**5V**) → `K2`(**RC**)：**D2 正偏，5 V 经 D2 给 `C1` 充电** ⇒ `RC` 节点被钉到
  ≈5 V − 0.3 V ⇒ ADC 满码 **4092**、p-p 只有几 mV ✓✓（`_work/la/capture.sr` 实测：4088…4092，p-p 5 mV）
  —— 这就是"灯一直是暖白、检不到场"的**根因** ✓（`data-acquisition.md` §10.21）。

**改法**（不动实物，只改图 ✓ —— 实物那块板不用挪，只把一根跳线挪一格）：

1. 元件库 `SOT23-Adapter-7510` 重新生成：丝印/焊盘编号改成 `1 3 2`（`connector0`=左、`connector1`=右）
   ⇒ 本例里 `D4.connector0`（pad1 = `A1`，接 `RC`）自动落到**左边**那个位置（`pin29F`）；
2. `D4` 实例：`pin29F` ↔ `pin31F` 对调（= 两只脚换位置）；
3. `RC` 那根跳线 `Wire90018122`：起点 `pin31G` → **`pin29G`**（同一块铜片 `bus29F-J` ✓），终点 `pin27A` 不动；
4. 板件的孔声明同步对调。

改完的电气关系 ✓：`pin29F`+`pin29G` = `A1` + `RC` 跳线 ⇒ `RC` ✓；
`pin30F` = 中点 ⇒ `5V`（`D1` 把 `RC` 钳在 5 V 以内 ✓）；`pin31F` = `K2` **独占一条 bus，悬空** ✓。
"""
import re
import sys
import zipfile

D4_MI = "90015689"
WIRE = "Wire90018122"
SWAP = {"pin29F": "pin31F", "pin31F": "pin29F"}     # 两只脚换位置
WIRE_FROM, WIRE_TO = "pin31G", "pin29G"             # 跳线起点挪一格（同 bus ✓）


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    items = [(i, z.read(i.filename)) for i in z.infolist()]
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    text = z.read(name).decode("utf-8")

    blocks = {m.group(0) for m in re.finditer(r"[ \t]*<instance\b.*?</instance>", text, re.S)}

    # ① D4 实例：两只脚换位置（面包板 ＋ 原理图里的跨视图 glue 一起换 ✓）
    d4 = [b for b in blocks if "<title>D4</title>" in b][0]
    if 'connectorId="pin29F"' not in d4 or 'connectorId="pin31F"' not in d4:
        raise SystemExit("D4 里找不到 pin29F/pin31F —— 是不是已经改过了？")
    tmp = "\x00SWAP\x00"
    nd4 = d4.replace('connectorId="pin29F"', 'connectorId="%s"' % tmp)
    nd4 = nd4.replace('connectorId="pin31F"', 'connectorId="pin29F"')
    nd4 = nd4.replace(tmp, "pin31F")        # ★ tmp 已经在 `connectorId="…"` 里 ⇒ 只换名字 ✓
    text = text.replace(d4, nd4, 1)

    # ② 板件：`pin29F` / `pin31F` 上登记的 `D4` 脚号跟着对调
    board = [m.group(0) for m in re.finditer(
        r'<instance [^>]*moduleIdRef="Breadboard-[^"]*"[^>]*>.*?</instance>', text, re.S)][0]
    nb = board
    for hole, cid in (("pin29F", "connector1"), ("pin31F", "connector0")):
        old = ('<connector connectorId="%s" layer="breadboardbreadboard">' % hole)
        i = nb.index(old)
        j = nb.index("</connector>", i)
        seg = nb[i:j]
        new_cid = "connector0" if cid == "connector1" else "connector1"
        assert ('connectorId="%s" modelIndex="%s"' % (cid, D4_MI)) in seg, "板件 %s 上不是 %s ✗" % (hole, cid)
        nb = nb[:i] + seg.replace('connectorId="%s" modelIndex="%s"' % (cid, D4_MI),
                                  'connectorId="%s" modelIndex="%s"' % (new_cid, D4_MI)) + nb[j:]
    text = text.replace(board, nb, 1)

    # ③ `RC` 跳线：起点 pin31G → pin29G（终点 pin27A 不动 ⇒ x2/y2 跟着改）
    w = [b for b in blocks if "<title>%s</title>" % WIRE in b][0]
    g = re.search(r'<geometry (?=[^>]*wireFlags)[^>]*/>', w).group(0)
    x = float(re.search(r'\bx="([-\d.]+)"', g).group(1))
    y = float(re.search(r'\by="([-\d.]+)"', g).group(1))
    x2 = float(re.search(r'\bx2="([-\d.]+)"', g).group(1))
    y2 = float(re.search(r'\by2="([-\d.]+)"', g).group(1))
    nx = x - 18.0                                   # 31G(288,90) → 29G(270,90) = 往左 2 格
    ng = re.sub(r'\bx="[-\d.]+"', 'x="%s"' % num(nx), g, count=1)
    ng = re.sub(r'\bx2="[-\d.]+"', 'x2="%s"' % num(x + x2 - nx), ng, count=1)
    nw = w.replace(g, ng, 1).replace('connectorId="%s"' % WIRE_FROM, 'connectorId="%s"' % WIRE_TO, 1)
    text = text.replace(w, nw, 1)

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == name:
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("D4 : pin29F <-> pin31F（pad1 = A1 现在在 pin29F ✓、pad2 = K2 独占 pin31F ✓）")
    print("%s：起点 (%s,%s) → (%s,%s)（终点 (%s,%s) = pin27A 不动 ✓）"
          % (WIRE, num(x), num(y), num(nx), num(y), num(nx + (x + x2 - nx)), num(y + y2)))
    print("⇒ 写出 %s" % out)
    return 0


sys.exit(main(sys.argv[1:]))
