# -*- coding: utf-8 -*-
r"""`pixel-breadboard122.fzz`：把「带半空拐点」的折线按规则 12 拉直（就地把旧折线的中间段删掉）

规则 12（`.github/instructions/pixel-firmware.instructions.md`）：
  · 孔↔孔：一条连接 = **一条 wire**（起点孔 → 终点孔，斜线可以），**不许**中间折点；
  · 板外飞线件（`SW1` / `INA1`）的引线：**直出板 → 水平到目标列 → 落孔**（不许「贴地微调」小折）；
    本脚本 = 保留「出板」那段斜/竖线，中间取一个统一的高度 `y_run`，再一根竖线落孔；
  · `J3/W1 ↔ LINK1` 的三根引线本来就是「竖＋横」= 1 个拐点 ⇒ 不动。

做法（外科手术式，**不新增孔位、不改网表**）：
  1. 第一条线（挂着 A 端的那根）**留着**：只把它链内那头的几何改成新端点；
  2. 链里其余线**删掉**（`connect` 双向清干净，含器件脚那边的回指 —— `Doc.drop()` 只认孔/线，
     器件脚的回指它不清 ✗）；
  3. 需要多段的（板外件引线）用 `path2()` 补新线（支持 `('part', 器件号, 脚号)` 端点）。

用法：`py -X utf8 straighten_122.py <in.fzz> <out.fzz>`
自检：`Doc.qc()`（悬空引用 / 一孔多端点）＋ `audit()`（connect 双向成对 / 无悬空），都空才写盘 ✓
"""
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_compare as BC                                             # noqa: E402
import rework_u1_006 as R                                           # noqa: E402
from rework_u1_006 import Doc, hxy, fmt, TMPL                        # noqa: E402

# 板外飞线件引线的「水平走廊」高度（= 原来那条长横段所在的高度，逐条确认过）
PART_YRUN = {
    "Wire90021994": 211.0,          # SW1.1 → pin28A
    "Wire90021998": 213.0,          # SW1.2 → pin42A
    "Wire90022002": 209.5,          # SW1.0 → pin45B
    "Wire90021735": 9.07071,        # INA1.0 → pin35H（从板顶外面横过去）
    "Wire90029056": 67.5,           # INA1.1 → pin60J
}
SKIP = {
    "Wire90017018": "C1.connector1 那头挂着一个**悬空残线**（另一端 208.54,128.65 不在任何孔上）"
                     " —— 不是绕行折线，另外再问用户要不要删",
}

OTHER = {"connector0": "connector1", "connector1": "connector0"}


def inst_uniq(d, title):
    """按标题取实例，**要求标题唯一** —— 本图有 5 组重名（`RC`、`TXT*`、`Wire90017015/90017018`，
    重名那几根是 schematic-only 的残线）⇒ `Doc.inst()` 会拿到错的那根 ✗"""
    hits = [e for e in d.host if ctitle(e) == title]
    if len(hits) != 1:
        raise ValueError("标题 %s 在图上出现 %d 次 ⇒ 不唯一（按 modelIndex 认 ✓）" % (title, len(hits)))
    return hits[0]


# ── connect 记账 ─────────────────────────────────────────────────────
def peer_of(d, layer, tcid, tmi):
    """connect 的对方那个 `<connector>` 元素（孔 / 导线 / 器件脚）"""
    if layer == "breadboardbreadboard":
        return d.hole.get(tcid)
    if layer in ("breadboardWire", "breadboard"):
        try:
            e = d.by_mi(tmi)
        except KeyError:
            return None
        v = d.bv(e)
        cs = v.find("connectors") if v is not None else None
        for c in (cs if cs is not None else []):
            if c.get("connectorId") == tcid:
                return c
    return None


def detach2(d, wtitle, cid):
    """摘掉 wire 这条 connector 的全部 connect（**含器件脚那头的回指**）"""
    w = inst_uniq(d, wtitle)
    wmi = w.get("modelIndex")
    c = d.conn(w, cid)
    cs = c.find("connects")
    for k in (list(cs) if cs is not None else []):
        p = peer_of(d, k.get("layer"), k.get("connectorId"), k.get("modelIndex"))
        if p is not None:
            d._del(p, cid, wmi)
        cs.remove(k)


