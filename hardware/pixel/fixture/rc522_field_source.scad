// ============================================================================
//  RC522 场源治具（13.56 MHz 定标台）—— 万能板/桌面用，3D 打印
//
//  用法：OpenSCAD 里把 part 改成 "base" / "frame" 分别导出 STL（不要用 "all"，
//        两个件会重叠在一起）。命令行：
//          openscad -D "part=\"base\""  -o base.stl  rc522_field_source.scad
//          openscad -D "part=\"frame\"" -o frame.stl rc522_field_source.scad
//
//  中间用 4 根 M3 尼龙柱（长 5/8/10/12 mm 各备一套）把「托框」架在「底板」上，
//  换柱长就能改「天线面 → 线圈面」的间隔（A/B 试验要调到 BR+ 落在 0.5~1.5 V）：
//      gap ≈ 柱长 + frame_t − (boss_h + 1.6)      // 1.6 = RC522 板厚
//  默认 boss_h = 3、frame_t = 4 ⇒ 8 mm 柱给出 ≈ 7.4 mm 间隔 ✓
//
//  ★ 打之前用卡尺核对下面「用户尺寸」那几个数（默认值是常见 HW-126 模块的值）。
// ============================================================================
part = "all";        // "base" | "frame" | "all"（all 只用于看一眼装配关系）

// ---------- 用户尺寸（卡尺量，单位 mm）----------
rcc_w   = 40.0;      // RC522 板宽
rcc_l   = 60.0;      // RC522 板长
rcc_hx  = 32.0;      // 4 个安装孔的横向孔距
rcc_hy  = 52.0;      // 纵向孔距

coil    = 24.0;      // 被测线圈板 L1 的边长

// ---------- 结构参数 ----------
base_t  = 3.0;       // 底板厚
boss_h  = 3.0;       // RC522 支撑柱高（板底离底板）
st_dx   = 60.0;      // 4 根尼龙柱的横向间距
st_dy   = 68.0;      // 纵向间距
st_d    = 3.4;       // 尼龙柱过孔（M3）
frame_t = 4.0;       // 托框厚
frame_w = 34.0;      // 托框中心板边长
rim     = 1.8;       // 定位台壁厚
rim_h   = 1.6;       // 定位台高
win     = 22.0;      // 中间透窗（比线圈小 ⇒ 留 1 mm 台阶托住板子）
slot_w  = 12.0;      // 走线缺口宽（开在 +X 边）

$fn = 48;

// ---------- 底板 ----------
module base() {
    plate_x = st_dx + 24;
    plate_y = st_dy + 24;
    difference() {
        union() {
            translate([0, 0, base_t/2])
                cube([plate_x, plate_y, base_t], center = true);
            // RC522 的四根支撑柱（底部压进底板 0.1，保证实体连通）
            for (sx = [-1, 1], sy = [-1, 1])
                translate([sx*rcc_hx/2, sy*rcc_hy/2, base_t - 0.1])
                    cylinder(d = 7, h = boss_h + 0.1);
        }
        // RC522 安装孔（自攻 M3，贯穿支撑柱）
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx*rcc_hx/2, sy*rcc_hy/2, -0.5])
                cylinder(d = 2.8, h = base_t + boss_h + 1);
        // 天线正下方开窗：别让塑料贴着天线（天线在板子的 -Y 那一端）
        translate([-(rcc_w - 12)/2, -rcc_l/2 + 2, -0.5])
            cube([rcc_w - 12, 28, base_t + 1]);
        // 尼龙柱过孔
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx*st_dx/2, sy*st_dy/2, -0.5])
                cylinder(d = st_d, h = base_t + 1);
        // 走线缺口（-Y 边）
        translate([-10, -plate_y/2 - 0.5, -0.5])
            cube([20, 8, base_t + 1]);
    }
}

// ---------- 托框（放被测线圈板）----------
module frame() {
    difference() {
        union() {
            translate([0, 0, frame_t/2])
                cube([frame_w, frame_w, frame_t], center = true);
            // 四条臂伸到尼龙柱
            for (sx = [-1, 1], sy = [-1, 1])
                hull() {
                    translate([sx*(frame_w/2 - 5), sy*(frame_w/2 - 5), 0])
                        cylinder(d = 9, h = frame_t);
                    translate([sx*st_dx/2, sy*st_dy/2, 0])
                        cylinder(d = 11, h = frame_t);
                }
            // 定位台：线圈板落在它围出的坑里（底部压进托框 0.2，保证连通）
            translate([0, 0, frame_t - 0.2 + (rim_h + 0.2)/2])
                difference() {
                    cube([coil + 2*rim, coil + 2*rim, rim_h + 0.2], center = true);
                    cube([coil + 0.6, coil + 0.6, rim_h + 1], center = true);
                    // 走线缺口（+X 边）
                    translate([(coil + 2*rim)/2 + 0.5, 0, 0])
                        cube([rim*2 + 4, slot_w, rim_h + 1], center = true);
                }
        }
        // 中间透窗：线圈板架在这圈 1 mm 台阶上，下面是空气
        translate([-win/2, -win/2, -0.5])
            cube([win, win, frame_t + rim_h + 2]);
        // 尼龙柱过孔
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx*st_dx/2, sy*st_dy/2, -0.5])
                cylinder(d = st_d, h = frame_t + 1);
    }
}

// ---------- 装配预览（仅 part="all"）----------
module preview() {
    color("SteelBlue") base();
    color("Silver") for (sx = [-1, 1], sy = [-1, 1])
        translate([sx*st_dx/2, sy*st_dy/2, base_t + 4])
            cylinder(d = 6, h = 8);
    color("LightGreen")
        translate([0, 0, base_t + 8 + 0.01]) frame();
    color([0.1, 0.25, 0.6, 0.45])
        translate([0, 0, base_t + boss_h + 0.8])
            cube([rcc_w, rcc_l, 1.6], center = true);
}

if      (part == "base")  base();
else if (part == "frame") frame();
else                      preview();
