/*
 * ch32v006_app.ld —— **CH32V006** 的应用（被链上 IAP 写进 `APP_BASE` 的那份，2026-12-29 加）
 *   ORIGIN = **0x4000**（1 KB 对齐 ⇒ `mtvec` 合法 ✓）—— 与 `chain.h` 的 `APP_BASE` 一致
 *   LENGTH = **0xB700**（0x4000…0xF6FF；62 K = 0xF800 的**最末一页 0xF700 留给元数据页** `META_ADDR`）
 *   RAM 8 K（CH32V006F8U7/F8P7）
 * ★ 与 V003 的 `ch32v003_app.ld`（0x2000 / 8 K / RAM 2 K）只有这几个数不同
 */
ENTRY(_start)

MEMORY
{
    FLASH (rx)  : ORIGIN = 0x00004000, LENGTH = 0xB700
    RAM   (xrw) : ORIGIN = 0x20000000, LENGTH = 8K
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
