# -*- coding: utf-8 -*-
r"""⚠ **已被 `swap_006tssop_main1node.py` 取代（2026-12-25 22:0x）** —— 用户手上的 006 是 **TSSOP20**
（`CH32V006F8P7`），不是这份脚本换的 QFN20（`CH32V006F8U7`）；TSSOP 的脚序 +3 位 ⇒ 孔位/接线都得动。
本文件留作历史记录（哪天手上真是 QFN 的 006 还能用）。

把**主板图**里的 `U1`（链主控）从 `CH32V003F4U6` 换成 **`CH32V006F8U7`**

★ 2026-12-25 用户：「把主控也换成 006，以免烧录时犯之前的芯片选错」（烧录只认
  **CH32V002/4/5/6/7** 一档，节点 / 主控同一套 ✓）。
`CH32V006F8U7`（QFN20）与 `CH32V003F4U6` **逐脚 pin-compatible**（QFN20 3×3 同封装、脚序 1…20 全同、
转接板几何逐点一致 ⇒ drop-in）⇒ 只做三件事，**孔位 / 导线 / 接线一个都不动**：

1. 实例 `U1`：`moduleIdRef` / `path` / `property part number` ⇒ `CH32V006F8U7`；
2. zip 里的件文件：删 `CH32V003F4U6` 那 5 个，换 `CH32V006F8U7` 那 5 个（从库仓 `fzpz/` 拿 ✓）；
3. 图上那几句写死的文字（标注/脚注里的 `CH32V003` → `CH32V006`，固件名换成 `u1-master-006.hex`）。

★ 为什么 `pixel-main-breadboard-v2.fzz` 不走这个脚本 ✗：那张图有生成器 `build_main_bb.py`
  （已改 `U1_MODULE = "CH32V006F8U7"`）⇒ 重新生成即可 ✓。
  `pixel-main1node-breadboard.fzz` 不一样：它上面叠了手改/后续几手
  （`add_master_flash_la.py` 的 `LINK2`/`LA1`、`add_sh_cable.py` 的 `W_CABLE`、用户手改的节点块位移）
  ⇒ **不能从生成器重来**（会把这些冲掉 ✗）⇒ 用本源文件就地换件 ✓。

用法:
    py -3.13 -X utf8 swap_master_u1_006.py pixel-main1node-breadboard.fzz _work\m1n_006.fzz
    （检查/确认后 `cp` 覆盖回去；再 `render_bb.py` 重出预览）
"""
import sys
import zipfile

LIB = r"F:\git\fritzing-parts-langhua\fzpz"
OLD = "CH32V003F4U6"
NEW = "CH32V006F8U7"

# 图上写死的文字（标注 ＋ 脚注）——只改「说主控 U1」的那几处，节点那边的 `CH32V003` 不动
TEXT_MAP = [
    ("链主控 U1（CH32V003）", "链主控 U1（CH32V006）"),
    ("链主控 U1 = CH32V003", "链主控 U1 = CH32V006"),
    ("u1-master.hex（读数版）", "u1-master-006.hex（读数版，006）"),
]


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    src, dst = argv

    zin = zipfile.ZipFile(src)
    fz = [n for n in zin.namelist() if n.endswith(".fz")][0]
    text = zin.read(fz).decode("utf-8")

    if 'moduleIdRef="%s"' % NEW in text:
        raise SystemExit("✗ 这张图里已经有 %s 了 —— 换过了？" % NEW)

    # ① 实例：只动 `<title>U1</title>` 那一个（`pixel-main1node` 里还有 `N_U1` 是节点那颗 003 ⇒ 不能碰 ✓）
    import re
    hits_u1 = [m for m in re.finditer(r'<instance\b[^>]*moduleIdRef="%s"[^>]*>.*?</instance>' % OLD,
                                      text, re.S)
              if re.search(r"<title>\s*U1\s*</title>", m.group(0))]
    if len(hits_u1) != 1:
        raise SystemExit("✗ `<title>U1</title>` 且件是 %s 的实例不是唯一（%d 个）"
                         % (OLD, len(hits_u1)))
    m = hits_u1[0]
    blk = m.group(0).replace(OLD, NEW)
    blk = blk.replace("<title>U1</title>", "<title>U1</title>")
    text = text[:m.start()] + blk + text[m.end():]
    # 图上还有没有别的 `%s` 实例（`pixel-main1node` 的节点 `N_U1` 就是 003 ⇒ 它的件文件得留着 ✓）
    n_old = text.count('moduleIdRef="%s"' % OLD)
    if n_old not in (0, 1):
        raise SystemExit("✗ 换完还剩 %d 个 `%s`（只允许 0 或 1 = 节点那颗）" % (n_old, OLD))

    # ② 图上文字（`shape` / `logo` 属性里的中文/西文都是原样 UTF-8，直接换）
    hits = []
    for a, b in TEXT_MAP:
        n = text.count(a)
        hits.append((a, n))
        text = text.replace(a, b)

    # ③ zip 重写：删旧的 5 个件文件（图上还有 003 实例时留着 ✓），加新的 5 个
    zp = zipfile.ZipFile(LIB + "\\" + NEW + ".fzpz")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for n in zin.namelist():
            if n_old == 0 and OLD in n:
                continue
            zo.writestr(n, text.encode("utf-8") if n == fz else zin.read(n))
        for n in zp.namelist():
            zo.writestr(n, zp.read(n))

    print("U1: %s → %s ✓（图上还剩 %d 个 %s 实例）" % (OLD, NEW, n_old, OLD))
    for a, n in hits:
        print("   文字 %-26s × %d" % (a, n))
    print("wrote %s（%d KB）" % (dst, __import__("os").path.getsize(dst) // 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
