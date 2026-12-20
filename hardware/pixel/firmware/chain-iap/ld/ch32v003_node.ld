/*
 * ch32v003_node.ld —— bootloader（也用于 master）：
 *   bootloader 占 **6 KB**（0x0000..0x17FF）；app 区从 `APP_BASE` = 0x1800 起
 *   ★ 2026-12-20：2 KB → 4 KB（IAP 那版）→ **6 KB**（读数那版：bootloader 里要带 rc.c 的 ADC 采样，
 *     4 KB 溢出 576 B）。`0x1800` 是 1 KB 对齐的 ⇒ `mtvec` 合法 ✓
 *   （先用 2 KB：链接溢出 356 B；用 4 KB：加了 rc.c 又溢出 576 B —— 都是链接器自己报 overflow ✓）
 */
ENTRY(_start)

MEMORY
{
    FLASH (rx)  : ORIGIN = 0x00000000, LENGTH = 6K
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

    /* 写 Flash 的那一段：VMA=RAM、LMA=Flash（启动时搬）*/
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
