# -*- coding: utf-8 -*-
r"""`pixel-main1node-breadboard.fzz`：U1（链主控）＋ N_U1（节点）⇒ **TSSOP20** `CH32V006F8P7`

★ 2026-12-25 晚 用户：「这个图不对，我用的是 tssop 版本的 006，请修改」＋「U1 和 N_U1 都换」
  ＋「脚注/标注写 u1-master-006.hex、chain-node-006.hex、目标 CH32V002/4/5/6/7」。

12-25 白天把 U1 换成了 **QFN20** 的 `CH32V006F8U7`（与 `CH32V003F4U6` 逐脚同 ⇒ 孔位一个没动），
可用户手上的片子是 **TSSOP20 `CH32V006F8P7`** ⇒ **脚序整体 +3 位**：

| 信号 | QFN / 003 conn | 旧孔 | TSSOP conn | 新孔 | 改哪儿 |
|---|---|---|---|---|---|
| VDD | 5 | 39H | 8 | **36H** | 5V 跳线 ⇒ `36J ↔ 36Y` |
| VSS | 3 | 41H | 6 | **38H** | GND 跳线 ⇒ `38J ↔ 39Z`（⚠ col 38 没有轨孔：轨道每 6 列断一次）|
| PD2 (`CHAIN_DATA`) | 15 | 40D | 18 | **43D** | 链线终点 `40C` → `43C` |
| PD5（UB / LA1）| 18 | 43D | 1 | **43H** | 两根都得绕到**上排**（同 bus 只剩 row I/J 露在本体外）|
| PD6（UA）| 19 | 44D | 2 | **42H** | 同上 |
| PD1 (`SWIO`) | 14 | 39D | 17 | **42D** | LINK2 的 DIO 跳线 `39B` → `42B` |

★★ 为什么 PD5/PD6 那两根要绕一大圈：转接板本体（x 306…400.5 / y 58.5…121.5）把 row G…D 盖住了
  ⇒ 上排（row H）那些脚的 bus 里**只有 row I(54) / row J(45) 的孔露在板子外面** ⇒
  「U2 下排那两根」必须从屏与 U1 之间的缝（`x=300.6` / `304.4`）爬到板子上沿，
  再沿 `y=49.5`（row J↔I 之间）落 `pin42I`、沿 `y=56.5`（row I↔本体上沿之间）落 `pin43I`
  ⇒ **一根轨道竖线都不跨（0 交叉）** ✓（`build_main_bb.py` 里主板那张图是同一套走法 ✓）

⚠ 警告：这张图上有**用户手改的摆位**（`J1`/`J2`/`J3`/`LINK2` 挪过、`W_CABLE` 是 3P 线元件）
  ⇒ **不能跑 `build_main1node_bb.py` 重生成**（会把手改冲掉 ✗）⇒ 本源文件**就地改**；
  节点那半直接换成 `pixel-breadboard118.fzz` 的面包板视图（118 已经是 TSSOP 版、8 张网重落过 ✓）。

用法:
    py -3.13 -X utf8 swap_006tssop_main1node.py pixel-main1node-breadboard.fzz _work\m1n_tssop.fzz
    （检查过闸门后 `cp` 覆盖回去；再 `render_bb.py` 重出预览）
"""
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r"F:\git\fritzing-parts-langhua\tools")
import bb_legend3 as LG                                              # noqa: E402
import build_system_bb as SB                                         # noqa: E402
import rework_u1_006 as RW                                           # noqa: E402

LIB = Path(r"F:\git\fritzing-parts-langhua")
NODE_SRC = HERE / "pixel-breadboard118.fzz"
NODE_DX, NODE_DY = 198.0, 423.0          # ★ 和原来那版一致（`W_CABLE` 的 6 个锚点正好落在 J3 / N_J1 上）
MI_NODE = 100_000_000
NEW_PART = "CH32V006F8P7"
OLD_PARTS = ("CH32V003F4U6", "CH32V006F8U7")
C_UA, C_UB, C_LA = "#8c3b00", "#fa50e6", "#ab58a2"

