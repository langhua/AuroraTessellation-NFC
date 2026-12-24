#!/usr/bin/env python
"""bench_nodes.py —— 多节点台架抓包的「一页纸」摘要（CH0 = 主控 DATA，后面是各级节点的 PD2）

    py -X utf8 bench_nodes.py _work/la/iap-master3node006-7.sr
    py -X utf8 bench_nodes.py <sr> --channels 0,2,4,6

看三件事（对应 `chain-iap/README.md` §11.12 的判据）：
  ① CH0 帧节拍：空位 71.4 ms ／ 有答 101.3 ms ／ 轮界 180.2 ms ／ ENUM 后 600 ms
  ② 每个 idx（READV 的载荷）答了几次、值域、逐轮有没有掉
  ③ 各级 PD2 线转发率（= 下游有没有听见）
"""
import argparse
import bisect
import collections
import sys

import bench_decode as bd


def frames_of(path, ch):
    e, _ = bd.load_sr_edges(path, ch)
    if len(e) < 2:
        return [], e
    bs, _w, _th = bd.decode_chain_edges(e)
    fr, _bad = bd.chain_frames(bs)
    return fr, e


def relay_rate(ch0, other, lo=1.0, hi=2.2):
    """CH0 的每一帧 ⇒ 后面 lo…hi ms 里 other 有没有一帧（= 被转发了）"""
    toth = [t for t, _c, _p in other]
    hit = 0
    for t, _c, _p in ch0:
        j = bisect.bisect_left(toth, t + lo * 1e-3)
        if j < len(toth) and toth[j] <= t + hi * 1e-3:
            hit += 1
    return hit, len(ch0)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--channels", default="0,2,4,6", help="第 1 个是主控 DATA，其余是各级 PD2")
    a = ap.parse_args(argv)
    chs = [int(x) for x in a.channels.split(",")]

    fr0, e0 = frames_of(a.src, chs[0])
    print(f"CH{chs[0]}（主控）: {len(fr0)} 帧")
    if len(fr0) > 1:
        gaps = [(fr0[i][0] - fr0[i - 1][0]) * 1e3 for i in range(1, len(fr0))]
        c = collections.Counter()
        for g in gaps:
            k = "101.3(答)" if 95 < g < 110 else ("71.4(空)" if 65 < g < 78 else
                 ("180(轮界)" if 170 < g < 195 else ("600(ENUM)" if 550 < g < 650 else "其它")))
            c[k] += 1
        print("   帧距:", dict(c))
        odd = [round(g, 1) for g in gaps if not (65 < g < 78 or 95 < g < 110 or 170 < g < 195 or 550 < g < 650)]
        if odd:
            print("   ⚠ 异常帧距(ms):", odd[:12])

    prev_fr = fr0
    prev_ch = chs[0]
    for ch in chs[1:]:
        fr, _ = frames_of(a.src, ch)
        hit, tot = relay_rate(prev_fr, fr)          # 接力链：每级只转发上一级的帧 ✓
        print(f"CH{ch}: {len(fr)} 帧  转发 CH{prev_ch} 的 {hit}/{tot} = {100.0 * hit / max(tot, 1):.0f}%")
        prev_fr, prev_ch = fr, ch

    ans = bd.decode_reverse_answers(e0)
    tt = [t for t, _c, _p in fr0]

    def idx_of(t):
        j = bisect.bisect_right(tt, t) - 1
        if j >= 0 and fr0[j][2] and fr0[j][1] == 0x05:      # CH_CMD_READV
            return fr0[j][2][0]
        return -1

    per = collections.defaultdict(list)
    for x in ans:
        per[idx_of(x["t"])].append(x["value_node"])
    print(f"应答: {len(ans)} 次")
    for k in sorted(per):
        vs = per[k]
        print(f"   READV({k:2d}): {len(vs):3d} 次   值 {min(vs)}…{max(vs)}   头 12: {vs[:12]}")

    if ans:
        ts = [x["t"] for x in ans]
        print("   应答间隔(ms):", [round((ts[i] - ts[i - 1]) * 1e3, 1) for i in range(1, min(len(ts), 16))])
    return 0


if __name__ == "__main__":
    sys.exit(main())
