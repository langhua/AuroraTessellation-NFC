/*
 * rc.h —— `RC` 节点（线圈包络）的采样与放电（**唯一实现**）
 *
 * 谁在用 ✓：`main.c`（显示 ＋ 遥测）、`stream.c`（台架原始数据流）、`probe4.c`（放电方波探针）
 * ★ 2026-11-26 从 `main.c` 抽出来 —— 原来 `probe4.c` 里还有一份抄的 `rc_low/rc_release`，
 *   两份口径迟早会漂 ✗（`delay_ms` 就吃过这个亏）。
 *
 * 节点（见 `pixel_nets.py` 的 `NETS["RC"]`）：
 *   `R1.2` ＋ `C1.1` ＋ `U1.PD6`（ADC_IN6）＋ `D4.阳极` ＋ `U1.PD5`（开漏放电）
 * ⇒ `PD5` 拉低 = 把 `C1` 放净；释放成**模拟输入**（高阻）= 让节点经 `R1` 向 `BR+` 充电。
 */
#ifndef PIXEL_RC_H
#define PIXEL_RC_H

#include <stdint.h>

#define RC_PIN 5u

/* GPIO ＋ ADC 初始化（含上电校准）；返回后就可以直接 `rc_read12()` */
void rc_init(void);

/* 放电脚：开漏拉低 / 释放成高阻模拟输入 */
void rc_low(void);
void rc_release(void);

/* 一次「放电 → 释放 → 等 3τ → 16 次过采样」；返回 12-bit（0…4092） */
uint16_t rc_read12(void);

/* ★ 2026-12-08：把「16 次过采样」单独暴露出来 —— 台架诊断版 `stream` 要**分段打时间戳**，
 *   才能看出一次采样到底慢在「放电等待 / 充电等待 / ADC」哪一段 ✓（`rc_read12()` 内部就是这个顺序）*/
uint16_t rc_adc12(void);

/* 12-bit 码值 → mV（Vref = VDD = 5.00 V） */
uint32_t rc_code_to_mv(uint16_t code);

#endif /* PIXEL_RC_H */