# 旧节点块里**没有 `N_` 前缀**的那几个（用户 12-21 手改 / 早期搬进来的）⇒ 也得一起删 ✓
NODE_EXTRA = ("RC", "Wire200000009", "Wire200000010", "Wire200000011", "Wire200000012")

NOTE_FW_OLD = ("⑤ 固件：U2 = firmware/main-mcu｜U1 = firmware/chain-iap 的 u1-master-006.hex（读数版，006）"
               "｜节点 = chain-node.hex（含 READV 读数回传 ＋ rc.c 的 ADC 采样）")
NOTE_FW_NEW = ("⑤ 固件：U2 = firmware/main-mcu｜U1 = firmware/chain-iap 的 u1-master-006.hex"
               "｜节点 = firmware/chain-iap 的 chain-node-006.hex（含 READV 读数回传 ＋ rc.c 的 ADC 采样）")
NOTE_EXTRA = ("⑧ 两颗 MCU 都是 TSSOP20 的 CH32V006F8P7 ⇒ WCH-LinkUtility 的烧录目标"
              "统一选 CH32V002/4/5/6/7（U1 用 LINK2 的 DIO/GND、节点用 LINK1）")
LABEL_OLD, LABEL_NEW = "节点 MCU（CH32V003）", "节点 MCU（CH32V006 TSSOP20）"


def logo_of(e):
    for p in e.iter("property"):
        if p.get("name") == "logo":
            return p.get("value")
    return None


def color_of(e):
    for p in e.iter("property"):
        if p.get("name") == "color":
            return p.get("value")
    return "#111111"


def set_text(d, old, new):
    """把图上的那句字换个内容（宽/高/viewBox 一起重算 —— `bb_legend3.make_text` 同一套 ✓）"""
    host = d.host
    idx = next((i for i, e in enumerate(host) if logo_of(e) == old), None)
    if idx is None:
        raise SystemExit("✗ 图上找不到那句字：%s" % old)
    e = host[idx]
    g = e.find("views/breadboardView/geometry")
    x, y = float(g.get("x") or 0.0), float(g.get("y") or 0.0)
    ne = LG.make_text(e, int(e.get("modelIndex")), new, color_of(e), x, y,
                      LG.W_CJK * len(new), LG.H_TITLE, LG.FONT_ROW)
    host[idx] = ne
    d.log.append("  文字「%s」→「%s」" % (old, new))


def add_text(d, text, y):
    """在脚注区（x=0）再加一行字 —— 拿现成的脚注件当模板 ✓"""
    host = d.host
    tmpl = next(e for e in host if "LogoText" in (e.get("moduleIdRef") or ""))
    mi = max(int(e.get("modelIndex")) for e in host.iter("instance")) + 1
    host.append(LG.make_text(tmpl, mi, text, "#222222", 0.0, y,
                             LG.W_CJK * len(text), LG.H_TITLE, LG.FONT_ROW))
    d.log.append("  ＋脚注一行（y=%g）%s" % (y, text))


