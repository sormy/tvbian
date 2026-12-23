// SPDX-License-Identifier: GPL-2.0+
/*
 * Started at EL3 by the box's own SPL as if it were BL31: starts the BL31 and U-Boot packed for the
 * SoC whose core (MIDR_EL1), GIC CPU interface (ID_AA64PFR0_EL1), GIC base (an A53's CBAR_EL1) and
 * cluster (an A55's DSU CLUSTERCFR_EL1) it runs on, or parks.
 */
#include "table.h"

#define PARAM_EP 0x01
#define PARAM_IMAGE_BINARY 0x02
#define PARAM_BL31 0x03
#define PARAM_VERSION 0x01
#define EP_SECURE 0x0
#define EP_NON_SECURE 0x1
#define SPSR_EL1H_MASKED 0x3c5
#define SPSR_EL2H_MASKED 0x3c9
#define MPIDR_AFFINITY 0xffff
#define MIDR_CORTEX_A53 0x4100d030
#define MIDR_CORTEX_A55 0x4100d050
#define PFR0_GIC_SHIFT 24
#define PFR0_GIC_MASK 0xf
#define CLUSTERCFR_CORES_MASK 0x7 /* the number of cores, less one */
#define WORD 8

#define TABLE ((const struct table *)(ROUTER_BASE + TABLE_OFFSET))
#define HEADER(type, object, attr) \
	((struct param_header){ (type), PARAM_VERSION, sizeof(object), (attr) })

/* TF-A's version 1 handoff, as mainline U-Boot's SPL passes it */
struct param_header {
	uint8_t type;
	uint8_t version;
	uint16_t size;
	uint32_t attr;
};

struct entry_point_info {
	struct param_header h;
	uint64_t pc;
	uint32_t spsr;
	uint64_t args[8];
};

struct image_info {
	struct param_header h;
	uint64_t base;
	uint32_t size;
};

struct bl31_params {
	struct param_header h;
	struct image_info *bl31_image;
	struct entry_point_info *bl32_ep;
	struct image_info *bl32_image;
	struct entry_point_info *bl33_ep;
	struct image_info *bl33_image;
};

static struct image_info bl31_image, bl32_image, bl33_image;
static struct entry_point_info bl32_ep, bl33_ep;
static struct bl31_params params;

static uint64_t read_midr(void)
{
	uint64_t midr;

	asm volatile("mrs %0, midr_el1" : "=r"(midr));
	return midr & MIDR_CORE_MASK;
}

static uint64_t read_gic(void)
{
	uint64_t pfr0;

	asm volatile("mrs %0, id_aa64pfr0_el1" : "=r"(pfr0));
	return (pfr0 >> PFR0_GIC_SHIFT) & PFR0_GIC_MASK;
}

/* CBAR_EL1 and CLUSTERCFR_EL1 are implementation defined: each read only on the core that has it */
static uint64_t read_cbar(uint64_t midr)
{
	uint64_t cbar = 0;

	if (midr == MIDR_CORTEX_A53)
		asm volatile("mrs %0, s3_1_c15_c3_0" : "=r"(cbar));
	return cbar;
}

static uint64_t read_cluster_cores(uint64_t midr)
{
	uint64_t clustercfr;

	if (midr != MIDR_CORTEX_A55)
		return 0;
	asm volatile("mrs %0, s3_0_c15_c3_0" : "=r"(clustercfr));
	return (clustercfr & CLUSTERCFR_CORES_MASK) + 1;
}

static uint64_t read_mpidr(void)
{
	uint64_t mpidr;

	asm volatile("mrs %0, mpidr_el1" : "=r"(mpidr));
	return mpidr;
}

/* the MMU is off: memory is Device, so no access may be unaligned */
static void copy(uint64_t to, const uint8_t *from, uint32_t size)
{
	uint32_t i;

	if (((to | (uint64_t)from | size) & (WORD - 1)) == 0)
		for (i = 0; i < size; i += WORD)
			*(volatile uint64_t *)(to + i) = *(const volatile uint64_t *)(from + i);
	else
		for (i = 0; i < size; i++)
			*(volatile uint8_t *)(to + i) = from[i];
}

static void __attribute__((noreturn)) park(void)
{
	for (;;)
		asm volatile("wfe");
}

void route(void)
{
	uint64_t midr = read_midr();
	const struct key chip = { midr, read_gic(), read_cbar(midr), read_cluster_cores(midr) };
	const struct route *route = find_route(TABLE, &chip);
	const struct segment *segment;
	uint32_t i;

	if (!route)
		park();
	segment = table_segments(TABLE) + route->first;
	for (i = 0; i < route->segments; i++, segment++)
		copy(segment->load, (const uint8_t *)TABLE + segment->offset, segment->size);
	asm volatile("dsb sy; ic iallu; dsb sy; isb" ::: "memory");

	params.h = HEADER(PARAM_BL31, params, 0);
	params.bl31_image = &bl31_image;
	params.bl32_ep = &bl32_ep;
	params.bl32_image = &bl32_image;
	params.bl33_ep = &bl33_ep;
	params.bl33_image = &bl33_image;
	bl31_image.h = HEADER(PARAM_IMAGE_BINARY, bl31_image, 0);
	bl32_ep.h = HEADER(PARAM_EP, bl32_ep, EP_SECURE);
	bl32_ep.spsr = SPSR_EL1H_MASKED;
	bl32_image.h = HEADER(PARAM_IMAGE_BINARY, bl32_image, 0);
	bl33_ep.h = HEADER(PARAM_EP, bl33_ep, EP_NON_SECURE);
	bl33_ep.pc = route->bl33_entry;
	bl33_ep.spsr = SPSR_EL2H_MASKED;
	bl33_ep.args[0] = read_mpidr() & MPIDR_AFFINITY;
	bl33_image.h = HEADER(PARAM_IMAGE_BINARY, bl33_image, 0);

	((void (*)(struct bl31_params *, uint64_t))route->bl31_entry)(&params, route->fdt);
	park();
}
