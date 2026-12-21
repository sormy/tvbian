ENTRY(_start)
STACK_SIZE = 0x4000;

SECTIONS
{
	. = ROUTER_BASE;
	.text : { *(.text.start) *(.text*) }
	.rodata : { *(.rodata*) }
	.data : { *(.data*) }
	. = ALIGN(16);
	.bss (NOLOAD) : {
		__bss_start = .;
		*(.bss* COMMON)
		. = ALIGN(16);
		. += STACK_SIZE;
		__stack_top = .;
		__bss_end = .;
	}
	/DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
	ASSERT(__bss_end <= ROUTER_BASE + TABLE_OFFSET, "the router runs into its table")
}
