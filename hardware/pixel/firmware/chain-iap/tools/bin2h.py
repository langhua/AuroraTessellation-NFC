#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bin2h.py —— 把 app 镜像（`chain-app.bin`）变成 master 内嵌的 C 数组头文件。

用法::

    python tools/bin2h.py build/chain-app.bin build/app_img.h          # 003（补到 64 B 整数倍）
    python tools/bin2h.py build/chain-app-006.bin build/app_img_006.h 256   # ★ 006：256 B 页

★ 为什么要它：主控要「自己家里就有一幅镜像」才能在台架上把链上 IAP 演完
  （否则还得再挂一台主机 —— 那验的是主机、不是协议）。
★ 长度补到**芯片 Flash 页的整数倍**（补 0xFF = Flash 擦除态）：
  V003 = 64 B、V006 = 256 B（`CH_PAGE`，见 `src/chain.h`）—— 节点是「攒满一页才擦写」，
  而且 `app_valid()` 要求 `len % CH_PAGE == 0`，不补齐最后一页的垃圾字节会跟着写进去
  （CRC 也对不上 ✗）。第 3 个参数就是页大小，不传 = 64。
"""
import sys
from pathlib import Path

PAGE = 64


def main(argv):
    if len(argv) not in (3, 4):
        raise SystemExit(__doc__)
    src, dst = Path(argv[1]), Path(argv[2])
    page = int(argv[3]) if len(argv) == 4 else PAGE
    data = src.read_bytes()
    pad = (-len(data)) % page
    if pad:
        data += b"\xFF" * pad

    lines = []
    lines.append("/* 自动生成（tools/bin2h.py ← %s）—— 不要手改 */" % src.name)
    lines.append("#ifndef APP_IMG_H")
    lines.append("#define APP_IMG_H")
    lines.append("#include <stdint.h>")
    lines.append("")
    lines.append("#define APP_IMG_LEN %uu" % len(data))
    lines.append("")
    lines.append("static const uint8_t app_img[APP_IMG_LEN] = {")
    for i in range(0, len(data), 12):
        chunk = ", ".join("0x%02Xu" % b for b in data[i:i + 12])
        lines.append("    %s," % chunk)
    lines.append("};")
    lines.append("")
    lines.append("#endif /* APP_IMG_H */")
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("bin2h: %s (%d B, padded %d) -> %s" % (src, src.stat().st_size, len(data), dst))


if __name__ == "__main__":
    main(sys.argv)
