/*
 * ch32v006_boot.ld —— **CH32V006F8x7 节点 bootloader**（`chain-node-006.hex`，2026-12-29 加）
 *
 * 和 `ch32v006_node.ld`（62 K 全给一份固件、不做 IAP）的区别只在 **FLASH 长度**：
 *   bootloader 占 0x0000..0x3FFF（**16 KB**）—— 后面留给 app（`APP_BASE = 0x4000`，`chain.h`）
 *   app 区 = 0x4000…0xF6FF（≈ 45.75 K），最末一页 **0xF700** 是元数据页（`META_ADDR`，256 B）
 * ★ `APP_BASE` 必须 1 KB 对齐（`mtvec`）✓ 0x4000 满足
 * ⚠ 和 V003 一样：bootloader 自己**只在低 16 K**，跳到 app 之后 app 必须用 `ld/ch32v006_app.ld`
 *    （ORIGIN 0x4000）链接，不然镜像搬家就跳飞
 * 段布局照旧 `.init`（向量表）→ `.text` → `.data` → `.ramfunc`（写 Flash 那段，要在 RAM 里跑）→ `.bss`
 */
ENTRY(_start)

MEMORY
{
    FLASH (rx)  : ORIGIN = 0x00000000, LENGTH = 16K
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