def drop_wire_el(d, w):
    """删一根导线（**按实例元素** —— 本图有 5 组重名实例，`title` 不唯一 ⇒ 别用 `Doc.inst()` 认，见
    `Wire90017018` 和同名的那根 schematic-only 线 ✗）"""
    wmi = w.get("modelIndex")
    cs0 = d.bv(w).find("connectors")
    for c in (cs0 if cs0 is not None else []):
        cs = c.find("connects")
        for k in (list(cs) if cs is not None else []):
            p = peer_of(d, k.get("layer"), k.get("connectorId"), k.get("modelIndex"))
            if p is not None:
                d._del(p, c.get("connectorId"), wmi)
    d.host.remove(w)


def drop_wire(d, wtitle):
    """删一根导线（按标题；只在标题唯一时用 ✓）"""
    drop_wire_el(d, inst_uniq(d, wtitle))


def _rec(d, end):
    """新线那一头的 `<connect>`（`end` = ('hole',名) / ('wire',线名,cid) / ('part',器件号,cid)）"""
    if end[0] == "hole":
        return '<connect connectorId="%s" modelIndex="5785" layer="breadboardbreadboard"/>' % end[1]
    layer = "breadboardWire" if end[0] == "wire" else "breadboard"
    return ('<connect connectorId="%s" modelIndex="%s" layer="%s"/>'
            % (end[2], inst_uniq(d, end[1]).get("modelIndex"), layer))


def path2(d, pts, color, a, b):
    """折线（`Doc.path` 的加强版：端点支持 `('part', 器件号, 脚号)`）"""
    n = len(pts) - 1
    mis = list(range(d.nxt, d.nxt + n))
    d.nxt += n
    blk = []
    for i in range(n):
        c0 = (_rec(d, a) if i == 0
              else '<connect connectorId="connector1" modelIndex="%d" layer="breadboardWire"/>' % mis[i - 1])
        c1 = (_rec(d, b) if i == n - 1
              else '<connect connectorId="connector0" modelIndex="%d" layer="breadboardWire"/>' % mis[i + 1])
        blk.append("        " + TMPL % (
            mis[i], "Wire%d" % mis[i], 3.5049 - i * 1e-5,
            fmt(pts[i][0]), fmt(pts[i][1]),
            fmt(pts[i + 1][0] - pts[i][0]), fmt(pts[i + 1][1] - pts[i][1]), color, c0, c1))
    d.host.extend(ET.fromstring("<w>%s</w>" % "".join(blk)))
    for end, wi, wcid in ((a, mis[0], "connector0"), (b, mis[-1], "connector1")):
        w_el = d.by_mi(wi)
        if end[0] == "hole":
            d._add(d.hole_el(end[1]), wcid, wi, "breadboardWire")
        elif end[0] == "wire":
            pw = inst_uniq(d, end[1])
            detach2(d, end[1], end[2])
            d._add(d.conn(pw, end[2]), wcid, wi, "breadboardWire")   # 新线那头 `_rec()` 已经写了 ✓
        else:
            d._add(d.conn(inst_uniq(d, end[1]), end[2]), wcid, wi, "breadboardWire")
    return mis


# ── 找链 ────────────────────────────────────────────────────────────
def ctitle(e):
    return (e.findtext("title") or "").strip()


def bview_wires(d):
    out = {}
    for e in d.host:
        if e.get("moduleIdRef") != "WireModuleID":
            continue
        v = d.bv(e)
        g = v.find("geometry") if v is not None else None
        if g is None or (float(g.get("x") or 0) == 0 and float(g.get("y") or 0) == 0):
            continue
        out[str(e.get("modelIndex"))] = e
    return out


def conns(d, e, cid):
    cs0 = d.bv(e).find("connectors")
    for c in (cs0 if cs0 is not None else []):
        if c.get("connectorId") == cid:
            cs = c.find("connects")
            return [(k.get("connectorId"), str(k.get("modelIndex")), k.get("layer"))
                    for k in (cs if cs is not None else [])]
    return []


def gpts(d, e):
    g = d.bv(e).find("geometry")
    x, y = float(g.get("x")), float(g.get("y"))
    x2, y2 = float(g.get("x2") or 0), float(g.get("y2") or 0)
    return {"connector0": (x, y), "connector1": (x + x2, y + y2)}


