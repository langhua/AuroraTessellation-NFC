/*
 * ch32v006_node.ld —— **CH32V006F8U7** 的节点固件（2026-12-22 加）
 *
 * 和 `ch32v003_node.ld` 只差**存储器大小**：
 *   CH32V006F8U7 = **62 K Flash / 8 K RAM**（`ch32fun/ch32fun.ld` 那份 LD==7 也是 62K/8K ✓）
 *   CH32V003    = 16 K / 2 K（bootloader 只划了 8 K / 2 K）
 * ⇒ 这一版**不做 IAP**（V006 的 Flash 页是 256 B，见 `src006/regs_v006.h`）⇒ 不用给 app 留区，
 *   整个 62 K 都给这一份固件 ✓
 * 段布局照旧（`.init` 向量表 → `.text` → `.data` → `.ramfunc`（写 Flash 那段，V006 上是空的）
 * → `.bss`）；`mtvec = _start | 3` 仍是 1 KB 对齐 ✓
 */
ENTRY(_start)

MEMORY
{
    FLASH (rx)  : ORIGIN = 0x00000000, LENGTH = 62K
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
