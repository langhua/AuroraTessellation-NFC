# -*- coding: utf-8 -*-
r"""台架图 117：把 116 的 `U1` 换成 **CH32V006F8P7（TSSOP20）** 之后的**局部改线**（外科手术式，不重布全图）

★ 为什么不能直接拿 `bb_route4` 重布 ✗（2026-12-22 实测 ✓）：
  1. `TSSOP20` 的脚序 = 老 QFN20 的脚序**整体转 3 位**（`新 conn_j == 老 conn_{j-3}`），
     20 个孔位一个都没法留用 ⇒ `5V/GND/RC/DATA_IN/LED_DIN/SWIO/DATA_OUT` 全部要改落点；
  2. `bb_route4` 连**原图 116 自己**都重布不出来（`COIL_A`：`L1` 本体盖住 `col5` 全部空孔 ⇒ 硬闸门拦下 ✗）
     ⇒ 全图重布这条路在 116 上就已经不通了 ✓ ⇒ 只能**就地改线**。

★ 改什么（逐条都有实测依据 ✓）——**孔位 → 网**（新脚位）：

| 网 | 新脚位 | 老落点 | 新落点 |
|---|---|---|---|
| `5V` | `VDD` col22 上 | `pin25Y↔pin25J` | `pin22Y↔pin22J`（整根左移 3 列）|
| `GND` | `VSS` col24 上 | `pin27Z↔pin27J` | `pin24Z↔pin24J`（整根左移 3 列）|
| `RC` | `PD6` col28 上 ＋ `PD5` col29 上 | `pin29A`／`pin30A`（都在**下半**）| 换到**上半** `pin28H`／`pin29H`，走 `y=83.5` 走廊 |
| `LED_DIN` | `PC6` col26 下 | `R5.1 = pin23B` | `R5.1 = pin26B`（`R5` 右移 3 列）；`R5.2` 仍 `pin34A`（腿跟着拉长）|
| `SWIO` | `PD1` col28 下 | `pin25A`＋`D7.2 = pin25B` | `pin28A`＋`D7.2 = pin28B`（`D7` 右移 3 列）|
| `DATA_OUT` | `PD2` col29 下 | `pin26A`／`pin26B↔pin27B`／`pin27A` | `pin29A`／`pin29B↔pin30B`／`pin30A` |
| `DATA_IN` | `PC1` col21 下 | `R3.1 = pin23J` | `R3.1 = pin21A`（`R3` 挪到板子下方，`R3.2` → `pin25A`）|
| `DATA_IN_C` | （不占片上脚，停放）| `pin29H/I/J`（col29 上）| **col27 上**：`pin27H` 绕行线／`pin27I` 链线／`pin27J` = `R2.1`；下半 `pin25A/B` |

★ 两个「不改不行」的几何事实（量过 ✓）：
  · `U1` 转接板的本体框 = `x 162…256.5 / y 85.5…148.5` ⇒ **上半只剩 `H/I/J` 三行、下半只剩 `A/B` 两行**能插线；
    `C1`（`x 149…166 / y 37…77`）堵死**左**走廊、`R2`（`x 242…280 / y 67.7…76.2`）堵死**右**走廊 ⇒
    上下半之间只能从 `x≈157`（左，爬到 `y≈81` 为止）或 `x≈263…266`（右，爬到 `y≈81` 为止）绕。
  · 下半每条 bus 只有 **2 个空孔** ⇒ 一个需要 3 个端子的网（`DATA_IN_C`：`R3.2`＋`R2.1`＋链线）
    **放不进下半** ⇒ `R3.2` 留在下半（`pin25A`）、`R2.1`＋链线在上半（col27），中间一根绕行线（`pin25B → pin27H`）✓
  · 所以 `R2` 本体要**上移 4.5**（行距一半）：不然本体底边 76.2 到 `pin29H` 孔口 79.5 只剩 3.3 单位，
    链线（宽 2 单位）**挤不过去** ✗（这条是踩出来的：先试右走廊绕行 ⇒ 一头撞进 `R2` 本体 ✗）。

用法：
    py -X utf8 rework_u1_006.py <in.fzz> <out.fzz>
自检（`Doc.qc()`，写前跑，不过就不写 ✗）：XML 能解析；每条 `<connect>` 都指得到真的目标；
一个孔最多一个导线端点；`<instance>` 计数 = 原数 − 删 + 加。
（网表级的两条〔连通 / 短接〕在跑 `bb_probe` ＋ `audit_layout`，见 §9.4 ✓）
"""
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402

