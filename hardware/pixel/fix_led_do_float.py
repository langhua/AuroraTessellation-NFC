# -*- coding: utf-8 -*-
r"""把台架图里 `LED2`（WS2812B-1010）的 **DO 脚从 `pin38F` 断开**（悬空不插）

用法: `py -3.13 -X utf8 fix_led_do_float.py <in.fzz> <out.fzz>`

★ 为什么（2026-12-21 实测 ✓）
`LED2` 的 4 只脚：`connector0=DO@pin38F`、`connector1=GND@pin38E`、
`connector2=DI@pin40E`、`connector3=VDD@pin40F`。
`pin38F` 与 `pin38J`（`J1.3` = 链 DATA）**同属 38 列 `F–J` 那一条铜片** ⇒
`DO`（数据输出，空闲输出低）把整条 DATA 线**一直压在 0 V** ✗：
  · 主控 `get_pulse()` 量到上限 ⇒ 读数永远 `FF×8`（= 屏上假模板）✗
  · 节点 `PC1` 也永远读不到帧 ⇒ 从不被 ENUM ✗
  · 万用表（节点单独上电）`J1.3` 对 GND = **0.267 V**（本该 ≈ 5 V）✗
（逻辑分析仪 7 次连抓 ＋ 断 `J3.3` 对照，已把 UART 波特率、`IN_PU`+`BSHR`、PD2 接力排掉 ✓）

★ 为什么**是"断开 DO"**而不是"把灯挪走"（116 上试过 ✗）
`LED2` 本体 2.4 列宽（`cols 37.8…40.2`）、脚必须跨中缝落在 `(c, c+2)` 两列的 `E/F` 孔里 ⇒
可选的只有 `(1,3)…(7,9)`（全在 `L1` 线圈底下 ✗）、`(41,43)`（压住 `R7` `cols 41.5…42.5`
＋ `LINK1` `42.8…` ✗）、`(49,51)`（`LINK1`…`LA0` 之间只剩 1.3 列 ✗）—— 没地方放 ✓。
`DO` 是**级联输出**，本设计不用它 ⇒ 物理上**把这只脚拔出来别插**就完事（其余一个不动 ✓）。

★ 改动（4 处，都是"删一条连接"）
1. `LED2` 面包板/原理图视图里 `connector0` 的 `pin38F` 连接 → 删（`connects` 留空 = 悬空 ✓）
2. 面包板（`modelIndex=5785`）两个视图里 `pin38F` 上"接 `LED2.connector0`"的记录 → 删
   （那条孔上没别的东西 ⇒ 整个 `<connector>` 也删掉 ✓ 没用的孔不留记录 ✓）
"""
import re
import sys
import zipfile

LED_MI = "90010720"
BOARD_MI = "5785"
HOLE = "pin38F"

CONN_RE = (r'<connector connectorId="%s" layer="breadboardbreadboard">\s*'
           r'<geometry x="[^"]*" y="[^"]*" />\s*<connects>(.*?)</connects></connector>')


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    fzname = [n for n in z.namelist() if n.endswith(".fz")][0]
    t = z.read(fzname).decode("utf-8")

    # ── ① LED2：connector0 不再接 pin38F
    m = re.search(r'<instance [^>]*modelIndex="%s"[^>]*>' % LED_MI, t)
    ls, le = m.start(), t.find("</instance>", m.start()) + len("</instance>")
    led = t[ls:le]
    pat = r'[ \t]*<connect connectorId="%s" modelIndex="%s"[^>]*/>' % (HOLE, BOARD_MI)
    hits = re.findall(pat, led)
    if len(hits) != 2:
        raise SystemExit("✗ LED2 里 pin38F 的连接有 %d 条（应 2 条：面包板＋原理图）✗" % len(hits))
    led = re.sub(pat + r'[ \t]*\n', "", led)
    t = t[:ls] + led + t[le:]

    # ── ② 面包板（5785）：pin38F 上那条记录删掉；没了就整个孔连 <connector> 一起删
    m = re.search(r'<instance [^>]*modelIndex="%s"[^>]*>' % BOARD_MI, t)
    bs, be = m.start(), t.find("</instance>", m.start()) + len("</instance>")
    blk = t[bs:be]
    n = 0
    for vname in ("breadboardView", "schematicView"):
        v = re.search(r'<%s.*?</%s>' % (vname, vname), blk, re.S)
        if not v:
            raise SystemExit("✗ 面包板件里没有 %s ✗" % vname)
        seg = v.group(0)
        mm = re.search(CONN_RE % HOLE, seg, re.S)
        if not mm:
            raise SystemExit("✗ %s 视图里没有孔 %s 的记录 ✗" % (vname, HOLE))
        body = mm.group(1)
        assert "modelIndex=\"%s\"" % LED_MI in body, "✗ %s 上那条记录不是 LED2 ✗" % HOLE
        rest = re.sub(r'<connect [^>]*modelIndex="%s"[^>]*/>' % LED_MI, "", body)
        if rest.replace(" ", ""):
            raise SystemExit("✗ %s 的 %s 上还有别的记录（%r）⇒ 只删 LED2 那条，不动别的 ✗"
                             % (vname, HOLE, rest))
        seg = seg[:mm.start()] + seg[mm.end():]          # 整个 <connector> 拿掉
        blk = blk.replace(v.group(0), seg)
        n += 1
    t = t[:bs] + blk + t[be:]

    items = [(i, z.read(i.filename)) for i in z.infolist()]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == fzname:
                data = t.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)

    print("✓ LED2.DO（connector0）不再接 %s：LED2 里删 2 条、面包板里删 %d 条（孔 %s 整个空出来 ✓）"
          % (HOLE, n, HOLE))
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
