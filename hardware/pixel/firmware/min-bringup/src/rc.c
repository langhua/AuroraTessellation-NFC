/*
 * rc.c —— `RC` 节点采样（唯一实现，见 `rc.h` 的说明）
 *
 * ★★ `PD5` 为什么必须真的放电（2026-11-10 实测 ✓）
 *   `RC` 节点对地只有 `C1`（隔直 ✗）与 `D3`（反偏 ✗）⇒ **没有直流通路**；
 *   `D4`（1N5819）的反向漏电把 `C1` 慢慢充到接近 5 V ⇒ ADC 读到 ≥ 2 V ⇒ 灯常亮红 ✗。
 *   修法：`PD5` = 开漏输出低 ⇒ 每轮 `放电 2 ms → 释放成模拟输入 → 等 3 ms（≈3τ，τ = R1·C1 = 1 ms）→ 采样`。
 *   ⚠ `PD5` 用**开漏**而非推挽：节点可能被 `R1` 抬到 >VDD，开漏只拉低、不会反向注流 ✓。
 *
 * ★ `D4` 拔掉以后节点仍然会分钟级慢漂（2026-11-10 实测 ✓）⇒ 零点由固件的
 *   「最小值跟踪」负责（`main.c`），本文件只保证**每次采到的是包络本身** ✓。
 */
#include "rc.h"
#include "regs.h"

void rc_low(void)
{
    GPIOD_BCR = (1u << RC_PIN);                 /* 先把输出寄存器置 0 ✓（开漏才会拉低 ✓）*/
    GPIOD_CFGLR = (GPIOD_CFGLR & ~(0xFu << GPIO_CFG_SHIFT(RC_PIN)))
                | ((uint32_t)GPIO_CFG_OUT_OD_2M << GPIO_CFG_SHIFT(RC_PIN));
}

void rc_release(void)
{
    GPIOD_CFGLR = (GPIOD_CFGLR & ~(0xFu << GPIO_CFG_SHIFT(RC_PIN)))
                | ((uint32_t)GPIO_CFG_ANALOG << GPIO_CFG_SHIFT(RC_PIN));
}

static uint16_t adc_once(void)
{
    ADC1_CTLR2 |= ADC_CTLR2_SWSTART;
    /* ★★ 2026-12-08 修 ✗：等 `EOC` 的窗口从 **200000 圈**缩到 **800 圈**（≈0.2 ms），
     *   并且**超时就直接读 `RDATAR`** ✓ —— 转换本身只要 `(241 + 12.5) / 12 MHz ≈ 21 µs` ✓，
     *   等 0.2 ms 已有 10 倍余量，读到的一定是这次的结果 ✓。
     *   ✗ 原来 200000 圈 ≈ 50 ms，而 `EOC` 在这块板子上**一直没看见置位** ⇒ 每次采样白烧 50 ms
     *     × 16 次过采样 = **0.8 s/次** ⇒ `stream` 固件实测 **2.08 s 只发出 1 帧** ✗
     *     （`_work/la/capture.sr`，见 `data-acquisition.md` §10.20）。
     *   ★ 教训同 §「死等外设状态位」：**超时要短到"最坏情况也能接受"，而且超时后要有能用的退路** ✓。
     */
    /* ★★ 2026-12-08 实测：`EOC` 在**这块板子上一直没见置位** ⇒ 这个等待每次都跑满 ✗
     *   800 圈实测 ≈0.49 ms/次 ⇒ 16 次过采样 = **7.8 ms**（`capture3.sr` 的 `B3→5A` 标出来的 ✓）。
     *   ⇒ 缩到 **200 圈（≈0.12 ms）**：转换本身只要 `(241 + 12.5) / 12 MHz ≈ 21 µs` ✓，
     *     就算 ADC 时钟被分到最慢（/8 ⇒ 84 µs）也够 ✓；超时照样读 `RDATAR`（那时结果已经在了 ✓）。
     *   ⇒ ADC 段 16 × 0.12 ms ≈ **2 ms**（原来 7.8 ms、再早 0.8 s ✗）。
     */
    for (uint32_t t = 0; t < 200u; t++) {
        if (ADC1_STATR & ADC_STATR_EOC) {
            break;
        }
    }
    return (uint16_t)(ADC1_RDATAR & 0x03FFu);   /* 10-bit 右对齐 */
}

