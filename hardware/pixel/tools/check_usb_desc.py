#!/usr/bin/env python3
"""电脑侧自检：把 `firmware/main-mcu/src/usb_cdc.c` 里的 USB 描述符逐字段核一遍。

为什么要这个脚本：C 的 `_Static_assert` **不能用数组元素**（`cfg_desc[4] == 2` 不是常量表达式），
所以「字节数对不对」能在编译期钉死（`_Static_assert(sizeof ...)`），但「字段有没有写错位」
只能在电脑侧查 —— 2026-12-20 那个把枚举卡死一整晚的 bug 就是这种：接口 1 少写一个 0x00，
后面字段全体前移一格（bNumEndpoints=0x0A、bInterfaceClass=0x00），主机判配置描述符非法，
**不发 SET_CONFIGURATION** ⇒ 兼容 ID 乱、装不上驱动。

用法：python check_usb_desc.py [别的 usb_cdc.c 路径]   （0 = 全过）
"""
import re
import sys
from pathlib import Path

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    Path(__file__).resolve().parents[1] / "firmware" / "main-mcu" / "src" / "usb_cdc.c"

errors = []
notes = []


def fail(msg):
    errors.append(msg)


def array_bytes(name):
    text = SRC.read_text(encoding="utf-8")
    m = re.search(r"static\s+const\s+uint8_t\s+" + name + r"\s*\[\s*\]\s*=\s*\{(.*?)\n\};",
                  text, re.S)
    if not m:
        fail(f"找不到数组 {name}")
        return []
    body = re.sub(r"/\*.*?\*/", " ", m.group(1), flags=re.S)
    body = re.sub(r"//[^\n]*", " ", body)
    return [int(tok, 0) for tok in re.findall(r"0[xX][0-9a-fA-F]+|\d+", body)]


def check(cond, msg):
    if not cond:
        fail(msg)


dev = array_bytes("dev_desc")
cfg = array_bytes("cfg_desc")

# ── 设备描述符 ────────────────────────────────────────────────────────────
check(len(dev) == 18, f"dev_desc 长度 {len(dev)}，应为 18")
if len(dev) == 18:
    check(dev[0] == 18 and dev[1] == 0x01, "dev_desc: bLength/bDescriptorType")
    check(dev[4] == 0x02 and dev[5] == 0x02 and dev[6] == 0x01,
          f"dev_desc: 类三元组是 02/{dev[5]:02X}/{dev[6]:02X}，"
          "Windows 要 `Class_02&SubClass_02&Prot_01` 才会挂 usbser.sys")
    check(dev[7] in (8, 16, 32, 64), f"dev_desc: bMaxPacketSize0 = {dev[7]} 非法")
    check(dev[17] == 1, f"dev_desc: bNumConfigurations = {dev[17]}，应为 1")
    notes.append(f"设备描述符: VID/PID = {dev[9]:02x}{dev[8]:02x}:{dev[11]:02x}{dev[10]:02x}, "
                 f"类 = {dev[4]:02X}/{dev[5]:02X}/{dev[6]:02X}")

# ── 配置描述符：按 bLength 链走 ───────────────────────────────────────────
check(len(cfg) >= 9 and cfg[1] == 0x02, f"cfg_desc: 头不对（长度 {len(cfg)}）")
if len(cfg) >= 9:
    total = cfg[2] | (cfg[3] << 8)
    check(total == len(cfg), f"cfg_desc: wTotalLength={total} 与数组长度 {len(cfg)} 不一致")
    check(cfg[4] == 2, f"cfg_desc: bNumInterfaces={cfg[4]}，应为 2")

    ifs = []        # (num, alt, n_ep_declared, cls, sub, proto, ep_list)
    pos = cfg[0]
    cur = None
    while pos < len(cfg):
        ln = cfg[pos]
        if ln == 0 or pos + ln > len(cfg):
            fail(f"cfg_desc: 偏移 {pos} 处 bLength={ln} 越界 ⇒ 描述符链断了（字段写错位的典型症状）")
            break
        typ = cfg[pos + 1]
        if typ == 0x04:                              # interface
            check(ln == 9, f"cfg_desc@{pos}: 接口描述符 bLength={ln}，应为 9")
            cur = {"off": pos, "num": cfg[pos + 2], "alt": cfg[pos + 3], "nep": cfg[pos + 4],
                   "cls": cfg[pos + 5], "sub": cfg[pos + 6], "proto": cfg[pos + 7], "eps": []}
            ifs.append(cur)
        elif typ == 0x05:                            # endpoint
            check(ln == 7, f"cfg_desc@{pos}: 端点描述符 bLength={ln}，应为 7")
            addr, attr = cfg[pos + 2], cfg[pos + 3]
            mps = cfg[pos + 4] | (cfg[pos + 5] << 8)
            check(mps > 0, f"cfg_desc@{pos}: 端点 0x{addr:02X} wMaxPacketSize=0")
            if cur is None:
                fail(f"cfg_desc@{pos}: 端点描述符出现在任何接口之前")
            else:
                cur["eps"].append((addr, attr, mps))
        pos += ln

    check(pos == len(cfg), f"cfg_desc: 描述符链只走到 {pos}/{len(cfg)} 字节")

    for it in ifs:
        tag = f"接口 {it['num']}"
        check(it["alt"] == 0, f"{tag}: bAlternateSetting={it['alt']}，默认那一档必须是 0")
        check(it["nep"] == len(it["eps"]),
              f"{tag}: bNumEndpoints={it['nep']}，但实际跟着 {len(it['eps'])} 个端点描述符")
        notes.append(f"{tag}: alt={it['alt']} class={it['cls']:02X}/{it['sub']:02X}/{it['proto']:02X} "
                     f"端点={[f'0x{a:02X}' for (a, _, _) in it['eps']]}")

    if len(ifs) >= 1:
        it = ifs[0]
        check((it["cls"], it["sub"], it["proto"]) == (0x02, 0x02, 0x01),
              f"接口 0 类三元组 = {it['cls']:02X}/{it['sub']:02X}/{it['proto']:02X}，应为 CDC/ACM/AT")
    if len(ifs) >= 2:
        check(ifs[1]["cls"] == 0x0A, f"接口 1 类 = {ifs[1]['cls']:02X}，应为 0x0A（CDC 数据类）")
        check(len(ifs[1]["eps"]) == 2, "接口 1 应有 2 个批量端点（OUT + IN）")
        check(any(a & 0x80 for (a, _, _) in ifs[1]["eps"]) and
              any(not (a & 0x80) for (a, _, _) in ifs[1]["eps"]),
              "接口 1 的端点要一进一出")

    # IAD：单功能 CDC（设备类 02）不该带
    check(all(cfg[p + 1] != 0x0B for p in range(0, len(cfg) - 1) if cfg[p] in (8,)),
          "cfg_desc 里出现了 IAD（0x0B），单功能 CDC 不该带")

print("\n".join(notes))
if errors:
    print("\n[FAIL]")
    for e in errors:
        print("  - " + e)
    sys.exit(1)
print("\n[OK] 描述符自检全过")