def find_chains(d, wires, min_n=2):
    """返回 [{steps:[{mi,title,in_cid,out_cid,p_in,p_out,att_in,att_out}], A, B}]（多段链；`min_n=1` 连单根也回）"""
    def wneigh(e, cid):
        return [(t[1], t[0]) for t in conns(d, e, cid)
                if t[2] == "breadboardWire" and t[1] in wires and t[1] != str(e.get("modelIndex"))]

    def att(mi, cid):
        """该 connector 上「非链内导线」的挂接"""
        res = []
        for (tc, tmi, lay) in conns(d, wires[mi], cid):
            if lay == "breadboardWire" and tmi in wires:
                continue
            if lay == "breadboardbreadboard":
                res.append(("hole", tc))
            elif tmi in wires:
                res.append(("wire", ctitle(wires[tmi]), tc))
            else:
                try:
                    res.append(("part", ctitle(d.by_mi(tmi)), tc))
                except KeyError:
                    res.append(("junk", tmi, tc))
        return res

    adj = {}
    for mi, e in wires.items():
        for cid in ("connector0", "connector1"):
            for (tmi, _tc) in wneigh(e, cid):
                adj.setdefault(mi, set()).add(tmi)
                adj.setdefault(tmi, set()).add(mi)
    seen, out = set(), []
    for mi in wires:
        if mi in seen:
            continue
        stack, comp = [mi], []
        while stack:
            a = stack.pop()
            if a in seen:
                continue
            seen.add(a)
            comp.append(a)
            stack.extend(adj.get(a, set()) - seen)
        if len(comp) < min_n:
            continue
        ends = [(m, cid) for m in comp
                for cid in ("connector0", "connector1") if not wneigh(wires[m], cid)]
        cand = [x for x in ends if att(*x)]
        cur, prev, steps = (cand or ends)[0], None, []
        while cur is not None:
            m, cid_in = cur
            cid_out = OTHER[cid_in]
            p = gpts(d, wires[m])
            steps.append({"mi": m, "title": ctitle(wires[m]), "in": cid_in, "out": cid_out,
                          "p_in": p[cid_in], "p_out": p[cid_out],
                          "att_in": att(m, cid_in), "att_out": att(m, cid_out)})
            nxt = [(tmi, tc) for (tmi, tc) in wneigh(wires[m], cid_out) if tmi != prev]
            prev, cur = m, (nxt[0] if nxt else None)
        out.append({"steps": steps, "A": steps[0]["att_in"], "B": steps[-1]["att_out"]})
    return out


def purge_dangling(d):
    """① 删掉**所有视图**里指向已删实例的 `<connect>` —— 被删的线在 schematic/pcb 视图里也有引用，
    `drop_wire()` 只清了 breadboardView ⇒ `bb_precheck ⑧`（板件孔声明双向对应）会红 ✗；
    ② 顺手去重（同一条 connect 写了两次 ⇒ Fritzing 里是重复连线）"""
    live = {str(e.get("modelIndex")) for e in d.host}
    n = 0
    for e in d.host:
        vs = e.find("views")
        if vs is None:
            continue
        for v in list(vs):
            c0 = v.find("connectors")
            for c in (c0 if c0 is not None else []):
                cs = c.find("connects")
                if cs is None:
                    continue
                seen = set()
                for k in list(cs):
                    sig = (k.get("connectorId"), str(k.get("modelIndex")), k.get("layer"))
                    if sig[1] not in live or sig in seen:
                        cs.remove(k)
                        n += 1
                    else:
                        seen.add(sig)
    return n


def audit(d):
    """connect 双向成对 / 无悬空"""
    bad, have = [], {}
    for e in d.host:
        v = d.bv(e)
        cs = v.find("connectors") if v is not None else None
        have[str(e.get("modelIndex"))] = (ctitle(e),
                                          {c.get("connectorId") for c in (cs if cs is not None else [])})
    for e in d.host:
        v = d.bv(e)
        cs = v.find("connectors") if v is not None else None
        for c in (cs if cs is not None else []):
            for k in list(c.find("connects") if c.find("connects") is not None else []):
                tmi, tcid = str(k.get("modelIndex")), k.get("connectorId")
                if tmi not in have or tcid not in have[tmi][1]:
                    bad.append("悬空：%s.%s → %s / %s" % (ctitle(e), c.get("connectorId"), tmi, tcid))
                elif (k.get("layer") or "") == "breadboardWire" and have[tmi][0].startswith("Wire"):
                    back = [x for x in conns(d, d.by_mi(tmi), tcid)
                            if x[1] == str(e.get("modelIndex")) and x[0] == c.get("connectorId")]
                    if not back:
                        bad.append("单边：%s.%s → %s / %s 没有回指"
                                   % (ctitle(e), c.get("connectorId"), have[tmi][0], tcid))
    return bad


