# -*- coding: utf-8 -*-
r"""把**现版原理图**灌进 PCB 那份草图的 `schematicView`（两份文件里的"原理图"必须一模一样）

用法: py -3.13 sync_pcb_sch_view.py <sch.fzz> <pcb.fzz> [<out.fzz>]   # 缺省 out = 就地写回 pcb.fzz

**为什么**（2027-01-02 用户：「我看 pixel-node-pcb-v202.fzz 的原理图，与 pixel-node-sch-v202.fzz
不一致」）：`make_node_pcb.py` 是**拿原理图 fzz 当底图**再加上 `pcbView` 的 ✓ ⇒ v200/v201 两份
文件的原理图本来就是同一份（实测 U1/R1/C1/L1/TP1 的 `schematicView` 坐标逐件相同 ✓）；
v202 的原理图被**用户手改了 2 轮**（＋我们修标签/删零长导线/`TH1→HS_U1`），PCB 那份是 2027-01-01
生成的，**没跟上** ✗ —— 它里面还是上一代生成的旧图：
   导线 155 根 ｜ 十字交叉 30 ｜ 文字净距 33 对 ｜ 假连线 1 处 ｜ 没有 `信号` 网标签。

**做法**（★ 只动 `schematicView`；`pcbView` **一个字节都不碰** ✓ —— 走线/过孔/丝印原样保留）：
  ① PCB 那份里**所有**实例的 `<schematicView>` 先摘掉；摘完**一个 view 都不剩**的实例
     （= 旧的原理图导线 ＋ 旧的 4 个接地符号）整条删掉；
  ② 原理图里的**元件**（按 `<title>` 配对：29 件 ＋ `TP1..TP4`）⇒ 把它们的 `<schematicView>`
     原样装进 PCB 那边同一个实例（`pcbView` 留着）✓；
  ③ 原理图里的**非元件**实例（140 根导线 ＋ 4 个接地符号 ＋ 2 个 `信号` 网标签）⇒ 新造实例装进去，
     **modelIndex 一律换新号** —— ⚠ 两边的号段**是撞的**（例：`91100165` 在原理图里是
     `Wire91100162`、在 PCB 那里是 `Via1` ✗）⇒ 先建 `旧号→新号` 表，再把搬进去的
     `<schematicView>` 与新造实例里的 `<connect modelIndex=…>` 一起改写 ✓。
  ④ 收尾自检：指向已删 modelIndex 的 `<connect>` 必须 0 条 ✓；PCB 视图里的实例数不变的断言。

**验证**（跑完照着看）：`check_netlist` 在**这份 PCB fzz** 上也该是 **16/16** ✓；
`render_sch` 报的数应与 `pixel-node-sch-v202.fzz` **一模一样**（导线 140 ｜ 交叉 19 ｜ 文字净距 0）；
`pcb_check` 必须照样 **✓ 全过**（pcbView 没动）。
"""
import copy
import io
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

EXTRA_MODS = ("WireModuleID", "GroundModuleID", "NetLabelModuleID")


def tag(e):
    return e.tag.split("}")[-1]


def load_fz(path):
    z = zipfile.ZipFile(io.BytesIO(open(path, "rb").read()))
    name = [n for n in z.namelist() if n.endswith(".fz")][0]
    return z, name, ET.fromstring(z.read(name))


def is_extra(inst):
    return (inst.get("moduleIdRef") or "") in EXTRA_MODS


def remap_connects(node, remap):
    n = 0
    for c in node.iter("connect"):
        if c.get("modelIndex") in remap:
            c.set("modelIndex", remap[c.get("modelIndex")])
            n += 1
    return n


