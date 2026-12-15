#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bin2h.py —— 把 app 镜像（`chain-app.bin`）变成 master 内嵌的 C 数组头文件。

用法::

    python tools/bin2h.py build/chain-app.bin build/app_img.h

★ 为什么要它：主控要「自己家里就有一幅镜像」才能在台架上把链上 IAP 演完
  （否则还得再挂一台主机 —— 那验的是主机、不是协议）。
★ 长度补到 **64 B 整数倍**（补 0xFF = Flash 擦除态）：`IAP_DATA` 是 64 B 一页整页写，
  不补齐的话最后一页里那截垃圾字节会跟着写进去（CRC 也不对 ✗）。
"""
import sys
from pathlib import Path

PAGE = 64


def main(argv):
    if len(argv) != 3:
        raise SystemExit(__doc__)
    src, dst = Path(argv[1]), Path(argv[2])
    data = src.read_bytes()
    pad = (-len(data)) % PAGE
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