BOFF = (-18.0, 18.0)                 # 默认取图 116 实测值；`main()` 用 `BC.board_off(src)` 再校一遍
ROW_Y = {"Z": 9.0, "Y": 18.0, "J": 45.0, "I": 54.0, "H": 63.0, "G": 72.0, "F": 81.0,
         "E": 108.0, "D": 117.0, "C": 126.0, "B": 135.0, "A": 144.0, "X": 171.0, "W": 180.0}
C_RC = "#ef6100"
C_DLC = "#999999"

TMPL = '''<instance moduleIdRef="WireModuleID" modelIndex="%d" path=":/resources/parts/core/wire.fzp">
            <title>%s</title>
            <views>
                <breadboardView layer="breadboardWire">
                    <geometry z="%.5f" x="%s" y="%s" x1="0" y1="0" x2="%s" y2="%s" wireFlags="64"/>
                    <wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>
                    <connectors>
                        <connector connectorId="connector0" layer="breadboardWire">
                            <geometry x="0" y="0"/>
                            <connects>
                                %s
                            </connects>
                        </connector>
                        <connector connectorId="connector1" layer="breadboardWire">
                            <geometry x="0" y="0"/>
                            <connects>
                                %s
                            </connects>
                        </connector>
                    </connectors>
                </breadboardView>
            </views>
        </instance>'''


def fmt(v):
    s = ("%.5f" % float(v)).rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def hxy(hid):
    m = re.fullmatch(r"pin(\d+)([A-Z])", hid or "")
    if not m:
        raise ValueError("不是孔名：%s" % hid)
    return (9.0 * int(m.group(1)) + BOFF[0], ROW_Y[m.group(2)] + BOFF[1])


def hole_of(x, y):
    """sketch 坐标 → 孔名 ✓（行距 9，但行**不是连续**的：`F→E` 中间是 DIP 中缝 27 单位 ✓）"""
    col = int(round((x - BOFF[0]) / 9.0))
    for k, v in ROW_Y.items():
        if abs(v + BOFF[1] - y) < 0.5:
            return "pin%d%s" % (col, k)
    raise ValueError("(%s, %s) 不在孔上" % (x, y))


