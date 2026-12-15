/*
 * startup.S —— chain-iap 的最小启动（抄自 ../../../min-bringup/src/startup.S，
 *              只多了 `.ramfunc` 那段搬运）
 *
 * 为什么多一段：bootloader 写 Flash 那一小段（flashw.c 的 `flash_page_erase_program`）
 * 要**在 RAM 里跑**（`BSY=1` 时不该从同一个 Flash 取指）。它在 `.ramfunc` 段里：
 *   VMA = RAM（真正执行的位置）、LMA = Flash（烧进去的位置）⇒ 启动时搬一次 ✓
 *
 * ★ 三个固件（node / app / master）共用这份：app/master 的 `.ramfunc` 是空的 ⇒
 *   `a1 == a2` ⇒ 那段循环一步不走 ✓
 * ★ `mtvec = _start | 3`：app 链接在 0x800（1 KB 对齐 ✓）⇒ 它的向量表就是它自己那份 ✓
 */
    .section .init, "ax", @progbits
    .globl  _start
    .align  2
_start:
    .option norvc
    j       reset
    .word   0
    .rept   60
    .word   trap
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
    /* .ramfunc: Flash → RAM（写 Flash 的那一段在 RAM 里跑）*/
    la      a0, _ramfunc_lma
    la      a1, _ramfunc_vma
    la      a2, _eramfunc
3:  bgeu    a1, a2, 4f
    lw      t0, 0(a0)
    sw      t0, 0(a1)
    addi    a0, a0, 4
    addi    a1, a1, 4
    j       3b
4:
    /* .bss 清零 */
    la      a0, _sbss
    la      a1, _ebss
5:  bgeu    a0, a1, 6f
    sw      zero, 0(a0)
    addi    a0, a0, 4
    j       5b
6:
    call    main
7:  j       7b                   /* main 不该返回 */
