/* Program, Arm programındaki bir dizinin içine kopyalanıp orada çalışır; yeri önceden bilinmez.
   Bu yüzden 0 adresine göre, yer değiştirebilir biçimde derlenir (-mcmodel=medany) ve genel değişkeni olamaz. */
ENTRY(basla)
SECTIONS {
  . = 0;
  .text : { KEEP(*(.ilk)) *(.text*) *(.rodata*) *(.srodata*) . = ALIGN(4); }
  .data : { *(.data*) *(.sdata*) *(.bss*) *(.sbss*) *(COMMON) }
  /DISCARD/ : { *(.comment) *(.eh_frame*) *(.note*) }
}
ASSERT(SIZEOF(.data) == 0, "yardimci.c icinde genel degisken olamaz")
