# -*- coding: utf-8 -*-
r"""RC522 场源治具（13.56 MHz 定标台）—— Blender 5.x 参数化建模 + 导出 STL/3MF

为什么要脚本：治具的尺寸必须**一处定义**（板宽/板长/孔距/线圈边长/间隔都在下面这一块），
改一个数重跑即可，不在几何里散落 ✓（同 `fritzing-parts-langhua` AGENTS §15 的口径）。

用法（后台跑，不需要开界面）：
    & "F:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b -P rc522_field_source.py
输出：同目录下 base.stl / frame.stl（二进制 STL）；装了 Blender3mfFormat 时再各出一份 .3mf

两个零件：
  base   底板：RC522 用 4 颗 M3 自攻螺丝固定在 4 个支撑柱上（板下留 3 mm 空气），
         天线端下方开窗，四角留 M3 尼龙柱过孔，一边留走线缺口
  frame  托框：中间 24.6 mm 见方的坑 + 1.6 mm 定位台，L1 线圈板落进去限位；
         一侧开 12 mm 走线缺口；四条臂伸到尼龙柱

间隔：gap（天线面 → 线圈板底）= 尼龙柱长 + frame_t − (boss_h + 1.6)
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

# ── 用户尺寸（卡尺量，单位 mm）──────────────────────────────────────────────
RCC_W = 40.0        # RC522 板宽
RCC_L = 60.0        # RC522 板长
RCC_HX = 32.0       # 4 个安装孔的横向孔距
RCC_HY = 52.0       # 纵向孔距
COIL = 24.0         # 被测线圈板 L1 的边长

# ── 结构参数 ────────────────────────────────────────────────────────────────
BASE_T = 3.0        # 底板厚
BOSS_H = 3.0        # RC522 支撑柱高
ST_DX = 60.0        # 4 根尼龙柱的横向间距
ST_DY = 68.0        # 纵向间距
ST_D = 3.4          # 尼龙柱过孔（M3）
FRAME_T = 4.0       # 托框厚
FRAME_W = 34.0      # 托框中心板边长
RIM = 1.8           # 定位台壁厚
RIM_H = 1.6         # 定位台高
WIN = 22.0          # 中间透窗（比线圈小 ⇒ 留 1 mm 台阶托住板子）
SLOT_W = 12.0       # 走线缺口宽

FACES = 48          # 圆柱面数
OUT_DIR = os.path.dirname(os.path.abspath(__file__))


# ── 小工具 ──────────────────────────────────────────────────────────────────
def new_mesh(name):
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def box(name, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0):
    """轴对齐长方体：尺寸 sx×sy×sz，中心在 (cx,cy,cz)"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
        v.co += Vector((cx, cy, cz))
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def cyl(name, d, h, cx=0.0, cy=0.0, z0=0.0, faces=FACES):
    """圆柱：直径 d、高 h，底面在 z0"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=faces,
                          radius1=d / 2.0, radius2=d / 2.0, depth=h)
    for v in bm.verts:
        v.co.x += cx
        v.co.y += cy
        v.co.z += z0 + h / 2.0
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def boolean(target, tool, op):
    md = target.modifiers.new(name="bool", type="BOOLEAN")
    md.operation = op
    md.solver = "EXACT"
    md.object = tool
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(tool, do_unlink=True)
    return target


def stats(ob):
    me = ob.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), len(me.polygons))


# ── 底板 ────────────────────────────────────────────────────────────────────
def build_base():
    px, py = ST_DX + 24, ST_DY + 24
    ob = box("base", px, py, BASE_T, 0, 0, BASE_T / 2)
    # RC522 的四根支撑柱（底部压进底板 0.1 保证连通）
    for sx in (-1, 1):
        for sy in (-1, 1):
            ob = boolean(ob, cyl("boss", 7.0, BOSS_H + 0.1,
                                 sx * RCC_HX / 2, sy * RCC_HY / 2, BASE_T - 0.1), "UNION")
    # RC522 安装孔（自攻 M3）
    for sx in (-1, 1):
        for sy in (-1, 1):
            ob = boolean(ob, cyl("rcc_hole", 2.8, BASE_T + BOSS_H + 2,
                                 sx * RCC_HX / 2, sy * RCC_HY / 2, -0.5), "DIFFERENCE")
    # 天线端下方开窗
    ob = boolean(ob, box("win", RCC_W - 12, 28, BASE_T + 2,
                         -(RCC_W - 12) / 2 + (RCC_W - 12) / 2,
                         -RCC_L / 2 + 2 + 14, BASE_T / 2), "DIFFERENCE")
    # 尼龙柱过孔
    for sx in (-1, 1):
        for sy in (-1, 1):
            ob = boolean(ob, cyl("st_hole", ST_D, BASE_T + 2,
                                 sx * ST_DX / 2, sy * ST_DY / 2, -0.5), "DIFFERENCE")
    # 走线缺口（-Y 边）
    ob = boolean(ob, box("notch", 20, 8, BASE_T + 2, 0, -py / 2 - 0.5, BASE_T / 2), "DIFFERENCE")
    return ob


# ── 托框 ────────────────────────────────────────────────────────────────────
def build_frame():
    ob = box("frame", FRAME_W, FRAME_W, FRAME_T, 0, 0, FRAME_T / 2)
    # 四条臂 ＋ 柱端圆柱
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, y0 = sx * (FRAME_W / 2 - 5), sy * (FRAME_W / 2 - 5)
            x1, y1 = sx * ST_DX / 2, sy * ST_DY / 2
            ob = boolean(ob, box("arm", abs(x1 - x0) + 9, 9, FRAME_T,
                                 (x0 + x1) / 2, y0, FRAME_T / 2), "UNION")
            ob = boolean(ob, box("arm2", 9, abs(y1 - y0) + 9, FRAME_T,
                                 x1, (y0 + y1) / 2, FRAME_T / 2), "UNION")
            ob = boolean(ob, cyl("armend", 11.0, FRAME_T, x1, y1, 0.0), "UNION")
    # 定位台（底部压进托框 0.2 保证连通）
    rim_h = RIM_H + 0.2
    rim_outer = COIL + 2 * RIM
    ob = boolean(ob, box("rim", rim_outer, rim_outer, rim_h,
                         0, 0, FRAME_T - 0.2 + rim_h / 2), "UNION")
    # 中间透窗
    ob = boolean(ob, box("win", WIN, WIN, FRAME_T + RIM_H + 4, 0, 0, FRAME_T / 2), "DIFFERENCE")
    # 定位台内腔（线圈板落进去）
    ob = boolean(ob, box("pocket", COIL + 0.6, COIL + 0.6, RIM_H + 2,
                         0, 0, FRAME_T + RIM_H / 2), "DIFFERENCE")
    # 走线缺口（+X 边）
    ob = boolean(ob, box("slot", RIM * 2 + 4, SLOT_W, RIM_H + 2,
                         rim_outer / 2 + 0.5, 0, FRAME_T + RIM_H / 2), "DIFFERENCE")
    # 尼龙柱过孔
    for sx in (-1, 1):
        for sy in (-1, 1):
            ob = boolean(ob, cyl("st_hole", ST_D, FRAME_T + 2,
                                 sx * ST_DX / 2, sy * ST_DY / 2, -0.5), "DIFFERENCE")
    return ob


# ── 导出 ────────────────────────────────────────────────────────────────────
def export_one(ob, stem):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    stl = os.path.join(OUT_DIR, stem + ".stl")
    bpy.ops.wm.stl_export(filepath=stl, export_selected_objects=True,
                          ascii_format=False, apply_modifiers=True)
    print("wrote", stl)
    if hasattr(bpy.ops.export_mesh, "threemf"):
        try:
            mf = os.path.join(OUT_DIR, stem + ".3mf")
            bpy.ops.export_mesh.threemf(filepath=mf, use_selection=True)
            print("wrote", mf)
        except Exception as exc:                      # noqa: BLE001
            print("3MF 导出跳过：", exc)
    else:
        print("（没装 Blender3mfFormat，只出 STL）")


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    for name, builder, stem in (("base", build_base, "base"),
                                ("frame", build_frame, "frame")):
        ob = builder()
        x0, x1, y0, y1, z0, z1, npoly = stats(ob)
        print("%-6s X %6.2f..%6.2f  Y %6.2f..%6.2f  Z %5.2f..%5.2f  faces=%d"
              % (name, x0, x1, y0, y1, z0, z1, npoly))
        export_one(ob, stem)

    print("参数：RCC_W=%.1f RCC_L=%.1f RCC_HX=%.1f RCC_HY=%.1f COIL=%.1f"
          % (RCC_W, RCC_L, RCC_HX, RCC_HY, COIL))
    print("间隔 gap = 尼龙柱长 + %.1f − (%.1f + 1.6)" % (FRAME_T, BOSS_H))


if __name__ == "__main__":
    main()
