/*
 * usb_cdc.h —— U2（CH32V203）的 USB-CDC（虚拟串口），用来把 64 个读数上报给电脑
 *
 * 走 nano 板上的 **USB1（USB-C）**，引脚是芯片自己的 `PA11/PA12`（板上已连好，
 * 面包板上一根线都不用接 ✓）；**不需要装驱动** —— Windows 10+ 认 CDC-ACM 就自动挂 `usbser.sys`。
 *
 * 三个端点（CDC 标准那一套）：
 *   EP1 IN  中断（通知，这一版不用）
 *   EP2 OUT 批量（主机 → 设备，这一版只收不解析）
 *   EP3 IN  批量（设备 → 主机，**数据从这里出去**）
 */
#ifndef USB_CDC_H
#define USB_CDC_H

#include <stdint.h>

/* 诊断用计数（屏上那个状态方块靠它们；见 README §6）*/
extern volatile uint32_t usb_reset_cnt;                   /* 收到几次总线复位（0 = 主机没看见设备）*/
extern volatile uint32_t usb_setup_cnt;                   /* 收到几个 SETUP 包 */
extern volatile uint8_t  usb_last_req;                    /* 最后处理的那条 SETUP 的 bRequest */
extern volatile uint8_t  usb_last_type;                   /* 那条 SETUP 的 wValue 高字节（GET_DESCRIPTOR = 描述符类型）*/
extern volatile uint8_t  usb_last_idx;                    /* 那条 SETUP 的 wValue 低字节（GET_DESCRIPTOR = 索引）*/
extern volatile uint8_t  usb_last_wlen;                   /* 那条 SETUP 的 wLength（低字节）*/

/* ★ SETUP 日志：最近 8 条 SETUP 的**原始 8 字节**（`[0]` = 最新那条），屏上整屏画成灯阵 ⇒
 *   一张照片就能看清主机到底按什么顺序问了什么（枚举卡死的定位手段）*/
#define USB_LOG_N 8
extern volatile uint8_t  usb_log[USB_LOG_N][8];
extern volatile uint8_t  usb_log_err[USB_LOG_N];          /* 该条我们回了 STALL（1）/ 正常（0）*/
extern volatile uint8_t  usb_log_cnt;                     /* 一共来过几个 SETUP（255 饱和）*/

void usb_cdc_init(void);                                  /* 时钟 + 端点 + 中断（挂在 USBHD_IRQn=59）*/
int  usb_cdc_ready(void);                                 /* 主机 SET_CONFIGURATION 过了吗 */
int  usb_cdc_send(const uint8_t *buf, unsigned len);       /* len ≤ 64；0 = 忙 / 还没枚举好 */
unsigned usb_cdc_rx_len(void);                            /* 上一次主机发来的字节数 */

/* ★ 主机发来的字节（EP2 OUT）→ 环形缓冲，逐字节取出来喂 `px_feed()`。
 *   电脑当「假 U1」灌读数走的就是这条路（`../tools/cdc_send.py`）*/
int usb_cdc_rx_pop(uint8_t *out);                         /* 1 = 取到 1 字节 */
extern volatile uint32_t usb_rx_cnt;                      /* 诊断：一共收到多少字节 */
extern volatile uint32_t usb_rx_ovf;                      /* 诊断：环形缓冲满丢了多少字节 */

#endif /* USB_CDC_H */
