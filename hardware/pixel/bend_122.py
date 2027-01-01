# -*- coding: utf-8 -*-
r"""`pixel-breadboard122.fzz` 第二刀：直线**压到元件本体**的那几条退成「1 个拐点」L 形；顺手删掉 `C1` 上的悬空残线

用户 2027-01-01 定（规则 12 第三条的答复）：**只处理压到元件本体**的那几条，**最多 1 个拐点**；`bend` 用
「轴对齐的 L」（拐点 = `(Bx, Ay)` 或 `(Ax, By)`），不做自由拐点（那又变回"无意义的折线" ✗）。

代价（**按这个顺序比**，只有比现状严格更好才改）：
  ① 与别的导线**共线重叠**（`audit_layout ③`，最瞎的一档 —— 两根线叠一起看不出谁是谁）
  ② 压到几个**元件本体**（端点自己就落在里头的本体不算 —— 那躲不开）
  ③ 盖住几个**用到的孔**（`audit_layout ②`）
  ④ 压到的本体面积之和 ／ ⑤ 折线总长
另外删 `Wire90017016/90017018`（挂在 `C1.connector1` 上、另一端 (208.54,128.65) **不在任何孔上**的悬空残线）。

用法：`py -X utf8 bend_122.py <in.fzz> <out.fzz>`；接在 `straighten_122.py` 后面跑（输入＝拉直后的图）
"""
import sys

sys.path.insert(0, r"F:\git\AuroraTessellation-NFC\hardware\pixel")
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import audit_layout as AL                                          # noqa: E402
import bb_compare as BC                                            # noqa: E402
import rework_u1_006 as R                                          # noqa: E402
import straighten_122 as S1                                        # noqa: E402
from rework_u1_006 import Doc, hxy                                 # noqa: E402

STUB = [("Wire90017016", "90017038"), ("Wire90017018", "90017044")]   # 按 modelIndex —— 标题重名 ✗
# 只碰「拉直后新压到元件本体」的那 11 条（10 根孔↔孔直线 ＋ `INA1.0` 引线）；
# SW1 ×3 / INA1.1 / INA1.2 的引线不压别人的本体 ⇒ 不动
TARGETS = {
    "Wire90015701", "Wire90016053", "Wire90018131", "Wire90018146", "Wire90021719",
    "Wire90021863", "Wire90021864", "Wire90021878", "Wire90022008", "Wire90029074",
    "Wire90021735",
}
PAD = 1.0
# 2 拐点 Z 形的走廊（**都落在孔网格上** —— 不许半格微调）：
#   XC = 63 列孔心 x ＋ 板外两侧；YC = 15 条孔行 y ＋ 板外上下
XC = [9.0 * k - 18.0 for k in range(1, 64)] + [-27.0, -18.0, 558.0, 567.0]
YC = [9.07, 0.0, 27.0, 36.0, 63.0, 72.0, 81.0, 90.0, 99.0, 108.0, 126.0, 135.0,
      144.0, 153.0, 162.0, 189.0, 198.0, 207.0, 216.0, 225.0, 234.0, 243.0, 252.0, 261.0]


def seg_rect(p, q, r):
    x0, y0, x1, y1 = r[0] + PAD, r[1] + PAD, r[2] - PAD, r[3] - PAD
    if x1 <= x0 or y1 <= y0:
        return False
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if abs(pp) < 1e-12:
            if qq < 0:
                return False
        else:
            t = qq / pp
            if pp < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def in_rect(p, r):
    return r[0] - PAD <= p[0] <= r[2] + PAD and r[1] - PAD <= p[1] <= r[3] + PAD


def cost(pts, rects, ends, others, holes):
    segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    skip = {t for (t, r) in rects for ep in ends if in_rect(ep, r)}
    hit, ov = [], 0
    for (a, b) in segs:
        for (t, r) in rects:
            if t not in skip and t not in hit and seg_rect(a, b, r):
                hit.append(t)
        for (_t, c, e) in others:
            if BC.seg_overlap(a, b, c, e):
                ov += 1
    cov = 0
    for (_hid, hp) in holes:
        if any(BC.same_pt(a, hp) or BC.same_pt(b, hp) for (a, b) in segs):
            continue
        if any(BC.obscures(a, b, hp) >= BC.OBSCURE_LIMIT for (a, b) in segs):
            cov += 1
    ln = sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for (a, b) in segs)
    return (ov, len(hit), cov, round(ln, 1)), hit


def key(pts):
    return tuple((round(x, 2), round(y, 2)) for (x, y) in pts)