class Doc(object):
    def __init__(self, path):
        z = zipfile.ZipFile(path)
        self.fzname = [n for n in z.namelist() if n.endswith(".fz")][0]
        self.infos = z.infolist()
        self.blob = {i.filename: z.read(i.filename) for i in self.infos}
        self.root = ET.fromstring(self.blob[self.fzname])
        self.host = self.root.find("instances")
        self.bb = [e for e in self.host if e.get("modelIndex") == "5785"][0]
        self.hole = {}
        self.bbcons = self.bb.find("views/breadboardView/connectors")
        for c in self.bbcons:
            self.hole[c.get("connectorId")] = c
        self.nxt = max(int(x) for x in re.findall(r'modelIndex="(\d+)"', self.text())) + 1
        self.log = []

    def hole_el(self, hid):
        """面包板那一侧的孔 `<connector>` ✓ —— 图里**没用过的孔根本没写进来** ✗ ⇒ 现造一个 ✓"""
        c = self.hole.get(hid)
        if c is not None:
            return c
        c = ET.SubElement(self.bbcons, "connector")
        c.set("connectorId", hid)
        c.set("layer", "breadboardbreadboard")
        g = ET.SubElement(c, "geometry")
        g.set("x", "0")
        g.set("y", "0")
        ET.SubElement(c, "connects")
        self.hole[hid] = c
        self.log.append("  ＋孔 %s（原来图上没这个孔）" % hid)
        return c

    def text(self):
        return ET.tostring(self.root, encoding="unicode")

    # ── 查 ────────────────────────────────────────────────────────────
    def inst(self, title):
        for e in self.host:
            if (e.findtext("title") or "").strip() == title:
                return e
        raise KeyError("找不到实例 %s" % title)

    def by_mi(self, mi):
        for e in self.host:
            if str(e.get("modelIndex")) == str(mi):
                return e
        raise KeyError("找不到 modelIndex %s" % mi)

    @staticmethod
    def bv(e):
        return e.find("views/breadboardView")

    def conn(self, e, cid):
        for c in self.bv(e).find("connectors"):
            if c.get("connectorId") == cid:
                return c
        raise KeyError("%s 没有 %s" % ((e.findtext("title") or ""), cid))

    @staticmethod
    def connects(conn_el):
        cs = conn_el.find("connects")
        if cs is None:
            cs = ET.SubElement(conn_el, "connects")
        return cs

    # ── connect 记账（双向）────────────────────────────────────────────
    def _add(self, conn_el, cid, mi, layer):
        e = ET.SubElement(self.connects(conn_el), "connect")
        e.set("connectorId", cid)
        e.set("modelIndex", str(mi))
        e.set("layer", layer)

    def _del(self, conn_el, cid, mi):
        cs = conn_el.find("connects")
        if cs is None:
            return
        for k in list(cs):
            if k.get("connectorId") == cid and str(k.get("modelIndex")) == str(mi):
                cs.remove(k)

    def _peer(self, layer, tcid, tmi):
        """对方那一头的 <connector> 元素（用来删/补回指）"""
        if layer == "breadboardbreadboard":
            return self.hole.get(tcid)
        if layer == "breadboardWire":
            try:
                e = self.by_mi(tmi)
            except KeyError:
                return None
            for c in self.bv(e).find("connectors"):
                if c.get("connectorId") == tcid:
                    return c
        return None

    def detach(self, wire, cid):
        """摘掉 wire 的这条 connector 上所有 connect（双向）"""
        wmi = wire.get("modelIndex")
        c = self.conn(wire, cid)
        cs = c.find("connects")
        for k in (list(cs) if cs is not None else []):
            peer = self._peer(k.get("layer"), k.get("connectorId"), k.get("modelIndex"))
            if peer is not None:
                self._del(peer, cid, wmi)
            cs.remove(k)

    # ── 几何 ──────────────────────────────────────────────────────────
    def geo(self, wire):
        return self.bv(wire).find("geometry")

    def set_end(self, wire, cid, xy):
        g = self.geo(wire)
        x, y = float(g.get("x")), float(g.get("y"))
        x2, y2 = float(g.get("x2") or 0), float(g.get("y2") or 0)
        if cid == "connector0":
            ox, oy = x + x2, y + y2
            g.set("x", fmt(xy[0]))
            g.set("y", fmt(xy[1]))
            g.set("x2", fmt(ox - xy[0]))
            g.set("y2", fmt(oy - xy[1]))
        else:
            g.set("x2", fmt(xy[0] - x))
            g.set("y2", fmt(xy[1] - y))

    # ── 操作 ──────────────────────────────────────────────────────────
    def to_hole(self, wtitle, cid, hole):
        w = self.inst(wtitle)
        self.detach(w, cid)
        self._add(self.conn(w, cid), hole, "5785", "breadboardbreadboard")
        self._add(self.hole_el(hole), cid, w.get("modelIndex"), "breadboardWire")
        self.set_end(w, cid, hxy(hole))
        self.log.append("  %s.%s → 孔 %s" % (wtitle, cid, hole))

    def bend(self, wtitle, cid, xy):
        w = self.inst(wtitle)
        self.set_end(w, cid, xy)
        self.log.append("  %s.%s 折点 → (%.4f, %.4f)" % (wtitle, cid, xy[0], xy[1]))

    def to_wire(self, wtitle, cid, ptitle, pcid, xy):
        w, p = self.inst(wtitle), self.inst(ptitle)
        self.detach(w, cid)
        self._add(self.conn(w, cid), pcid, p.get("modelIndex"), "breadboardWire")
        self._add(self.conn(p, pcid), cid, w.get("modelIndex"), "breadboardWire")
        self.set_end(w, cid, xy)
        self.log.append("  %s.%s → 线 %s.%s @(%.4f, %.4f)" % (wtitle, cid, ptitle, pcid, xy[0], xy[1]))

    def drop(self, wtitle):
        w = self.inst(wtitle)
        wmi = w.get("modelIndex")
        for c in self.bv(w).find("connectors"):
            cs = c.find("connects")
            for k in (list(cs) if cs is not None else []):
                peer = self._peer(k.get("layer"), k.get("connectorId"), k.get("modelIndex"))
                if peer is not None:
                    self._del(peer, c.get("connectorId"), wmi)
        self.host.remove(w)
        self.log.append("  ✗ 删线 %s" % wtitle)

    def move_body(self, title, dx, dy):
        """只挪**本体**（`<geometry>`／位号）—— 孔号一条都不改 ✓（腿随后用 `leg()` 逐条改 ✓）"""
        e = self.inst(title)
        g = self.bv(e).find("geometry")
        g.set("x", fmt(float(g.get("x")) + dx))
        g.set("y", fmt(float(g.get("y")) + dy))
        tg = self.bv(e).find("titleGeometry")
        if tg is not None and tg.get("x") is not None:
            tg.set("x", fmt(float(tg.get("x")) + dx))
            tg.set("y", fmt(float(tg.get("y")) + dy))
        self.log.append("  %s 本体平移 (%+.1f, %+.1f)（孔号留给 leg() 改）" % (title, dx, dy))

    def shift(self, title, dx, dy):
        e = self.inst(title)
        g = self.bv(e).find("geometry")
        g.set("x", fmt(float(g.get("x")) + dx))
        g.set("y", fmt(float(g.get("y")) + dy))
        tg = self.bv(e).find("titleGeometry")
        if tg is not None and tg.get("x") is not None:
            tg.set("x", fmt(float(tg.get("x")) + dx))
            tg.set("y", fmt(float(tg.get("y")) + dy))
        for c in self.bv(e).find("connectors"):
            cs = c.find("connects")
            for k in (list(cs) if cs is not None else []):
                if (k.get("layer") or "") != "breadboardbreadboard":
                    continue
                ox, oy = hxy(k.get("connectorId"))
                new = hole_of(ox + dx, oy + dy)
                self._del(self.hole_el(k.get("connectorId")), c.get("connectorId"), e.get("modelIndex"))
                k.set("connectorId", new)
                self._add(self.hole_el(new), c.get("connectorId"), e.get("modelIndex"), "breadboard")
        self.log.append("  %s 平移 (%+.0f, %+.0f)" % (title, dx, dy))

    def leg(self, title, cid, hole):
        """把这个件的这条腿改插到 `hole`（`<leg>` 末点跟着改 ⇒ 腿照样落在孔上）"""
        e = self.inst(title)
        c = self.conn(e, cid)
        cs = c.find("connects")
        for k in (list(cs) if cs is not None else []):
            if (k.get("layer") or "") == "breadboardbreadboard":
                self._del(self.hole_el(k.get("connectorId")), cid, e.get("modelIndex"))
                cs.remove(k)
                self._add(self.hole_el(hole), cid, e.get("modelIndex"), "breadboard")
                break
        self._add(c, hole, "5785", "breadboardbreadboard")
        loc = self.bv(e).find("geometry")
        lg = c.find("geometry")
        px = float(loc.get("x")) + float(lg.get("x"))
        py = float(loc.get("y")) + float(lg.get("y"))
        hx, hy = hxy(hole)
        leg = c.find("leg")
        pts = leg.findall("point")
        pts[-1].set("x", fmt(hx - px))
        pts[-1].set("y", fmt(hy - py))
        self.log.append("  %s.%s 腿 → %s（腿末点 %s,%s）" % (
            title, cid, hole, pts[-1].get("x"), pts[-1].get("y")))

    def path(self, pts, color, a, b):
        """折线：`pts` 折点（含首尾），`a`/`b` = 两端挂到哪（('hole',名) / ('wire',线名,cid)）"""
        mis = list(range(self.nxt, self.nxt + len(pts) - 1))
        self.nxt += len(mis)
        blk = []
        for i in range(len(pts) - 1):
            if i == 0:
                c0 = ('<connect connectorId="%s" modelIndex="5785" layer="breadboardbreadboard"/>' % a[1]
                      if a[0] == "hole" else "")
            else:
                c0 = '<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>' % mis[i - 1]
            if i == len(pts) - 2:
                c1 = ('<connect connectorId="%s" modelIndex="5785" layer="breadboardbreadboard"/>' % b[1]
                      if b[0] == "hole" else "")
            else:
                c1 = '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>' % mis[i + 1]
            dx = pts[i + 1][0] - pts[i][0]
            dy = pts[i + 1][1] - pts[i][1]
            blk.append("        " + TMPL % (mis[i], "Wire%d" % mis[i], 3.5049 - i * 1e-5,
                                            fmt(pts[i][0]), fmt(pts[i][1]), fmt(dx), fmt(dy),
                                            color, c0, c1))
        self.host.extend(ET.fromstring("<w>%s</w>" % "".join(blk)))
        first = self.by_mi(mis[0])
        last = self.by_mi(mis[-1])
        # 两端回指
        if a[0] == "hole":
            self._add(self.hole_el(a[1]), "connector0", mis[0], "breadboardWire")
        else:
            pw = self.inst(a[1])
            self.detach(pw, a[2])
            self._add(self.conn(pw, a[2]), "connector0", mis[0], "breadboardWire")
            self._add(self.conn(first, "connector0"), a[2], pw.get("modelIndex"), "breadboardWire")
        if b[0] == "hole":
            self._add(self.hole_el(b[1]), "connector1", mis[-1], "breadboardWire")
        else:
            pw = self.inst(b[1])
            self.detach(pw, b[2])
            self._add(self.conn(pw, b[2]), "connector1", mis[-1], "breadboardWire")
            self._add(self.conn(last, "connector1"), b[2], pw.get("modelIndex"), "breadboardWire")
        self.log.append("  ＋折线 Wire%d…Wire%d（%d 段，%s）%s → %s" % (mis[0], mis[-1], len(mis), color, a, b))
        return mis

    def qc(self):
        """写前自检 ⇒ 问题清单（空 = 过 ✓）"""
        bad = []
        have = {}
        for e in self.host:
            ids = set()
            vw = e.find("views")
            bv = vw.find("breadboardView") if vw is not None else None
            cs = bv.find("connectors") if bv is not None else None
            for c in (cs if cs is not None else []):
                ids.add(c.get("connectorId"))
            have[e.get("modelIndex")] = (e.findtext("title"), ids)
        ends = {}
        for e in self.host:
            vw = e.find("views")
            bv = vw.find("breadboardView") if vw is not None else None
            cs = bv.find("connectors") if bv is not None else None
            for c in (cs if cs is not None else []):
                for k in (c.find("connects") or []):
                    tmi, tcid = k.get("modelIndex"), k.get("connectorId")
                    if tmi not in have or tcid not in have[tmi][1]:
                        bad.append("悬空引用：%s.%s → mi=%s / %s" % (
                            e.findtext("title"), c.get("connectorId"), tmi, tcid))
                    elif tcid.startswith("pin") and (k.get("layer") or "").endswith("breadboardbreadboard"):
                        ends.setdefault(tcid, []).append(e.findtext("title"))
        for hid, ws in sorted(ends.items()):
            if len(ws) > 1:
                bad.append("孔 %s 有 %d 个导线端点：%s" % (hid, len(ws), ", ".join(ws)))
        return bad

    def save(self, path):
        body = ('<?xml version="1.0" encoding="utf-8"?>\n'
                + ET.tostring(self.root, encoding="unicode")).encode("utf-8")
        ET.fromstring(body)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zo:
            for it in self.infos:
                zi = zipfile.ZipInfo(it.filename, date_time=it.date_time)
                zi.compress_type = it.compress_type
                zi.external_attr = it.external_attr
                zo.writestr(zi, body if it.filename == self.fzname else self.blob[it.filename])


