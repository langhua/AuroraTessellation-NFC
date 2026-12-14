# -*- coding: utf-8 -*-
r"""把**手改版**（`*_byHand.fzz`，Fritzing 存的）整理成正式交付版 ✓

用法: py -3.13 finalize_byhand.py <in_byHand.fzz> <out.fzz>

做两件事（都不动电路 ✓）：
  ① **补内嵌件**：Fritzing 存盘时会把它"能按 `path` 直接找到"的件**从 zip 里丢掉**
     （2026-12-14 实测：`TVS-Ada2P` 就是这样没的 ✗ ⇒ 换台机器打开会缺件）。
     这里按实例 `path` 的文件名去 `fritzing-parts-langhua/fzpz/<名>.fzpz` 里找，
     缺哪个补哪个（与 `add_*.py` 的 `PART_ZIP` 口径一致 ✓）。
  ② **改名**：zip 里那个 `.fz` 的文件名跟着输出名走（`pixel-breadboard113_byHand.fz`
     → `pixel-breadboard113.fz`），否则 Fritzing 里看标题还是 `_byHand` ✓
"""
import io
import os
import re
import sys
import zipfile

LIB_FZPZ = r"F:\git\fritzing-parts-langhua\fzpz"


def main(argv):
    src, out = argv[0], argv[1]
    stem = os.path.splitext(os.path.basename(out))[0]
    zin = zipfile.ZipFile(io.BytesIO(open(src, "rb").read()))
    items = [(i.filename, zin.read(i.filename), i.date_time, i.compress_type)
             for i in zin.infolist()]
    text = None
    for name, data, _, _ in items:
        if name.endswith(".fz"):
            fz_name = name
            text = data.decode("utf-8")
            break
    have = {n for n, _, _, _ in items}

    # ① 补内嵌件
    refs = sorted(set(re.findall(r'path="[^"]*[/\\]([^/\\"]+)\.fzp"', text)))
    added = []
    for ref in refs:
        pz_path = os.path.join(LIB_FZPZ, ref + ".fzpz")
        if not os.path.isfile(pz_path):
            continue
        if ("part.%s.fzp" % ref) in have:
            continue
        pz = zipfile.ZipFile(pz_path)
        k = 0
        for n2 in pz.namelist():
            if (n2.startswith("svg.") or n2.startswith("part.")) and n2 not in have:
                items.append((n2, pz.read(n2), (2026, 12, 14, 0, 0, 0), zipfile.ZIP_DEFLATED))
                have.add(n2)
                added.append(n2)
                k += 1
        print("  ＋内嵌 %-24s (%d 个文件)" % (ref, k))

    # ② 改 .fz 名
    new_fz = stem + ".fz"
    if new_fz != fz_name:
        print("  改名 %s → %s" % (fz_name, new_fz))

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for name, data, dt, ct in items:
            if name == fz_name:
                name = new_fz
            zi = zipfile.ZipInfo(name, date_time=dt)
            zi.compress_type = ct or zipfile.ZIP_DEFLATED
            zo.writestr(zi, data)
    print("⇒ 写出 %s（%d 个条目）" % (out, len(items)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
