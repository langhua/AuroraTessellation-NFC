# -*- coding: utf-8 -*-
r"""RC522 挂板 —— 把 RC522 模块挂到「桌面夹 + 万向臂」支架的端头（Blender 5.x，只出 STL）

背景（用户 2026-12-11 定 ✓）：
  支架**买**（夹桌 + 万向臂 + 端头 1/4" 螺丝或夹口），打印件只解决"把 RC522 固定上去" ✓
  ⇒ 不做立柱、不做刻度：A/B 期间支架**一动都不动**，间隔靠"不动"保证 ✓
     （以后跑距离曲线拿钢尺量一次即可）

结构（z=0 = 打印床面 = 贴支架的那一面）：
  · 托板：RC522 **正面朝下平放**在托板上（天线朝下 ✓）；两条导轨管 Y 向限位、
    一端止挡管 X 向定位；重力 + 导轨就够，**不需要压边** ⇒ 零悬垂、免支撑 ✓
  · 天线正下方**开窗 30×30**：别让塑料挡在天线和被测线圈之间
  · 挂耳 22×22：开 **7 mm 开口槽**（套 1/4"-20 螺丝或夹口都行）＋ 两个 ⌀4 扎带孔

用法：
    & "F:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b -P rc522_arm_mount.py
输出：mount.stl（二进制 STL）
"""
import os

import bmesh
import bpy

# ── 用户尺寸（卡尺量，单位 mm）──────────────────────────────────────────────
RCC_W = 40.0          # RC522 板宽（Y 向，导轨间距按它算）
RCC_L = 60.0          # RC522 板长（X 向）
ANT_FROM_EDGE = 20.0  # ★ 天线（螺旋）中心 →「天线端」板边；决定窗口位置，量准一点

# ── 结构参数 ────────────────────────────────────────────────────────────────
PLATE_T = 5.0         # 托板厚
CLR = 0.15            # 导轨与板边单边间隙（略紧，插进去不晃）
RAIL_T = 4.0          # 导轨厚
RAIL_H = 4.0          # 导轨高
STOP_T = 4.0          # 止挡厚
WIN = 30.0            # 天线窗口边长
TAB = 22.0            # 挂耳尺寸
SLOT_W = 7.0          # 挂耳开口槽宽
TIE_D = 4.0           # 扎带孔径
TIE_OFF = 8.0         # 扎带孔相对中线偏移

OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def prism(name, pts_xz, y0, y1):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    b = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # ★ 法线朝外，否则布尔会反过来 ✗
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def box(name, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0):
    return prism(name,
                 [(cx - sx / 2, cz - sz / 2), (cx + sx / 2, cz - sz / 2),
                  (cx + sx / 2, cz + sz / 2), (cx - sx / 2, cz + sz / 2)],
                 cy - sy / 2, cy + sy / 2)


def cyl(name, d, h, cx, cy, z0, seg=32):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                          radius1=d / 2, radius2=d / 2, depth=h)
    for v in bm.verts:
        v.co.x += cx
        v.co.y += cy
        v.co.z += z0 + h / 2
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def diff(target, tool):
    md = target.modifiers.new("bool", "BOOLEAN")
    md.operation = "DIFFERENCE"
    md.solver = "EXACT"
    md.object = tool
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(tool, do_unlink=True)
    return target


def join_all(parts, name):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = bpy.context.object
    ob.name = name
    return ob


def build():
    """全加法：不在合并后的多壳体上做布尔（会被切坏 ✗）；壳体之间留 0.2 咬入量"""
    x0, x1 = 0.0, RCC_L                 # RC522 占 x0..x1，天线端在 +X
    px0, px1 = x0 - 2.0, x1 + 2.0
    half_in = RCC_W / 2 + CLR
    half_out = half_in + RAIL_T
    ant_x = x1 - ANT_FROM_EDGE
    wx0, wx1 = ant_x - WIN / 2, ant_x + WIN / 2
    wy = WIN / 2
    ov = 0.2

    parts = []
    # ① 托板 = 窗口四周四条（加法拼出窗口 ✓ 不用切）
    parts.append(box("plate_l", wx0 - px0, half_out * 2, PLATE_T,
                     (px0 + wx0) / 2, 0, PLATE_T / 2))
    parts.append(box("plate_r", px1 - wx1, half_out * 2, PLATE_T,
                     (wx1 + px1) / 2, 0, PLATE_T / 2))
    for sy in (-1, 1):
        parts.append(box("plate_s", wx1 - wx0 + 2 * ov, half_out - wy, PLATE_T,
                         (wx0 + wx1) / 2, sy * (wy + half_out) / 2, PLATE_T / 2))
    # ② 导轨（沿 X 全长，底部咬进托板）
    for sy in (-1, 1):
        parts.append(box("rail", px1 - px0, RAIL_T, RAIL_H + ov,
                         (px0 + px1) / 2, sy * (half_in + RAIL_T / 2),
                         PLATE_T + (RAIL_H + ov) / 2 - ov))
    # ③ +X 止挡
    parts.append(box("stop", STOP_T, half_in * 2, RAIL_H + ov,
                     px1 - STOP_T / 2, 0, PLATE_T + (RAIL_H + ov) / 2 - ov))
    # ④ 挂耳 = 两只爪子（中间 7 mm 天然就是开口槽 ✓ 不用切）
    tab_cx = px0 - TAB / 2
    prong_w = (TAB - SLOT_W) / 2
    for sy in (-1, 1):
        parts.append(box("prong", TAB, prong_w, PLATE_T,
                         tab_cx, sy * (SLOT_W / 2 + prong_w / 2), PLATE_T / 2))
    # 挂耳根部横梁（把两只爪子连起来，防掰断）
    parts.append(box("tab_back", 4.0, TAB, PLATE_T, px0 - 2.0 + ov, 0, PLATE_T / 2))

    return join_all(parts, "mount")


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    ob = build()
    me = ob.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    print("mount X %7.2f..%6.2f  Y %6.2f..%6.2f  Z %5.2f..%5.2f  faces=%d"
          % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), len(me.polygons)))
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    out = os.path.join(OUT_DIR, "mount.stl")
    bpy.ops.wm.stl_export(filepath=out, export_selected_objects=True,
                          ascii_format=False, apply_modifiers=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