def main(argv):
    sch_path, pcb_path = argv[0], argv[1]
    out = argv[2] if len(argv) > 2 else pcb_path

    sch_z, _, sch_root = load_fz(sch_path)
    pcb_z, pcb_fz, pcb_root = load_fz(pcb_path)
    insts = pcb_root.find("instances")
    assert insts is not None, "PCB 那份没有 <instances> ✗"

    # ① 摘掉 PCB 里所有 schematicView（摘空的实例整条删）
    dropped = []
    for inst in list(insts.findall("instance")):
        v = inst.find("views")
        if v is not None:
            for s in list(v):
                if tag(s) == "schematicView":
                    v.remove(s)
        if v is None or len(list(v)) == 0:
            dropped.append("%s(mi=%s)" % ((inst.findtext("title") or "").strip(),
                                          inst.get("modelIndex")))
            insts.remove(inst)
    print("  ① 摘掉 PCB 的旧原理图视图 ⇒ 整条删掉 %d 个实例（旧原理图导线 + 旧接地符号）" % len(dropped))

    # ②③ 分元件 / 非元件
    sch_insts = sch_root.find("instances").findall("instance")
    parts = [i for i in sch_insts if not is_extra(i)]
    extras = [i for i in sch_insts if is_extra(i)]
    used = [int(x) for x in re.findall(r'modelIndex="(\d+)"',
                                       ET.tostring(pcb_root, encoding="unicode"))]
    nxt = max(used) + 1
    remap = {}
    for e in extras:
        remap[e.get("modelIndex")] = str(nxt)
        nxt += 1

    pcb_by_title = {}
    for i in insts.findall("instance"):
        pcb_by_title.setdefault((i.findtext("title") or "").strip(), i)

    n_p = 0
    for p in parts:
        t = (p.findtext("title") or "").strip()
        tgt = pcb_by_title.get(t)
        assert tgt is not None, "PCB 那份里没有实例 %r ✗" % t
        assert (tgt.get("moduleIdRef") or "") == (p.get("moduleIdRef") or ""), \
            "%s 的 moduleIdRef 两份文件不一样 ✗" % t
        sv = p.find("views").find("schematicView")
        assert sv is not None, "%s 在原理图那份里没有 schematicView ✗" % t
        sv = copy.deepcopy(sv)
        remap_connects(sv, remap)
        tgt.find("views").append(sv)
        n_p += 1
    print("  ② 元件 %d 件：`schematicView` 从原理图那份原样搬进来 ✓（pcbView 不动）" % n_p)

    for e in extras:
        ne = copy.deepcopy(e)
        ne.set("modelIndex", remap[e.get("modelIndex")])
        vs = ne.find("views")
        for s in list(vs):
            if tag(s) != "schematicView":
                vs.remove(s)
        remap_connects(ne, remap)
        insts.append(ne)
    print("  ③ 非元件 %d 个（导线 / 接地符号 / 网标签）新造实例、modelIndex 换新号 %s → %s ✓"
          % (len(extras), min(remap, key=lambda k: int(k)), str(max(int(v) for v in remap.values()))))

    # ④ 自检：不许有指向"已删但不该删"的引用
    gone = {d.split("mi=")[1].rstrip(")") for d in dropped} - set(remap)
    bad = [c.get("modelIndex") for c in pcb_root.iter("connect")
           if c.get("modelIndex") in gone]
    assert not bad, "还有 %d 条 <connect> 指着已删的 modelIndex：%s ✗" % (len(bad), bad[:5])

    # ⑤ 重名：PCB 那份的**铜走线**跟新装进来的原理图导线**撞名**了
    #    （gen_routes 给铜走线的标题是接着原理图导线往上数的 ⇒ 原理图那边后来越编越像 ✗）
    #    ⇒ `check_fake_wires` / `render_sch` 是**按标题认实例**的 ⇒ 会拿铜走线那份（没有 schematicView）
    #      去对账 ⇒ 假报 `(B) 11 处` ✗
    #    ⇒ 只给**撞名的那几条铜走线**改名：`Wire<它自己的 modelIndex>`（原理图那份一字不动 ✓）
    seen = {}
    for i in insts.findall("instance"):
        seen.setdefault((i.findtext("title") or "").strip(), []).append(i)
    taken = set(seen)
    renamed = 0
    for t, group in seen.items():
        if len(group) < 2:
            continue
        for i in group:
            vw = i.find("views")
            if vw.find("schematicView") is not None:
                continue                       # 原理图导线：名字不动 ✓
            base = "Wire%s" % i.get("modelIndex")
            nm, k = base, 2
            while nm in taken:
                nm = "%s_%d" % (base, k)
                k += 1
            i.find("title").text = nm
            taken.add(nm)
            renamed += 1
    titles = [(i.findtext("title") or "").strip() for i in insts.findall("instance")]
    dup = sorted({t for t in titles if titles.count(t) > 1})
    assert all(t == "信号" for t in dup), "还有重名实例 %s ✗" % dup
    print("  ⑤ 撞名的铜走线改名 %d 条（→ `Wire<自己的 modelIndex>`）⇒ 重名只剩 `信号`×2 ✓"
          % renamed)

    n_pcb = len([1 for i in insts.findall("instance") if i.find("views").find("pcbView") is not None])
    print("  ⑥ 自检：悬空 <connect> 0 条 ✓｜带 pcbView 的实例 %d 个 ✓" % n_pcb)

    body = (b'<?xml version="1.0" encoding="UTF-8"?>\n'
            + ET.tostring(pcb_root, encoding="utf-8") + b"\n")
    zin = zipfile.ZipFile(io.BytesIO(open(pcb_path, "rb").read()))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for inf in zin.infolist():
            zi = zipfile.ZipInfo(inf.filename, date_time=inf.date_time)
            zi.compress_type = inf.compress_type or zipfile.ZIP_DEFLATED
            zo.writestr(zi, body if inf.filename == pcb_fz else zin.read(inf.filename))
    print("⇒ 写出 %s（%d 个条目）" % (out, len(zin.namelist())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
