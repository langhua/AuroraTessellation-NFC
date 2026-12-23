# -*- coding: utf-8 -*-
"""面包板布局**合法性检查器**（独立实现 ✓，不调生成器的任何代码 ✗）

用法: py -3.13 audit_layout.py <a.fzz> [<b.fzz> ...] [--nets=<项目数据.py>]

检查 7 条硬约束（2026-09-26 用户定的次序与原则 ✓；⑦ = 2026-12-24 补）：
  ① 一个孔最多一个导线端点 ✓（且导线端点不得落在插了脚的孔上 ✗）
  ② 引线不得盖住"已接线的孔" > 30% ✓（孔开口 vs 导线带 ✓，正反两向都查 ✓）
  ③ 两根引线不得重叠（共线叠在一起 ✗）
  ④ **用到的孔（元件脚 + 导线端点）不得落在「别的元件」的本体框内** ✓
    （框 = `part_box.body_box`（画布尺寸×内容包围盒）+ `place`（实例矩阵）✓
      与生成器**同一份实现** ✓ —— 所以 ④ 是**共用实现**、非独立 ✓（旧版只是一行占位 ✗）
      框边也算压住 ✓（孔心在框内即算 ✓）；离最近边 ≤1 单位时标为
      **贴着框边 ⚠ 需人判断**（不替人下结论 ✗ —— 用户 2026-09-27 的手工版里就有这种写法 ✓）；
      拿不到框的元件**会报出来** ✓，不静默 ✗）
  ⑤ 一条 bus（5 孔/50 孔铜片 ✓）上不得挂两个不同网络的脚 ✗（会实物短接 ✓）
  ⑥ 每个网络的脚必须由"孔+引线+bus"连通 ✓
  ⑦ **`EXPECT` 里没接的脚，不许和「别的网」的脚落在同一条 bus（铜片）上** ✓
    （★★ 2026-12-24 补 —— §10.1 那个坑就是它漏掉的：图 117 里 `U1` pin4 `PD7/RST` 落 `pin27G`，
      而 `pin27H/I/J` 是 `DATA_IN_C` ⇒ 同一块 5 孔铜片 ⇒ **每来一帧就把芯片按死**（灯常白、一帧收不到）；
      同一颗件的别的脚（转接板那种一排脚天然同列 ✓）不算 —— 要抓的是「**别的网把一颗无关件的脚压住了**」）
    ⚠ 判据用 `EXPECT`（按连接器号）而不是 `NETS` 的脚名：CH32V006 的 `.fzp` 里脚名是空的 ⇒ `name2cid` 对不上。
    ⚠ 对台架图要配 `--nets=pixel_bench_nets006.py`（缺省 `pixel_nets.py` 是老主板那份 ⇒ ⑦ 会误报）

验收方式（硬 ✓）：必须能复现已知答案 —— v12 = ①..③⑥ 全过、② 0 处 ✓；v19 ② 1 处 ✓；v8 ② 2 处 ✓
"""
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

PIX = os.path.dirname(os.path.abspath(__file__))                 # ★ 自定位 ✓（不写死机器路径 ✗）
import toolpaths                                                 # noqa: E402
# ★ 通用工具（`bb_compare` / `part_box`）**只在库仓 tools/ 一份** ✓（本项目不留副本 ✗）
import bb_compare as BC                                          # noqa: E402
import part_box as PB                                            # noqa: E402  ④ 的本体框
try:
    import projdata as PD                                        # ★ 网表唯一来源 ✓
except Exception:                                                # noqa: BLE001
    PD = None
NETS_PATH = os.path.join(PIX, "gen_schematic_wires.py")
NETS_FILE = None                     # ★ 2026-12-24：`--nets=<file>`（缺省 <本目录>/pixel_nets.py）
_NETS_MOD = None


def nets_module():
    """项目数据模块（NETS / EXPECT / COLOR ✓）—— `--nets=` 换文件；读不到就报错，不静默退化 ✓"""
    global _NETS_MOD
    if _NETS_MOD is not None:
        return _NETS_MOD
    p = NETS_FILE or os.path.join(PIX, "pixel_nets.py")
    if PD is not None:
        _NETS_MOD = PD.load(p)
    else:
        src = open(p, encoding="utf-8").read()
        blk = src[src.index("NETS = {"):src.index("\n}\n", src.index("NETS = {")) + 2]
        _NETS_MOD = type("M", (), {"NETS": eval(blk.split("=", 1)[1].strip()),
                                   "EXPECT": {}})
    return _NETS_MOD