def turn(d, rects, holes, log):
    """?**??**????????????????????? ? ?????????????"""
    wires = S1.bview_wires(d)
    chs = sorted(S1.find_chains(d, wires, min_n=1), key=lambda c: c["steps"][0]["title"])
    for ch in chs:
        steps, a, b = ch["steps"], ch["A"], ch["B"]
        if not any(s["title"] in TARGETS for s in steps):
            continue
        if len(a) != 1 or len(b) != 1 or a[0][0] not in ("hole", "part") or b[0][0] not in ("hole", "part"):
            continue
        pa, pb = steps[0]["p_in"], steps[-1]["p_out"]
        cur = [pa] + [s["p_out"] for s in steps]
        mine = {s["title"] for s in steps}
        others = []
        for e2 in wires.values():
            if S1.ctitle(e2) in mine:
                continue
            p2 = S1.gpts(d, e2)
            others.append((S1.ctitle(e2), p2["connector0"], p2["connector1"]))
        cands = [("now", cur), ("straight", [pa, pb]),
                 ("L1(Bx,Ay)", [pa, (pb[0], pa[1]), pb]),
                 ("L2(Ax,By)", [pa, (pa[0], pb[1]), pb])]
        for xc in XC:                                    # Z 形：竖走廊
            cands.append(("Z x=%.0f" % xc, [pa, (xc, pa[1]), (xc, pb[1]), pb]))
        for yc in YC:                                    # Z 形：横走廊
            cands.append(("Z y=%.1f" % yc, [pa, (pa[0], yc), (pb[0], yc), pb]))
        seen, uniq = set(), []
        for (name, pts) in cands:
            k = key(pts)
            if k in seen:
                continue
            seen.add(k)
            uniq.append((name, pts))
        scored = [(cost(pts, rects, [pa, pb], others, holes), name, pts) for (name, pts) in uniq]
        (curc, curhit), _, _ = [x for x in scored if x[1] == "now"][0]
        scored.sort(key=lambda x: x[0][0])
        (bc, bhit), bname, bpts = scored[0]
        if bname == "now" or (bc[0], bc[1]) >= (curc[0], curc[1]):
            continue          # 只认「重叠更少」或「压本体更少」——光少盖两个孔不值得加拐点
        head = S1.inst_uniq(d, steps[0]["title"])
        color = d.bv(head).find("wireExtras").get("color")
        for s in steps:
            S1.drop_wire_el(d, d.by_mi(s["mi"]))
        ea = (a[0][0], a[0][1]) if a[0][0] == "hole" else ("part", a[0][1], a[0][2])
        eb = (b[0][0], b[0][1]) if b[0][0] == "hole" else ("part", b[0][1], b[0][2])
        mis = S1.path2(d, bpts, color, ea, eb)
        log.append("  ↺ %-14s %s→%s ＝ %-9s %d 段｜重叠 %d→%d｜压本体 %s→%s｜盖孔 %d→%d"
                   % (steps[0]["title"], pure(a[0]), pure(b[0]), bname, len(mis),
                      curc[0], bc[0], ",".join(curhit) or "-", ",".join(bhit) or "-", curc[2], bc[2]))
        return True
    return False


def report(d, rects, log):
    """最后把「还压着本体」的逐条列出来（交用户定要不要挪件 / 多拐点）"""
    for e in sorted(S1.bview_wires(d).values(), key=S1.ctitle):
        p = S1.gpts(d, e)
        _c, hit = cost([p["connector0"], p["connector1"]], rects,
                       [p["connector0"], p["connector1"]], [], [])
        if hit:
            log.append("  ⚠ %-14s 仍压 %s" % (S1.ctitle(e), ",".join(hit)))


def main(argv):
    src, out = argv[0], argv[1]
    R.BOFF = BC.board_off(src)
    rects, _ = AL.body_rects(src)
    d = Doc(src)
    log = []

    for (t, mi) in STUB:
        try:
            w = d.by_mi(mi)
        except KeyError:
            log.append("SKIP 残线 %s/%s（已不在图上）" % (t, mi))
            continue
        S1.drop_wire_el(d, w)
        log.append("✓ 删悬空残线 %s（modelIndex %s）" % (t, mi))

    n0 = len(S1.bview_wires(d))
    holes = [(hid, hxy(hid)) for hid in d.hole]
    for _ in range(20):
        if not turn(d, rects, holes, log):
            break
    report(d, rects, log)
    log.append("导线数：%d → %d" % (n0, len(S1.bview_wires(d))))
    n = S1.purge_dangling(d)
    log.append("清掉别的视图里指向已删导线的过期 connect：%d 条" % n)
    bad = d.qc() + S1.audit(d)
    log.append("自检：%s" % ("✓ 过" if not bad else "✗ %d 条" % len(bad)))
    for x in bad:
        log.append("    " + x)
    print("\n".join(log))
    if bad:
        return 1
    d.save(out)
    print("写入 %s" % out)
    return 0


def pure(att):
    return att[1] if att[0] == "hole" else "%s.%s" % (att[1], att[2])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
