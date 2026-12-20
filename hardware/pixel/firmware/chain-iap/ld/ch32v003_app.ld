/*
 * ch32v003_app.ld —— 应用（被 IAP 写进 `APP_BASE` 的那份）
 *   ORIGIN = 0x1800（**1 KB 对齐** ⇒ `mtvec` 合法 ✓）—— 与 chain.h 的 APP_BASE 一致
 *   LENGTH = 10K（到 0x3FFF；最末一页 0x3FC0 是 bootloader 的元数据页 META_ADDR）
 *   ★ 2026-12-20：0x1000/12K → **0x1800/10K**（bootloader 让出 2 KB 给 rc.c 的 ADC 采样）
 */
ENTRY(_start)

MEMORY
{
    FLASH (rx)  : ORIGIN = 0x00001800, LENGTH = 10K
    RAM   (xrw) : ORIGIN = 0x20000000, LENGTH = 2K
}

SECTIONS
{
    .init :
    {
        KEEP(*(.init))
        . = ALIGN(4);
    } >FLASH

    .text :
    {
        . = ALIGN(4);
        *(.text)
        *(.text.*)
        *(.rodata)
        *(.rodata.*)
        . = ALIGN(4);
    } >FLASH

    .data :
    {
        . = ALIGN(4);
        _data_vma = .;
        *(.data)
        *(.data.*)
        . = ALIGN(4);
        _edata = .;
    } >RAM AT>FLASH
    _data_lma = LOADADDR(.data);

    .ramfunc :
    {
        . = ALIGN(4);
        _ramfunc_vma = .;
        *(.ramfunc)
        *(.ramfunc.*)
        . = ALIGN(4);
        _eramfunc = .;
    } >RAM AT>FLASH
    _ramfunc_lma = LOADADDR(.ramfunc);

    .bss (NOLOAD) :
    {
        . = ALIGN(4);
        _sbss = .;
        *(.bss)
        *(.bss.*)
        *(COMMON)
        . = ALIGN(4);
        _ebss = .;
    } >RAM

    _e_stack = ORIGIN(RAM) + LENGTH(RAM);
}
