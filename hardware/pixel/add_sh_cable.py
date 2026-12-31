# -*- coding: utf-8 -*-
r"""把主板 `J3` ↔ 节点 `N_J1` 的三根手画线换成一个「线」元件（`W_CABLE` = 零件 `SH1.0-3P-cable`）。

用法: `py -X utf8 add_sh_cable.py <in.fzz> <out.fzz>`

★ **零件本体在元件库仓**（2026-12-21 搬过去 ✓）：`fritzing-parts-langhua/svg/SH1.0-3P-cable/gen_part.py`
  —— 三视图（icon / breadboard / schematic，★ 没有 pcb）＋ 画面参数 `PARAMS` 都在那份里；
  它写 4 个源文件并重打 `fzpz/SH1.0-3P-cable.fzpz`。**本脚本只改 `.fzz` 的摆放**（不生成零件）✓
- 6 个脚 = 插头 A 的 1/2/3（`connector0..2`）＋ 插头 B 的 1/2/3（`connector3..5`），
  fzp 里 3 条 `<bus>` 把 A_i ↔ B_i 连起来（= 现实里就是一根线 ✓）
- 图上：电连接点（connector 锚点，看不见）= J3 的三个脚（(423,81)(432,81)(441,81)）、
  N_J1 的三个脚（(495,486)(504,486)(513,486)）⇒ 实例 geometry = **(414, 45)**
  （SVG 里 A 锚点在 (9,36)(18,36)(27,36)、B 锚点在 (81,441)(90,441)(99,441)；
   6 个点全 ≡0 mod 9 且间距 Δ=(72,405)=8×45 格 ⇒ 从元件箱新拖一根出来两头都能吸到面包板孔 ✓
   ★ 为此发布稿里节点板那一侧随这次改动整体挪了 (-2,+3)）
  ★ 2027-01-01：零件画布裁到最小 ⇒ **元件原点右移 18 单位**（锚点 x 27… → 9…）⇒ 实例 x 396 → **414**
    （绝对位置 (423,81)… 一分没变 ✓；老草图里的实例要 +18 才不跑位）
- ★ 插头图形画在 `J3` / `N_J1` 的卡座上（socket），不是压在排线孔上
- 把旧的三根手画线（`Wire200000000..008` 共 9 段）删掉、`<connect>` 清干净
"""
import re, sys, zipfile

PART_ID = "SH1.0-3P-cable"
OLD_WIRES = ["20000000%d" % i for i in range(9)]
J3_MI, NJ1_MI = "90024005", "190012715"


def inst_block(mi):
    conns = {
        "connector0": [(0, J3_MI)], "connector1": [(1, J3_MI)], "connector2": [(2, J3_MI)],
        "connector3": [(0, NJ1_MI)], "connector4": [(1, NJ1_MI)], "connector5": [(2, NJ1_MI)],
    }
    blocks = []
    for cid in ("connector0", "connector1", "connector2", "connector3", "connector4", "connector5"):
        links = "\n".join(
            '    <connect connectorId="connector%d" modelIndex="%s" layer="breadboard"/>' % (tc, tm)
            for tc, tm in conns[cid])
        blocks.append(
            '<connector connectorId="%s" layer="breadboard">\n'
            '    <geometry x="0" y="0"/>\n'
            '    <connects>\n%s\n    </connects>\n'
            '   </connector>' % (cid, links))
    return ('<instance moduleIdRef="%s" modelIndex="%d" path="C:/Users/huaru/Documents/Fritzing/parts/user/%s.fzp">\n'
            '  <title>W_CABLE</title>\n'
            '  <views>\n'
            '   <breadboardView layer="breadboard">\n'
            '    <geometry z="3.6" x="414" y="45"/>\n'
            '    <connectors>\n%s\n    </connectors>\n'
            '   </breadboardView>\n'
            '  </views>\n'
            ' </instance>') % (PART_ID, mi, PART_ID, "\n   ".join(blocks))


def main(argv):
    src, out = argv[0], argv[1]
    z = zipfile.ZipFile(src)
    fzname = [n for n in z.namelist() if n.endswith(".fz")][0]
    t = z.read(fzname).decode("utf-8")

    # ① 删旧的三根手画线（9 段）
    for mi in OLD_WIRES:
        m = re.search(r'<instance\b[^>]*modelIndex="%s"[^>]*>.*?</instance>\s*' % mi, t, re.S)
        if not m:
            raise SystemExit("找不到旧线 %s" % mi)
        t = t[:m.start()] + t[m.end():]
        t = re.sub(r'\n?\s*<connect connectorId="connector\d" modelIndex="%s"[^>]*?/>' % mi, "", t)

    # ② 新元件 modelIndex
    new_mi = None
    for cand in range(200000060, 200000200):
        if 'modelIndex="%d"' % cand not in t:
            new_mi = cand
            break

    # ③ 加实例
    k = t.rfind("</instance>") + len("</instance>")
    t = t[:k] + "\n  " + inst_block(new_mi) + t[k:]

    # ④ 反过来：J3 / N_J1 的 connector0..2 里各追一条「接到线」
    for host_mi in (J3_MI, NJ1_MI):
        m = re.search(r'<instance\b[^>]*modelIndex="%s"[^>]*>.*?</instance>' % host_mi, t, re.S)
        blk = m.group(0)
        nb = blk
        for i in range(3):
            pat = re.compile(r'(<connector connectorId="connector%d"[^>]*>\s*<geometry[^>]*/>\s*<connects>)(.*?)(</connects>)' % i, re.S)
            mm = pat.search(nb)
            if not mm:
                raise SystemExit("找不到 %s 的 connector%d" % (host_mi, i))
            cable_cid = i if host_mi == J3_MI else i + 3
            nb = (nb[:mm.end(2)] +
                  '\n    <connect connectorId="connector%d" modelIndex="%d" layer="breadboard"/>' % (cable_cid, new_mi) +
                  nb[mm.end(2):])
        t = t.replace(blk, nb, 1)

    zo = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for n in z.namelist():
        if n == fzname:
            zo.writestr(n, t.encode("utf-8"))
        else:
            zo.writestr(n, z.read(n))
    zo.close()
    print("写出", out, "（线元件 modelIndex=%d）" % new_mi)


if __name__ == "__main__":
    main(sys.argv[1:])