def tag(e):
    return e.tag.split("}")[-1]


def child(e, n):
    for c in e:
        if tag(c) == n:
            return c
    return None


def sketch_root(fzz):
    with zipfile.ZipFile(fzz) as z:
        name = [n for n in z.namelist() if n.endswith(".fz")][0]
        return ET.fromstring(z.read(name))


def board_buses(fzz):
    """面包板的铜片分组 ✓：读板上 fzp 的 <bus>/<nodeMember connectorId="pin1A"/> ✓

    （**不是** <member> ✗ —— 名字猜错就什么也读不到 ✓，只读“带 connectorId 的子孙”最稳 ✓）
    """
    root = sketch_root(fzz)
    for e in root.iter("instance"):
        if (e.get("moduleIdRef") or "").startswith("Wire"):
            continue
        if "breadboard" not in (e.get("moduleIdRef") or "").lower():
            continue
        fpz = (e.get("path") or "").replace("/", os.sep)
        if not os.path.isfile(fpz):
            continue
        r = ET.parse(fpz).getroot()
        out = []
        for b in r.iter("bus"):
            ids = [d.get("connectorId") for d in b.iter() if d.get("connectorId")]
            if ids:
                out.append(ids)
        return out
    return []


def net_terminals(fzz):
    """⇒ (net → [孔 id 或 "pin@<元件标号>.<脚名>" ✓], {孔 → (标号, connectorId)} ✓)

    网表来自**项目数据文件 `pixel_nets.py`** ✓（`projdata` ✓ —— ★ 2026-10-09 改 ✓：
    原来读 `gen_schematic_wires.py` 的**模块级 `NETS`** ✗，那是**换脚前**的老表 ✗
    ⇒ ⑥ 会把 `DATA_IN`/`DATA_OUT`/`RC` 三条**假报**成"不连通"✗（实测 2026-10-09 ✓：
    换脚后 `U1` 的 `PA1/PA2/PD0` 已经不在这三张网上了 ✓，而老表还在找它们 ✓）。
    第二个返回值（`plug_of` ✓）给 ⑥ 用：它能把"某个孔上插的是谁的哪只脚"反查出来 ✓。
    """
    nets = None
    try:
        nets = nets_module().NETS
    except Exception:                                            # noqa: BLE001
        nets = None
    if nets is None:
        src = open(NETS_PATH, encoding="utf-8").read()
        blk = src[src.index("NETS = {"):src.index("\n}\n", src.index("NETS = {")) + 2]
        nets = eval(blk.split("=", 1)[1].strip())                 # noqa: S307
    root = sketch_root(fzz)
    plug_of, name2cid = {}, {}
    for e in root.iter("instance"):
        if (e.get("moduleIdRef") or "").startswith("Wire"):
            continue
        ttl = (e.findtext("title") or "").strip()
        fpz = (e.get("path") or "").replace("/", os.sep)
        vw = child(e, "views")
        sub = child(vw, "breadboardView") if vw is not None else None
        if sub is None:
            continue
        if os.path.isfile(fpz):
            r2 = ET.parse(fpz).getroot()
            name2cid[ttl] = {c.get("name"): c.get("id") for c in r2.iter("connector")
                             if c.get("name")}
        par = {c: p for p in sub.iter() for c in p}
        for cs in sub.iter("connect"):
            if (cs.get("layer") or "") != "breadboardbreadboard":
                continue
            hid = cs.get("connectorId")
            n = cs
            while n is not None and tag(n) != "connector":
                n = par.get(n)
            cid = n.get("connectorId") if n is not None else None
            if hid and cid:
                plug_of[hid] = (ttl, cid)
    out = {}
    for net, pins in nets.items():
        terms = []
        for ref, pname in pins:
            cid = ("connector" + str(int(pname[1:]) - 1)) if pname.startswith("#") \
                else name2cid.get(ref, {}).get(pname)
            hits = sorted(h for h, v in plug_of.items() if v == (ref, cid))
            terms.append(hits[0] if hits else "pin@%s.%s" % (ref, cid))
        out[net] = terms
    return out, plug_of