def main(argv):
    global BOFF
    src, out = argv[0], argv[1]
    BOFF = BC.board_off(src)
    d = Doc(src)
    n0 = len(d.host)

    # ── ① 电源：两根竖线整体左移 3 列 ────────────────────────────────
    d.to_hole("Wire90015706", "connector0", "pin22Y")      # 5V  ← Y 轨
    d.to_hole("Wire90015706", "connector1", "pin22J")      # 5V  → U1.VDD(col22 上)
    d.to_hole("Wire90015698", "connector0", "pin24Z")      # GND ← Z 轨
    d.to_hole("Wire90015698", "connector1", "pin24J")      # GND → U1.VSS(col24 上)

    # ── ② D7（SWIO↔GND 的 ESD 管）右移 3 列；它的 GND 尾巴跟着挪 ────
    d.shift("D7", 27.0, 0.0)                               # pin24B/pin25B → pin27B/pin28B
    d.to_hole("Wire90021792", "connector0", "pin27A")      # GND → 27 列下半
    d.to_hole("Wire90021792", "connector1", "pin27X")      # GND → X 轨

    # ── ③ SWIO：col25 下 → col28 下（竖段挪到 col28 再斜回 W 轨）────
    d.to_hole("Wire90016360", "connector0", "pin28A")
    d.bend("Wire90016360", "connector1", (230.0, 180.1))
    d.bend("Wire90016363", "connector0", (230.0, 180.1))

    # ── ④ LED_DIN：R5 整只右移 3 列（1 脚 pin23B → pin26B），2 脚仍钉在 pin34A ──
    #   ★ 为什么不只挪腿 ✗：`R5` 本体一留在 cols 21…25，`SWIO`（col28 往下）就从它身上穿过去 ✗
    d.shift("R5", 27.0, 0.0)
    d.leg("R5", "connector1", "pin34A")

    # ── ⑤ DATA_OUT：col26/27 下 → col29/30 下（整组右移 3 列）───────
    d.bend("Wire90021866", "connector1", (144.0, 165.5))   # LA 线：竖段落到 y=165.5（避开 A 行孔）
    d.bend("Wire90021867", "connector0", (144.0, 165.5))
    d.bend("Wire90021867", "connector1", (243.0, 165.5))   # 横段也落到 y=165.5，再一小段回到 pin29A
    d.path([(243.0, 165.5), hxy("pin29A")], "#f2c600",
           ("wire", "Wire90021867", "connector1"), ("hole", "pin29A"))
    d.to_hole("Wire90016419", "connector0", "pin29B")
    d.to_hole("Wire90016419", "connector1", "pin30B")
    d.to_hole("Wire90015730", "connector0", "pin30A")

    # ── ⑥ DATA_IN / R3：本体挪到板子下方，1 脚落 pin21A ─────────────
    d.shift("R3", -18.0, 99.0)                             # pin23J/pin29J → pin21A/pin27A
    d.leg("R3", "connector1", "pin25A")                    # 2 脚改落 pin25A（DATA_IN_C 停放下半）

    # ── ⑦ DATA_IN_C 上半：R2.1 落 pin27J；链线落 pin27I ─────────────
    #   ★ 三个端子怎么分（col27 上半只有 H/I/J 三孔）：
    #     pin27H ← 上下连线（它只能从左走廊 y=81 进来 ✓）
    #     pin27I ← 链线（从右边进来 ✓）
    #     pin27J ← `R2.1`（斜腿 ✓）
    #   ★ `R2` 本体往上挪 4.5（行距 9 的一半）⇒ 本体框 y 67.7…76.2 变 63.2…71.7：
    #     行 `I`(72) / 行 `J`(63) 的孔和它下面到行 `H`(81) 之间**让出一条走廊** ✓
    #     （不挪的话：本体底边 76.2 到 `pin29H` 孔口 79.5 只剩 3.3 单位 ⇒ 线**挤不过去** ✗ 实测）
    d.move_body("R2", 0.0, -4.5)
    d.leg("R2", "connector1", "pin33I")                    # 5V 端仍钉 pin33I（腿跟着伸长）
    d.leg("R2", "connector0", "pin27J")                    # DATA_IN_C 端：pin29I → pin27J
    d.to_hole("Wire90015721", "connector0", "pin27I")      # 链线：pin29H → pin27I
    d.bend("Wire90015721", "connector1", (240.0, 77.0))
    d.bend("Wire90016522", "connector0", (240.0, 77.0))

    # ── ⑧ RC：两脚换到上半，旧的下半两条路 ＋ 旧的两脚间连线全拆掉 ──
    for t in ("Wire90015723", "Wire90016261", "Wire90016262",
              "Wire90016263", "Wire90018244", "Wire90018245"):
        d.drop(t)
    d.path([hxy("pin19H"), (153.0, 83.5), (234.0, 83.5), hxy("pin28H")], C_RC,
           ("hole", "pin19H"), ("hole", "pin28H"))
    d.path([hxy("pin28J"), hxy("pin29J")], C_RC, ("hole", "pin28J"), ("hole", "pin29J"))
    # RC 右路（D4 → `pin32G`）：从 `pin32G` 抬到 `y=83.5` 再往左回来 —— 和左路同一条走廊，只是不挨着 ✓
    d.bend("Wire90018122", "connector1", (270.0, 83.5))
    d.path([(270.0, 83.5), (243.0, 83.5), hxy("pin29H")], C_RC,
           ("wire", "Wire90018122", "connector1"), ("hole", "pin29H"))

    # ── ⑨ DATA_IN_C 上下连线（走**左**走廊：x=157 上行 → y=81 → pin27H）──
    #   ★ 为什么改成左 ✗（2026-12-22 实测）：原来走右边 x=264.5 上行 ⇒ 一头撞进 `R2` 本体
    #     （x 242…280 / y 67.7…76.2）✗ —— 右边到 `y<76` 就被 `R2` 封死了 ✓
    d.path([hxy("pin25B"), (207.0, 157.5), (157.0, 157.5), (157.0, 81.0),
            hxy("pin27H")], C_DLC,
           ("hole", "pin25B"), ("hole", "pin27H"))

    # ── ⑩ 拆掉 EPAD 的地线残段（新件 TSSOP20 **没有 EPAD** 这只脚 ✗）────
    for t in ("Wire90016333", "Wire90016019"):
        d.drop(t)

    print("\n".join(d.log))
    bad = d.qc()
    if bad:
        print("✗ 自检 %d 条不过 ⇒ **不写文件** ✗" % len(bad))
        for b in bad[:20]:
            print("   " + b)
        return 1
    print("✓ 自检过：悬空引用 0 ✓｜一孔一端点 ✓｜`<instance>` %d → %d" % (n0, len(d.host)))
    d.save(out)
    print("⇒ 写出 %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
