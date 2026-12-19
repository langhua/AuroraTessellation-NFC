/*
 * startup.S —— main-mcu 的最小启动（照 ../chain-iap/src/startup.S 那份，去掉 `.ramfunc`
 *              那段搬运：这一版不写 Flash）
 *
 * ★ `mtvec = _start | 3`：整个固件链接在 0x0000_0000（CH32V203 的 Flash 在 0 处有别名）✓
 * ★ 向量表后面全填 `trap`（死循环）—— 这版不开任何中断；真进了 trap 就停在那儿，
 *   逻辑分析仪抓 SPI 会看到 CLK 不动 ⇒ 一眼看出"跑飞了"✓
 */
    .section .init, "ax", @progbits
    .globl  _start
    .align  2
_start:
    .option norvc
    j       reset
    .word   0
    /* 向量表脚标 = 16 + IRQn（core_riscv.h 的 IRQn 从 WWDG=0 数起）*/
    .rept   14
    .word   trap                       /* 2…15：核自己的异常 */
    .endr
    .rept   59
    .word   trap                       /* 16…74：外设 IRQ 0…58 */
    .endr
    .word   usbhd_isr                  /* 75 = 16 + 59 = USBHD_IRQn ✓ */
    .rept   24
    .word   trap                       /* 76…99：其余 */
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