def body_rects(fzz):
    """每个**非面包板**元件实例的本体框（sketch 绝对坐标 ✓）⇒ [(标题, (x0,y0,x1,y1))]

    框的算法与生成器**同一份** ✓（`part_box.body_box` + `place` ✓）。
    拿不到 svg / 量不出框的元件 ⇒ 归到第三个返回值里 **报出来** ✓（不静默跳过 ✗）。
    """
    out, missed = [], []
    for e in sketch_root(fzz).iter("instance"):
        ttl = (e.findtext("title") or "").strip()
        mid = e.get("moduleIdRef") or ""
        if mid.startswith("Wire") or ttl.startswith("TXT") or "readboard" in mid:
            continue
        vw = child(e, "views")
        sub = child(vw, "breadboardView") if vw is not None else None
        if sub is None:
            continue
        fzp = (e.get("path") or "").replace("/", os.sep)
        if not os.path.isfile(fzp):
            missed.append("%s（fzp 不在磁盘 ✓ %s）" % (ttl, fzp))
            continue
        img = None
        lay = ET.parse(fzp).getroot().find(".//breadboardView/layers")
        if lay is not None:
            img = lay.get("image")
        svg = PB.resolve_svg(fzp, img)
        if not svg:
            missed.append("%s（找不到 svg ✗ image=%s）" % (ttl, img))
            continue
        box = PB.body_box(svg)
        if box is None:
            missed.append("%s（`body_box` 量不出框 ✗ %s）" % (ttl, os.path.basename(svg)))
            continue
        g = child(sub, "geometry")
        if g is None:
            missed.append("%s（没有 <geometry> ✗）" % ttl)
            continue
        loc = (float(g.get("x") or 0), float(g.get("y") or 0))
        out.append((ttl, PB.place(loc, PB.tf_of(g), box)))
    return out, missed


