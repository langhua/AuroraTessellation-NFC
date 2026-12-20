/*
 * usart1.h —— U2（CH32V203）↔ U1（CH32V003 链主控）的串口：收 64 字节读数 / 发颜色帧
 *
 * 接线（主板图 §11.2/§11.3）：
 *     PA9  = USART1_TX → U1.PD6
 *     PA10 = USART1_RX ← U1.PD5
 * 参数：**115200 8N1**（144 MHz / 115200 = 1250，整除 ✓ 没有误差）
 *
 * ★ RX 走中断 + 256 B 环形缓冲（主循环 20 ms 一轮，轮询会丢字节 ✗）
 * ★ TX 这一版**先不开** —— 见 usart1.c
 */
#ifndef USART1_H
#define USART1_H

#include <stdint.h>

void usart1_init(void);                    /* 开 RX（PA10 上拉输入）+ 中断 */
void usart1_tx_enable(void);               /* 把 PA9 切到复用推挽 + TE（等 U1 换新固件后再调）*/
void usart1_tx(const uint8_t *buf, unsigned n);

int  usart1_rx_pop(uint8_t *out);          /* 取 1 字节；1 = 拿到了，0 = 空 */
unsigned usart1_rx_avail(void);

extern volatile uint32_t usart1_rx_cnt;    /* 诊断：一共收到多少字节 */
extern volatile uint32_t usart1_rx_ovf;    /* 诊断：丢了多少次（环形缓冲满 / 帧错）*/

#endif /* USART1_H */