def add_node_block(d):
    """删掉旧节点块（116 的 003/QFN 那版）⇒ 换成 118 的 TSSOP 那版 ✓"""
    host = d.host
    gone = [e for e in list(host)
            if (e.findtext("title") or "").startswith("N_")
            or (e.findtext("title") or "") in NODE_EXTRA]
    for e in gone:
        host.remove(e)
    insts, _bundle = [], {}
    blocks = SB.add_block(insts, _bundle, NODE_SRC, NODE_DX, NODE_DY, "N_", MI_NODE)
    for e in insts:
        host.append(e)
    d.log.append("  节点块：删 %d 个、搬来 %d 个（118 的 TSSOP 版）" % (len(gone), len(insts)))

    # `W_CABLE` 的 B 端 3 个脚 + 新 `N_J1` 的反向记账（节点件的 modelIndex 变了 ✓）
    wc, nj1 = d.inst("W_CABLE"), blocks["J1"]
    for k in range(3):
        c = d.conn(wc, "connector%d" % (k + 3))
        for t in c.find("connects"):
            if (t.get("layer") or "") == "breadboard":
                t.set("modelIndex", nj1.get("modelIndex"))
        d._add(d.conn(nj1, "connector%d" % k), "connector%d" % (k + 3),
               wc.get("modelIndex"), "breadboard")
    d.log.append("  W_CABLE ↔ N_J1 重接 3 根（新 N_J1 mi=%s）" % nj1.get("modelIndex"))


def swap_u1(d):
    u1 = d.inst("U1")
    u1.set("moduleIdRef", NEW_PART)
    u1.set("path", re.sub(r"CH32V006F8U7", NEW_PART, u1.get("path") or ""))
    for p in u1.iter("property"):
        if p.get("value") and "CH32V006F8U7" in p.get("value"):
            p.set("value", p.get("value").replace("CH32V006F8U7", NEW_PART))
    d.log.append("  U1 → %s（脚还插原来的孔，线靠下面几条改）" % NEW_PART)


def rewire(d):
    # ── 5V / GND 进轨那两根 ────────────────────────────────────────────────
    d.to_hole("Wire90024107", "connector0", "pin36J")
    d.to_hole("Wire90024107", "connector1", "pin36Y")
    d.to_hole("Wire90024108", "connector0", "pin38J")
    d.to_hole("Wire90024108", "connector1", "pin39Z")

    # ── CHAIN_DATA 的终点：pin40C → pin43C ────────────────────────────────
    d.to_hole("Wire90024127", "connector1", "pin43C")

    # ── UA（U2.PA9 → U1.PD6）：左边缝 x=300.6 → 走廊 y=49.5 → pin42I ────────
    d.bend("Wire90024115", "connector1", (71.9347, 300.0))
    d.bend("Wire90024116", "connector0", (71.9347, 300.0))
    d.bend("Wire90024116", "connector1", (300.6, 300.0))
    d.drop("Wire90024117")
    d.path([(300.6, 300.0), (300.6, 49.5), (378.0, 49.5), (378.0, 54.0)], C_UA,
           ("wire", "Wire90024116", "connector1"), ("hole", "pin42I"))

    # ── UB（U2.PA10 → U1.PD5）：左边缝 x=304.4 → 走廊 y=56.5 → pin43I ───────
    d.bend("Wire90024112", "connector1", (80.9313, 307.0))
    d.bend("Wire90024113", "connector0", (80.9313, 307.0))
    d.bend("Wire90024113", "connector1", (304.4, 307.0))
    d.drop("Wire90024114")
    d.path([(304.4, 307.0), (304.4, 56.5), (387.0, 56.5), (387.0, 54.0)], C_UB,
           ("wire", "Wire90024113", "connector1"), ("hole", "pin43I"))

    # ── LINK2 DIO → U1.SWIO（42 列 A–E）：终点 pin39B → pin42B ──────────────
    #   ★ 两根线接头那一点**两头都要挪**（`Wire200000040.connector1` ＋ `Wire200000041.connector0`）
    #     —— 只挪一头会留 7.6 mm 的断口（12-25 23:4x 用户截图「都没有插入孔中」就是这里 ✗）
    d.bend("Wire200000040", "connector1", (387.569, 139.933))
    d.bend("Wire200000041", "connector0", (387.569, 139.933))
    d.to_hole("Wire200000041", "connector1", "pin42B")

    # ── LA1 CH0 → U1.PD5（43 列 F–J）：整条重画，走板子上沿 y=49.5 → pin43J ──
    for w in ("Wire200000042", "Wire200000044", "Wire200000050"):   # ★ 第三根标题叫 050、modelIndex 是 058
        d.drop(w)
    d.path([(531.0, 54.0), (531.0, 49.5), (391.5, 49.5), (387.0, 45.0)], C_LA,
           ("hole", "pin59I"), ("hole", "pin43J"))