def check(path):
    links, plugged = BC.load(path)
    real = [lk for lk in links if not lk.legend]
    print("\n================ %s" % path.split("\\")[-1])
    print("   引线 %d 根 | 插了脚的孔 %d 个" % (len(real), len(plugged)))
    bad = {}
    # 孔 ↔ 谁占着（脚 ✓ / 导线端点 ✓）
    ends = {}
    for hid, who in plugged.items():
        ends.setdefault(hid, []).append("脚:%s" % who)
    for lk in real:
        for hid, _mi in lk.holes:
            ends.setdefault(hid, []).append("线:%s" % "+".join(lk.wids))

    # ★★ 2026-12-09 修 ✗（用户"`C4` 和 `L1` 位置有重叠，没有检查出来吗？"顺出来的）：
    #   `BC.hole_xy(hid)` **缺省 `off=(0,0)`** ✓ —— 那是"板子落在基准位"的假设 ✗，
    #   而这张图的板子在 `(4.3516, 18)` ⇒ 孔位整体偏 **(+9, +18) 单位** ✗
    #   ⇒ ②/④ 一直是拿**偏了 3.2/5.1 mm 的尺子**在量（假阳性 + 假阴性都有 ✗）。
    #   ★ 别的工具（`bb_precheck` ②、`render_bb`、`bb_route4`）早就传 `off` ✓，只有这里漏了 ✗。
    boff = BC.board_off(path)

    # ① 一个孔最多一个导线端点 ✓ / 端点不许落在插了脚的孔上 ✗
    v1 = []
    for hid, who in sorted(ends.items()):
        wires = [w for w in who if w.startswith("线:")]
        pins = [w for w in who if w.startswith("脚:")]
        if len(wires) > 1:
            v1.append("%s 有 %d 个导线端点（%s）" % (hid, len(wires), ", ".join(wires)))
        if wires and pins:
            v1.append("%s 既有插脚（%s）又有导线端点（%s）"
                      % (hid, ", ".join(pins), ", ".join(wires)))
    bad["① 一孔一端点"] = v1

    # ② 遮挡（>30% ✓）
    v2 = []
    segs = [(lk, a, b) for lk in real for a, b in lk.segs]
    for hid, who in sorted(ends.items()):
        hp = BC.hole_xy(hid, boff)
        if hp is None:
            continue
        mine = {w.split(":", 1)[1] for w in who if w.startswith("线:")}
        for lk, a, b in segs:
            if "+".join(lk.wids) in mine:
                continue                       # 线终止在这个孔上 ⇒ 不是"盖住" ✓
            if BC.same_pt(a, hp) or BC.same_pt(b, hp):
                continue
            f = BC.obscures(a, b, hp)
            if f >= BC.OBSCURE_LIMIT:
                v2.append("%s（%s ✓）被 %s 盖住 %.0f%%"
                          % (hid, "、".join(who), "+".join(lk.wids), f * 100))
    bad["② 遮挡接线孔"] = v2

    # ③ 重叠
    v3 = []
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            (l1, a1, b1), (l2, a2, b2) = segs[i], segs[j]
            if BC.seg_overlap(a1, b1, a2, b2):
                v3.append("%s 与 %s 重叠 (%.0f,%.0f)->(%.0f,%.0f)"
                          % ("+".join(l1.wids), "+".join(l2.wids), a1[0], a1[1], b1[0], b1[1]))
    bad["③ 引线重叠"] = v3

    # ④ **用到的孔不得落在别的元件的本体框内** ✓（用户 2026-09-27 报：
    #    `Wire90012903` 接在 `pin32E`(288,108) ✓，而它在 LED2 本体框 277.6..298.4 × 79.6..109.4 内 ✗
    #    ⇒ 物理上插不进去 ✓；旧版这里只是一行占位字符串 ✗ ⇒ **从来没查过** ✓）
    v4 = []
    rects, missed = body_rects(path)
    for hid, who in sorted(ends.items()):
        hp = BC.hole_xy(hid, boff)
        if hp is None:
            continue
        owners = {w.split(":", 1)[1].split(".")[0] for w in who if w.startswith("脚:")}
        for ttl, r in rects:
            if ttl in owners:
                continue                       # 自己的脚当然在自己板子底下 ✓
            if not (r[0] - 1e-6 <= hp[0] <= r[2] + 1e-6
                    and r[1] - 1e-6 <= hp[1] <= r[3] + 1e-6):
                continue
            # ★ 分两档**如实**报 ✓（2026-09-27 ✓）：用户手工的两版里都有"孔心正好压在框边"的写法 ✓
            #   ⇒ 该不该算违规**由用户定** ✗ ⇒ 工具只分档，不替人下结论 ✗。
            m = min(hp[0] - r[0], r[2] - hp[0], hp[1] - r[1], r[3] - hp[1])
            v4.append("%s（%s）在 %s 的本体框内 —— %s（框 %g,%g..%g,%g ✓ 孔 (%g,%g) ✓ 离最近边 %.2f 单位 ✓）"
                      % (hid, "、".join(who), ttl,
                         "**深在框内 ⇒ 物理插不进** ✗" if m > 1.0
                         else "**贴着框边 ⚠ 需人判断**",
                         r[0], r[1], r[2], r[3], hp[0], hp[1], m))
    # ★★ 2026-10-09 ✓ 分档 ✓：**量不到框**的（本板实测 6 件：`RC` 两块网标签 ✓、
    #   `Ground1/2` ✓、`Via1/2` ✓ —— 都是**原理图/PCB 专有**的 core 件 ✓，
    #   它们的 `.fzp` 在 `:/resources/parts/core/` 里、**磁盘上没有** ✗）
    #   ⇒ 归「**未验证**」⚠ 并**不计入违规** ✓（不然"面包板 0 违规"永远做不到 ✓，
    #     而它们**根本不在面包板上** ✓ —— 详见 `README.md` §六十七 ✓）。
    for m in missed[:6]:
        print("     ⚠ ④ 未验证（不算违规 ✓）：%s" % m)
    bad["④ 孔在本体下"] = v4

    # ⑤ 一条 bus 两个网（★★ 2026-09-27 扩到**整条 bus** ✓ —— 原来只比"同一个孔" ✗，
    #    §5b-5② 的"实物短接"（同一块 5 孔/50 孔铜片上挂两个网 ✓）根本查不出来 ✗）
    #    ★ 用的孔→网映射来自 `net_terminals()` ✓（与 ⑥ 连通检查**同一份** ✓，不另写 ✗）。
    v5 = []
    nets_map, plug_of = net_terminals(path)      # ★ 一份 ✓（⑤/⑥/豁免判据都用它 ✓）
    net_of_hole = {}
    for net, terms in nets_map.items():
        for t in terms:
            if re.match(r"^pin\d+[A-Za-z]$", t):
                net_of_hole.setdefault(t, set()).add(net)
    for i, bus in enumerate(board_buses(path), 1):
        got = {}
        for hid in bus:
            for net in net_of_hole.get(hid, ()):
                got.setdefault(net, []).append(hid)
        if len(got) > 1:
            v5.append("bus#%d %s 上挂着 %s ⇒ **实物短接** ✗"
                      % (i, ",".join(bus),
                         " / ".join("%s@%s" % (n, ",".join(h)) for n, h in sorted(got.items()))))
    bad["⑤ bus 短接"] = v5

    # ⑥ 连通（用 孔/bus + 引线 + 脚 建并查集 ✓）
    par = {}
    mi2ref = {}
    for e in sketch_root(path).iter("instance"):
        if e.get("modelIndex") is not None:
            mi2ref[e.get("modelIndex")] = (e.findtext("title") or "").strip()

    def find(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    def uni(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            par[ra] = rb

    for b in board_buses(path):
        first = None
        for hid in b:
            if first is None:
                first = hid
            uni(first, hid)
    for lk in real:
        hs = [h for h, _m in lk.holes]
        for h in hs[1:]:
            uni(hs[0], h)
        for cid, mi in lk.pins:
            ref = mi2ref.get(mi)
            if ref is None or not hs:
                continue
            # 线接在元件脚上（例如裸焊盘 EPAD ✓）⇒ 把那个脚和这条线的孔并到一起 ✓
            uni("pin@%s.%s" % (ref, cid), hs[0])
    # ★★ 2026-09-27 补（用户 2026-09-27 追问：「C2 有极性吗？如果没有，何来接反一说？」✓）：
    #   ⑥ 比的是"**规格说的成员** ↔ **实际接线**"✓ ⇒ **两脚、无极性元件**（电容/电阻 ✓）
    #   的两只脚落在**同一对网络的两条 bus** 上时 ✓，"账实不符"必然出现 ✓ ——
    #   但电气上**完全等价** ✓（电容跨在 5V/GND 之间，哪只脚在哪条轨都一样 ✓）
    #   ⇒ 这类**只提示、不算违规** ✗ ✓。
    #   ★ 判据必须**成对** ✓：要"这只脚住进了对方的网 ✓ **且** 那只脚也住进了对方的网 ✓"
    #     ⇒ 真孤岛（只一只脚没接上 ✗）**不会**被豁免 ✓（不放过真断网 ✓）。
    def _swap_info():
        """⇒（提示行 ✓，要豁免的成员集合 ✓）"""
        spec, real = {}, {}
        for net2, terms2 in nets_map.items():
            for t2 in terms2:
                if t2.startswith("pin@"):
                    ref2, cid2 = t2[4:].split(".", 1)
                else:
                    ref2, cid2 = plug_of.get(t2, ("?", "?"))
                spec.setdefault(ref2, {})[cid2] = net2
        for h2, (ref2, cid2) in plug_of.items():
            real.setdefault(ref2, {})[cid2] = h2
        notes, excused = [], set()
        for ref2, cmap in sorted(spec.items()):
            if len(cmap) != 2:
                continue                      # 只看两脚件 ✓
            (c1, n1), (c2, n2) = sorted(cmap.items())
            if n1 == n2:
                continue
            h1, h2 = real.get(ref2, {}).get(c1), real.get(ref2, {}).get(c2)
            if not h1 or not h2:
                continue

            def _nbr_nets(hid, skip):
                c0, got = find(hid), set()
                for net3, terms3 in nets_map.items():
                    for t3 in terms3:
                        if t3 in skip:
                            continue
                        if find(t3) == c0:
                            got.add(net3)
                return got

            if n2 in _nbr_nets(h1, {h1, h2}) and n1 in _nbr_nets(h2, {h1, h2}):
                notes.append("%s 两只脚对调：（规格 %s=%s / %s=%s；实际 %s 在 %s 的轨上、"
                             "%s 在 %s 的轨上 ✓）⇒ **无极性两脚件 ⇒ 电气等价 ✓**"
                             "（⚠ 若它其实是有极性件 ⇒ 必须人看 ✗）"
                             % (ref2, c1, n1, c2, n2, c1, n2, c2, n1))
                excused.update((h1, h2))
        return notes, excused

    v6_notes, _excused = _swap_info()
    v6 = []
    for net, terms in sorted(nets_map.items()):
        use = [t for t in terms if t not in _excused]
        comps = {}
        for t in use:
            comps.setdefault(find(t), []).append(t)
        if len(comps) > 1:
            v6.append("%s 不连通：%s" % (net, " | ".join(sorted(",".join(v) for v in comps.values()))))
    bad["⑥ 网连通"] = v6

    # ⑦ ★★ 2026-12-24 补：**没在网表里的脚，不许落在「别的网」的列（铜片）上** ——
    #   就是这条漏掉了 §10.1 那个坑：图 117 里 `U1` pin4（`PD7/RST`）落在 `pin27G`，
    #   而 `pin27H/I/J` 是 `DATA_IN_C` ⇒ 同一块 5 孔铜片 ⇒ **每来一帧就把芯片按死**（灯常白、一帧收不到）。
    #   ★ 判据用 `EXPECT`（按连接器号 ✓ 006 的 `.fzp` 里脚名是空的，`NETS` 的 `name2cid` 对不上）
    #     ⇒ 一个脚「算不算接了」= 它在不在 `EXPECT` 里；「别的网」= 同一条 bus 上有没有 `EXPECT` 的脚
    #     或 `net_terminals()` 认出来的网端子（两条都算 ✓）。
    v7 = []
    assigned = set()
    for _n, pins in (getattr(nets_module(), "EXPECT", None) or {}).items():
        for p in pins:
            if "." in p:
                r, c = p.split(".", 1)
                assigned.add((r, c))
    assigned_holes = {h for h, (r, c) in plug_of.items() if (r, c) in assigned}
    bus_of = {}
    for b in board_buses(path):
        for hid in b:
            bus_of[hid] = b
    for hid, (ref, cid) in sorted(plug_of.items()):
        if (ref, cid) in assigned:
            continue                                  # 网表里接了的，⑤ 会管它 ✓
        hit = {}
        for h2 in bus_of.get(hid, [hid]):
            if h2 == hid:
                continue
            o2 = plug_of.get(h2)
            if o2 is not None and o2[0] == ref:
                continue                              # 同一颗件的别的脚（转接板/排针那种一排脚天然同列 ✓）
            if h2 in assigned_holes:
                hit.setdefault("（EXPECT 里的脚）", []).append(h2)
            for n2 in net_of_hole.get(h2, ()):
                hit.setdefault(n2, []).append(h2)
        if hit:
            v7.append("%s（%s.%s，**网表里没接**）和 %s 落在同一条铜片上（%s）⇒ **实物短接** ✗"
                      % (hid, ref, cid, " / ".join(sorted(hit)),
                         ", ".join(sorted({h for vv in hit.values() for h in vv}))))
    bad["⑦ 未接脚压别网"] = v7

    for k in sorted(bad):
        v = bad[k]
        mark = "✓" if not v else "✗"
        print("   %s %-14s %d 处" % (mark, k, len(v)))
        for line in v[:6]:
            print("        %s" % line)
    # ★ 已解释的"两脚件对调"⇒ **提示**（不计入违规数 ✓，退出码也不受影响 ✓）
    for nt in v6_notes:
        print("   ~ %-14s %s   ← 提示：不算违规 ✓" % ("⑥ 说明", nt))
    return sum(len(v) for k, v in bad.items())


def main(paths):
    rc = 0
    for p in paths:
        rc += check(p)
    print("\n合计违规 %d 处" % rc)
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    _argv = sys.argv[1:]
    if PD is not None:                        # `--nets=<项目数据.py>`（缺省 pixel_nets.py）
        _nf, _argv = PD.strip_argv(_argv, "--nets")
        NETS_FILE = _nf
    sys.exit(main(_argv))