static uint16_t adc_sample12(void)
{
    uint32_t sum = 0;
    for (uint8_t i = 0; i < 16; i++) {
        sum += adc_once();
    }
    return (uint16_t)(sum >> 2);                /* 10-bit → 12-bit，噪声 /√16 = /4 */
}

void rc_init(void)
{
    RCC_APB2PCENR |= RCC_APB2EN_IOPD | RCC_APB2EN_ADC1;
    delay_ms(1);

    /* PD6（A6，包络输入）设成**模拟输入**；节点电压可能高于 VDD，模拟输入不带施密特、不注入电流，最安全 ✓
     * ★ PD5 **不再**当模拟输入 ✗（那样没人放电 ⇒ 节点被 D4 漏电充到 5 V ✗）*/
    GPIOD_CFGLR = (GPIOD_CFGLR & ~(0xFu << GPIO_CFG_SHIFT(6)))
                | ((uint32_t)GPIO_CFG_ANALOG << GPIO_CFG_SHIFT(6));
    rc_low();                                   /* 放电脚先钳低 ✓ */

    /* 采样时间取最长（241 周期 @12 MHz ≈ 20 µs）：R1 = 10 kΩ 源阻抗偏高，采样窗给足 */
    ADC1_SAMPTR2 = (ADC1_SAMPTR2 & ~(7u << 18)) | (ADC_SMPT_241CYCLES << 18);

    ADC1_RSQR1 = 0;    /* L[23:20] = 0 ⇒ 规则组只转 1 个通道 */
    ADC1_RSQR3 = 6;    /* 秩 1 = 通道 6（= PD6 = A6） */

    ADC1_CTLR2 |= ADC_CTLR2_ADON;
    delay_ms(1);

    /* 上电校准（照 EVT：先 RSTCAL 等清零，再 CAL 等清零）—— ★ 两个等待都**带上限**
     * ★★ 2026-12-08：上限从 200000 圈（≈50 ms 各一次）缩到 **20000 圈 ≈ 5 ms** ——
     *    校准只要几十~几百个 ADC 周期（<0.1 ms）⇒ 5 ms 已是 50 倍余量 ✓，开机不再白等 0.1 s ✓ */
    ADC1_CTLR2 |= ADC_CTLR2_RSTCAL;
    for (uint32_t t = 0; t < 20000u && (ADC1_CTLR2 & ADC_CTLR2_RSTCAL); t++) {
    }
    ADC1_CTLR2 |= ADC_CTLR2_CAL;
    for (uint32_t t = 0; t < 20000u && (ADC1_CTLR2 & ADC_CTLR2_CAL); t++) {
    }

    (void)adc_once();  /* 使能后的第一次转换丢掉 */
}

uint16_t rc_read12(void)
{
    rc_low();
    delay_ms(2);            /* 把 C1 放净 ✓（PD5 开漏拉低，百 µs 就够，给 2 ms 保险 ✓）*/
    rc_release();           /* 高阻 ⇒ 节点经 R1 向 BR+ 充电 ✓ */
    delay_ms(3);            /* 3τ（τ = R1·C1 = 1 ms）✓ */
    return rc_adc12();
}

uint16_t rc_adc12(void)
{
    return adc_sample12();
}

uint32_t rc_code_to_mv(uint16_t code)
{
    /* 1251/1024 = 1.2217 ≈ 5000/4092 = 1.2219 ⇒ 误差 < 0.02%，而且不用真的做除法 */
    return ((uint32_t)code * 1251u) >> 10;
}
