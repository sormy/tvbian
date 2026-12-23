# Builds out of tree into O, build/ by default:
#   make                                  the router and the packer
#   make test                             the packer, and the router's lookup reading what it packed
#   make rockchip.itb UBOOT=<tree> RKBIN=<rkbin>   one U-Boot per SoC in rockchip.conf, behind the router
SRC := $(patsubst %/,%,$(dir $(abspath $(lastword $(MAKEFILE_LIST)))))
O ?= $(SRC)/build
# our own variables stay ours: U-Boot's make gets only what each call names
MAKEOVERRIDES :=

# The router's load address, and where the packer puts its table: the SoC's own loader copies the
# whole image to ROUTER_BASE, clear of every BL31 and U-Boot it routes to (the packer checks)
ROUTER_BASE ?= 0x0a000000
TABLE_OFFSET ?= 0x10000
FIT_ALIGN = 0x200

# the packer and the tests run where they are built
HOSTCC ?= cc
HOST_CFLAGS = -O2 -Wall -Wextra -Werror -DCONF='"$(SRC)/rockchip.conf"'

CC ?= gcc
OBJCOPY ?= objcopy
DEFINES = -DROUTER_BASE=$(ROUTER_BASE) -DTABLE_OFFSET=$(TABLE_OFFSET)
CFLAGS = -Os -Wall -Werror -ffreestanding -fno-builtin -fno-stack-protector -fno-pie \
	-fno-tree-loop-distribute-patterns -mgeneral-regs-only -mstrict-align $(DEFINES)
LDFLAGS = -nostdlib -static -no-pie -Wl,--build-id=none -Wl,--no-warn-rwx-segments \
	-T $(SRC)/router.lds -Wl,--defsym=ROUTER_BASE=$(ROUTER_BASE) \
	-Wl,--defsym=TABLE_OFFSET=$(TABLE_OFFSET)

# Each SoC's U-Boot: the eMMC is only read, so no environment is saved there and its idbloader and
# vendor storage stay the box's. The generic trees' mmc0 is the eMMC, mmc1 the card, whose rootfs
# holds the dtx rules; where dtx fails, extlinux boots U-Boot's own generic tree
CONFIGS = CMD_DTX GZIP USE_PREBOOT ENV_IS_NOWHERE ADC SARADC_ROCKCHIP
UNSET = ENV_IS_IN_MMC
PREBOOT_LOAD = load mmc 1:1 $${ramdisk_addr_r} /boot/dtx/
PREBOOT_RUN = .rules && dtx mmc 0 $${ramdisk_addr_r}
SOCS = sed -e 's/\#.*//' -e '/^ *$$/d' $(SRC)/rockchip.conf

all: $(O)/router.bin $(O)/pack

$(O)/router.bin: $(O)/router.elf
	$(OBJCOPY) -O binary $< $@

$(O)/router.elf: $(addprefix $(SRC)/,start.S router.c route.c table.h router.lds)
	@mkdir -p $(O)
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $(addprefix $(SRC)/,start.S router.c route.c)

$(O)/pack: $(addprefix $(SRC)/,main.c pack.c route.c pack.h table.h)
	@mkdir -p $(O)
	$(HOSTCC) $(HOST_CFLAGS) -o $@ $(addprefix $(SRC)/,main.c pack.c route.c)

$(O)/test: $(addprefix $(SRC)/,tests/test.c pack.c route.c pack.h table.h rockchip.conf)
	@mkdir -p $(O)
	$(HOSTCC) $(HOST_CFLAGS) -o $@ $(addprefix $(SRC)/,tests/test.c pack.c route.c)

test: $(O)/test
	$(O)/test

rockchip.itb: $(O)/rockchip.itb

$(O)/rockchip.itb: $(O)/router.bin $(O)/pack $(SRC)/rockchip.conf $(SRC)/rockchip.its
	@test -n "$(UBOOT)" && test -n "$(RKBIN)" || \
	  { echo "rockchip.itb needs UBOOT=<U-Boot tree> RKBIN=<rkbin checkout>"; exit 1; }
	$(SOCS) | while read soc midr gic cbar cores defconfig bl31; do \
	  o=$(O)/$$soc; \
	  $(MAKE) -C $(UBOOT) O=$$o $$defconfig && \
	  for c in $(CONFIGS); do $(UBOOT)/scripts/config --file $$o/.config --enable $$c; done && \
	  $(UBOOT)/scripts/config --file $$o/.config \
	    --set-str PREBOOT '$(PREBOOT_LOAD)'$$soc'$(PREBOOT_RUN)' && \
	  $(MAKE) -C $(UBOOT) O=$$o olddefconfig || exit 1; \
	  for c in $(CONFIGS); do grep -qx "CONFIG_$$c=y" $$o/.config || \
	    { echo "$$soc: CONFIG_$$c did not stick"; exit 1; }; done; \
	  for c in $(UNSET); do ! grep -qx "CONFIG_$$c=y" $$o/.config || \
	    { echo "$$soc: CONFIG_$$c is set"; exit 1; }; done; \
	  $(MAKE) -C $(UBOOT) O=$$o BL31=$(RKBIN)/$$bl31 BINMAN_ALLOW_MISSING=1 || exit 1; \
	done
	$(O)/pack $(O)/router.bin $(ROUTER_BASE) $(TABLE_OFFSET) $(SRC)/rockchip.conf $(O)/router.img \
	  $$($(SOCS) | while read soc midr gic cbar cores defconfig bl31; do \
	    echo $$soc,$(RKBIN)/$$bl31,$(O)/$$soc/u-boot-nodtb.bin,$(O)/$$soc/u-boot.dtb,$$(\
	      sed -n 's/^CONFIG_TEXT_BASE=//p' $(O)/$$soc/.config); done)
	cp $(O)/$$($(SOCS) | head -1 | cut -d' ' -f1)/u-boot.dtb $(O)/spl.dtb
	sed 's/@ROUTER_BASE@/$(ROUTER_BASE)/' $(SRC)/rockchip.its > $(O)/fit.its
	cd $(O) && $$(ls -d */tools/mkimage | head -1) -E -B $(FIT_ALIGN) -f fit.its rockchip.itb

clean:
	rm -rf $(SRC)/build

.PHONY: all test rockchip.itb clean