def main(argv):
    src, out = argv[0], argv[1]
    R.BOFF = BC.board_off(src)
    d = Doc(src)
    wires = bview_wires(d)
    chs = find_chains(d, wires)
    log = ["多段链 %d 条 / 带 bb 几何的导线 %d 根" % (len(chs), len(wires))]

    for ch in chs:
        steps, head = ch["steps"], ch["steps"][0]
        a, b = ch["A"], ch["B"]
        if head["title"] in SKIP:
            log.append("SKIP %d 段 %s：%s" % (len(steps), head["title"], SKIP[head["title"]]))
            continue
        if len(a) != 1 or len(b) != 1 or a[0][0] in ("wire", "junk"):
            log.append("?? %d 段 %s：端点挂接 A=%s B=%s 不是单一目标 ⇒ 不动"
                       % (len(steps), head["title"], a, b))
            continue
        a0, b0 = a[0], b[0]
        holes = [x for x in (a0, b0) if x[0] == "hole"]
        parts = [x for x in (a0, b0) if x[0] == "part"]
        if not holes:
            log.append("KEEP %d 段 %s（%s.%s ↔ %s.%s，已是 1 拐点）"
                       % (len(steps), head["title"], a0[1], a0[2], b0[1], b0[2]))
            continue
        color = d.bv(wires[str(inst_uniq(d, head["title"]).get("modelIndex"))]).find("wireExtras").get("color")
        others = [s["title"] for s in steps[1:]]

        if not parts:                                       # 孔↔孔 ⇒ 一条直线
            holeA, holeB = ((a0[1], b0[1]) if a0[0] == "hole" else (b0[1], a0[1]))
            for t in others:
                drop_wire(d, t)
            detach2(d, head["title"], head["out"])
            w = inst_uniq(d, head["title"])
            d.set_end(w, head["out"], hxy(holeB))
            d._add(d.conn(w, head["out"]), holeB, "5785", "breadboardbreadboard")
            d._add(d.hole_el(holeB), head["out"], w.get("modelIndex"), "breadboardWire")
            log.append("直线 %-14s %s → %s（%d 段 → 1 段）"
                       % (head["title"], holeA, holeB, len(steps)))
        else:                                               # 件↔孔 ⇒ 出板段 ＋ 水平段 ＋ 落孔段
            if head["title"] not in PART_YRUN:
                log.append("?? %s 缺 y_run ⇒ 不动" % head["title"])
                continue
            y_run = PART_YRUN[head["title"]]
            holeB = holes[0][1]
            hx, hy = hxy(holeB)
            px = head["p_out"][0]
            bend = (px, y_run)
            for t in others:
                drop_wire(d, t)
            d.set_end(inst_uniq(d, head["title"]), head["out"], bend)
            detach2(d, head["title"], head["out"])
            pts = [bend]
            if abs(hx - px) > 1e-6:
                pts.append((hx, y_run))
            if abs(hy - y_run) > 1e-6:
                pts.append((hx, hy))
            mis = path2(d, pts, color, ("wire", head["title"], head["out"]), ("hole", holeB))
            log.append("引线 %-14s %s.%s → %s（%d 段 → %d 段）"
                       % (head["title"], parts[0][1], parts[0][2], holeB, len(steps), 1 + len(mis)))

    n = purge_dangling(d)
    log.append("清掉别的视图里指向已删导线的过期 connect：%d 条" % n)
    bad = d.qc() + audit(d)
    log.append("自检：%s" % ("✓ 过" if not bad else "✗ %d 条" % len(bad)))
    for x in bad:
        log.append("    " + x)
    log.append("导线数：%d → %d" % (len(wires), len(bview_wires(d))))
    print("\n".join(log))
    if bad:
        return 1
    d.save(out)
    print("写入 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
