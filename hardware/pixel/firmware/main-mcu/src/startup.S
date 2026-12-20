/*
 * startup.S —— main-mcu 的最小启动（照 ../chain-iap/src/startup.S 那份，去掉 `.ramfunc`
 *              那段搬运：这一版不写 Flash）
 *
 * ★ `mtvec = _start | 3`：整个固件链接在 0x0000_0000（CH32V203 的 Flash 在 0 处有别名）✓
 * ★ 只填了两条中断：**53 = USART1**、**59 = USBHD**；其余全 `trap`（死循环）——
 *   真进了 trap 就停在那儿，逻辑分析仪抓 SPI 会看到 CLK 不动 ⇒ 一眼看出"跑飞了"✓
 */
    .section .init, "ax", @progbits
    .globl  _start
    .align  2
_start:
    .option norvc
    j       reset
    .word   0
    /* ★★ CH32V20x 的 **向量表脚标 == IRQn**（不是 16 + IRQn ✗ —— 那是 CH32V003 的算法）
     *   证据（EVT `Startup/startup_ch32v20x_D6.S` 逐条数）：`WWDG_IRQHandler` 在第 **16** 个字
     *   （`WWDG_IRQn = 16`）、`USBHD_IRQHandler` 在第 **59** 个字（`USBHD_IRQn = 59`）——
     *   `ch32v20x.h` 的 IRQn 枚举**已经把 16 个核异常算进去了**（NonMaskableInt=2…SW=14）。
     *   ✗ 2026-12-20 第一版写成 `16 + 59 = 75` ⇒ 中断永远进不来 ⇒ 枚举卡死（屏还亮着，
     *     电脑上什么也没有）—— `cdc_read.py --ports` 只有蓝牙口就是这么来的 ✓
     */
    .rept   14
    .word   trap                       /* 2…15：核自己的异常 */
    .endr
    .rept   37
    .word   trap                       /* 16…52：WWDG(16) … USART1 之前 */
    .endr
    .word   usart1_isr                 /* 53 = USART1_IRQn ✓（2026-12-20 加）*/
    .rept   5
    .word   trap                       /* 54…58：USART2(54) … USBWakeUp(58) */
    .endr
    .word   usbhd_isr                  /* 59 = USBHD_IRQn ✓ */
    .rept   24
    .word   trap                       /* 60…83：其余 */
    .endr
    .option rvc

    .section .text.trap, "ax", @progbits
    .align  2
trap:
    j       trap

    .section .text.reset, "ax", @progbits
    .align  2
reset:
    la      sp, _e_stack
    la      t0, _start
    ori     t0, t0, 3
    csrw    mtvec, t0

    /* .data: Flash → RAM */
    la      a0, _data_lma
    la      a1, _data_vma
    la      a2, _edata
1:  bgeu    a1, a2, 2f
    lw      t0, 0(a0)
    sw      t0, 0(a1)
    addi    a0, a0, 4
    addi    a1, a1, 4
    j       1b
2:
    /* .bss 清零 */
    la      a0, _sbss
    la      a1, _ebss
3:  bgeu    a0, a1, 4f
    sw      zero, 0(a0)
    addi    a0, a0, 4
    j       3b
4:
    call    main
5:  j       5b                   /* main 不该返回 */
