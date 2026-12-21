/*
 * ch32v003_node.ld —— bootloader（也用于 master）：
 *   bootloader 占 **8 KB**（0x0000..0x1FFF）；app 区从 `APP_BASE` = 0x2000 起
 *   ★ 沿革：2 KB → 4 KB（IAP 那版）→ 6 KB（读数那版：带 rc.c 的 ADC 采样，4 KB 溢出 576 B）
 *     → **8 KB**（2026-12-21：6 KB 时 `chain-node.hex` 只剩 52 B，提前留余量）
 *   `0x2000` 是 1 KB 对齐的 ⇒ `mtvec` 合法 ✓（与 `chain.h` 的 APP_BASE / app.ld 的 ORIGIN 一致）
 *   （每次都是链接器自己报 overflow 才知道不够 ✓）
 */
ENTRY(_start)

MEMORY
{
    FLASH (rx)  : ORIGIN = 0x00000000, LENGTH = 8K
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