def fix_zip(zpath):
    """zip 里：删掉两个旧件的文件、补上 `CH32V006F8P7` 那 5 个（库仓里拿 ✓）"""
    z = zipfile.ZipFile(zpath)
    items = [(i.filename, z.read(i.filename)) for i in z.infolist()]
    z.close()
    out = [(n, b) for n, b in items if not any(op in n for op in OLD_PARTS)]
    src = LIB / "svg" / NEW_PART
    for pat in ("part.%s.fzp", "svg.breadboard.%s_*", "svg.icon.%s_*",
                "svg.pcb.%s_*", "svg.schematic.%s_*"):
        for p in sorted(src.glob(pat % NEW_PART)):
            if "byHand" in p.name:
                continue
            out.append((p.name, p.read_bytes()))
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zo:
        for n, b in out:
            zo.writestr(n, b)
    return len(items), len(out)


def qc2(d):
    """写前自检（★ 两张板：孔名要按 **板子的 modelIndex** 分命名空间 ✓，`RW.Doc.qc` 不分会误报）"""
    bad, have, ends = [], {}, {}
    for e in d.host:
        vw = e.find("views")
        bv = vw.find("breadboardView") if vw is not None else None
        cs = bv.find("connectors") if bv is not None else None
        have[e.get("modelIndex")] = (e.findtext("title"), {c.get("connectorId") for c in (cs or [])})
    boards = {e.get("modelIndex") for e in d.host
              if (e.get("moduleIdRef") or "").startswith("Breadboard-")}
    for e in d.host:
        vw = e.find("views")
        bv = vw.find("breadboardView") if vw is not None else None
        cs = bv.find("connectors") if bv is not None else None
        for c in (cs or []):
            tg = c.find("connects")
            for k in (tg if tg is not None else []):
                tmi, tcid = k.get("modelIndex"), k.get("connectorId")
                if tmi not in have or tcid not in have[tmi][1]:
                    bad.append("悬空引用：%s.%s → mi=%s / %s"
                               % (e.findtext("title"), c.get("connectorId"), tmi, tcid))
                elif tmi in boards and (k.get("layer") or "") == "breadboardbreadboard":
                    ends.setdefault((tmi, tcid), []).append(e.findtext("title"))
    for (tmi, tcid), ws in sorted(ends.items()):
        if len(ws) > 1:
            bad.append("孔 %s（板 %s）有 %d 个导线端点：%s" % (tcid, tmi, len(ws), ", ".join(ws)))
    return bad


def main(argv):
    src, out = argv[0], argv[1]
    RW.BOFF = (0.0, 0.0)                     # 这张图里主板那半本来就在规范坐标上 ✓
    d = RW.Doc(src)

    add_node_block(d)
    swap_u1(d)
    rewire(d)
    set_text(d, LABEL_OLD, LABEL_NEW)
    set_text(d, NOTE_FW_OLD, NOTE_FW_NEW)
    add_text(d, NOTE_EXTRA, 812.0)          # ⑦ 那行在 y=798 ⇒ 新行 812（+14 一格 ✓）

    print("\n".join(d.log))
    bad = qc2(d)
    if bad:
        print("✗ 自检 %d 条不过 ⇒ 不写文件：" % len(bad))
        for b in bad[:20]:
            print("   " + b)
        return 1
    d.save(out)
    print("✓ 自检过（悬空引用 0）；写出 %s" % out)
    n0, n1 = fix_zip(out)
    print("   zip 条目 %d → %d（删 %s 的件、补 %s）" % (n0, n1, "/".join(OLD_PARTS), NEW_PART))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
