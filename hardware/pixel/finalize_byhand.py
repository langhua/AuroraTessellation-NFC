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

    # ① 补 / 更新内嵌件（**以库里的 fzpz 为准**：缺的补上、旧的换成新的 ✓）
    refs = sorted(set(re.findall(r'path="[^"]*[/\\]([^/\\"]+)\.fzp"', text)))
    added = []
    for ref in refs:
        pz_path = os.path.join(LIB_FZPZ, ref + ".fzpz")
        if not os.path.isfile(pz_path):
            # ★ 2027-01-02：`.fzpz` 的名字**不一定**等于件号（例：`NFC-Coil-I10p6.fzpz` 里装的是
            #   `part.NFC_Coil_6T_0p2_I10p6_1.fzp`）⇒ 按名字找不到就**扫一遍** fzpz，
            #   谁里面装着 `part.<ref>.fzp` 就是它 ✓（原来静默跳过 ⇒ 那件压根没内嵌 ✗，
            #   `pixel-node-sch-v202.fzz` 少了整颗线圈就是这么漏的）。
            pz_path = None
            want = "part.%s.fzp" % ref
            for fn in sorted(os.listdir(LIB_FZPZ)):
                if not fn.endswith(".fzpz"):
                    continue
                try:
                    if want in zipfile.ZipFile(os.path.join(LIB_FZPZ, fn)).namelist():
                        pz_path = os.path.join(LIB_FZPZ, fn)
                        break
                except Exception:
                    continue
            if pz_path is None:
                continue
        pz = zipfile.ZipFile(pz_path)
        k = k2 = 0
        for n2 in pz.namelist():
            if not (n2.startswith("svg.") or n2.startswith("part.")):
                continue
            data = pz.read(n2)
            if n2 not in have:
                items.append((n2, data, (2026, 12, 14, 0, 0, 0), zipfile.ZIP_DEFLATED))
                have.add(n2)
                added.append(n2)
                k += 1
            else:
                for i, (n3, d3, dt3, ct3) in enumerate(items):
                    if n3 == n2:
                        if d3 != data:
                            items[i] = (n3, data, dt3, ct3)
                            k2 += 1
                        break
        if k or k2:
            print("  ＋内嵌 %-24s (新增 %d 个 / 更新 %d 个)" % (ref, k, k2))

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
