/*
 * ch32v203c8t6.ld —— nanoCH32V203（CH32V203C8T6）：64 KB Flash + 20 KB RAM
 *   （尺寸照 EVT 的 `doc/EVT/EXAM/SRC/Ld/Link.ld` 里 CH32V203C8 那一段 ✓）
 *   ★ Flash 链接在 **0x0000_0000**（WCH 的口径，同 chain-iap ✓）—— 不是 0x0800_0000。
 */
ENTRY(_start)

MEMORY
{
    FLASH (rx)  : ORIGIN = 0x00000000, LENGTH = 64K
    RAM   (xrw) : ORIGIN = 0x20000000, LENGTH = 20K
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
