/* End to end: the stock hdr_parser's register image against the port's, from the object it leaves
 */
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "../rkhdrvivid.c"
#include "sei_writer.h"

static __thread volatile uint8_t canary_slot[64] __attribute__((used));

enum {
	PARAMS_SIZE = 0x1000,
	DATASPACE = 0x14,
	TARGET = 0x1c,
	USER_CFG = 0x4c,
	REG_IMAGE = 0x60,
	COMPARE_FROM = REG_SDR2HDR_CTRL,
	COMPARE_TO = REG_AXI_SAT + 0x202
};

struct target_display {
	uint32_t metadata_type, eotf, primaries[6], white[2], min_luminance, max_luminance;
};
struct user_cfg {
	uint8_t unknown0, loglevel, max_y_mode, pad;
	float gamma, s2h_sm_ratio, s2h_scale_ratio;
	uint8_t sdr_colorspace;
};

static float f32(const uint8_t *p, int off)
{
	float f;
	memcpy(&f, p + off, 4);
	return f;
}
static int32_t i32(const uint8_t *p, int off)
{
	int32_t v;
	memcpy(&v, p + off, 4);
	return v;
}

enum { OBJECT_SIZE = 0x2240 };
static uint8_t snapshot[OBJECT_SIZE];
static int (*stock_run)(void *, void *);

/* the library calls run() through its PLT: this definition, exported, is found first */
int run_hook(void *self, void *regs) __asm__("_ZN20rkvop_pq_hdrvivid_sw3runEP12rk_hdr_reg_t");
int run_hook(void *self, void *regs)
{
	memcpy(snapshot, self, OBJECT_SIZE);
	return stock_run(self, regs);
}

enum {
	META_MAGIC = 0x13e,
	META_HEADER = 32,
	FORMAT_VIVID = 5,
	PAYLOAD_STATIC = 0,
	PAYLOAD_DYNAMIC = 1,
	CODEC_HEVC = 1
};

/* one MPP metadata message: the 32-byte header, then its payload */
static int meta_message(uint8_t *m, int count, int index, int type, const void *payload, int size)
{
	memset(m, 0, META_HEADER);
	put16(m, 0x0, META_MAGIC);
	put16(m, 0x2, (uint16_t)(META_HEADER + size));
	put16(m, 0x4, (uint16_t)count);
	put16(m, 0x6, (uint16_t)index);
	put16(m, 0xa, FORMAT_VIVID);
	put16(m, 0xc, (uint16_t)type);
	put16(m, 0xe, CODEC_HEVC);
	memcpy(m + META_HEADER, payload, size);
	return META_HEADER + size;
}

/* HDR Vivid through hdr_parser and through the port, from the object run() receives */
static int dynamic_cases(void *lib, int (*hdr_parser)(void *), const uint8_t *obj)
{
	static uint8_t params[PARAMS_SIZE], chain[1024], sei[256], mine[REG_SIZE];
	static uint8_t copy[OBJECT_SIZE] __attribute__((aligned(16)));
	int failures = 0, modes[16] = {0}, cases = 0, alone_cases = 0, alone_failures = 0,
	    divergent = 0;
	(void)lib;
	for (int i = 0; i < 400; i++) {
		uint32_t st[STATIC_WORDS] = {0};
		st[0] = 9, st[1] = 9, st[2] = i % 2 ? TRC_PQ_HEVC : TRC_HLG_HEVC;
		st[13] = 1000 + (uint32_t)(drand48() * 3000);
		struct vivid_syntax v;
		random_vivid(&v);
		v.tm_mode = 1;
		for (int k = 0; k < 2; k++) {
			v.tm[k].target_max = (uint16_t)(2000 + drand48() * 1500);
			v.tm[k].k1 %= 2, v.tm[k].k2 %= 2, v.tm[k].k3 %= 3;
		}
		memset(sei, 0, sizeof(sei));
		int sei_size = write_vivid(&v, sei);
		int n = meta_message(chain, 2, 0, PAYLOAD_STATIC, st, sizeof(st));
		meta_message(chain + n, 2, 1, PAYLOAD_DYNAMIC, sei, sei_size);
		memset(params, 0, sizeof(params));
		params[0] = 1;
		uint8_t *p = chain;
		memcpy(params + 0x8, &p, 8);
		struct target_display t = {.eotf = (uint32_t[]){0, 2, 3}[i % 3],
					   .max_luminance = 50 + (uint32_t)(drand48() * 950),
					   .min_luminance = (uint32_t)(drand48() * 500)};
		struct user_cfg u = {.gamma = 1.8f + (float)drand48() * 0.8f,
				     .s2h_sm_ratio = 1.0f,
				     .s2h_scale_ratio = 1.0f,
				     .sdr_colorspace = 2};
		memcpy(params + TARGET, &t, sizeof(t));
		memcpy(params + USER_CFG, &u, sizeof(u));
		memset(snapshot, 0, sizeof(snapshot));
		if (hdr_parser(params))
			continue;
		int delta7 = 0;
		for (int k = 0; k < v.tm_num; k++)
			delta7 |= v.tm[k].base_enable && v.tm[k].delta_mode == 7;
		divergent += delta7;
		if (!delta7) {
			struct rkhdrvivid_input in = {.codec_meta = 1,
						      .format = FORMAT_VIVID,
						      .codec = CODEC_HEVC,
						      .static_meta = st,
						      .dynamic = &v};
			memcpy(in.target, params + TARGET, sizeof(in.target));
			memcpy(in.user, params + USER_CFG, sizeof(in.user));
			static uint8_t alone[REG_SIZE];
			rkhdrvivid_regs(&in, alone);
			alone_cases++;
			if (memcmp(params + REG_IMAGE + COMPARE_FROM, alone + COMPARE_FROM,
				   COMPARE_TO - COMPARE_FROM) &&
			    alone_failures++ < 5)
				for (int k = COMPARE_FROM; k < COMPARE_TO; k += 4)
					if (memcmp(params + REG_IMAGE + k, alone + k, 4)) {
						printf("stock mode %d, mine %u; ",
						       *(int32_t *)(obj + 0x20a0), alone[0x800]);
						printf("standalone dynamic case %d first "
						       "difference at %#x: %08x/%08x\n",
						       i, k, *(uint32_t *)(params + REG_IMAGE + k),
						       *(uint32_t *)(alone + k));
						break;
					}
		}
		int mode = *(int32_t *)(obj + 0x20a0);
		modes[mode & 15]++;
		if (mode > MODE_HLG_TO_SDR_DYN || delta7)
			continue;
		memcpy(copy, obj, OBJECT_SIZE);
		memset(mine, 0, sizeof(mine));
		run_dynamic(copy, mine);
		cases++;
		const uint8_t *stock = params + REG_IMAGE;
		if (memcmp(stock + COMPARE_FROM, mine + COMPARE_FROM, COMPARE_TO - COMPARE_FROM) &&
		    failures++ < 5)
			for (int k = COMPARE_FROM; k < COMPARE_TO; k += 4)
				if (memcmp(stock + k, mine + k, 4)) {
					printf("dynamic case %d (mode %d) first difference at %#x: "
					       "%08x/%08x\n",
					       i, mode, k, *(uint32_t *)(stock + k),
					       *(uint32_t *)(mine + k));
					break;
				}
	}
	printf("dynamic modes seen:");
	for (int m = 0; m < 16; m++)
		if (modes[m])
			printf(" %d x%d", m, modes[m]);
	printf("\nmodes 0 to 3 cases %d, differences %d\n", cases, failures);
	printf(
	    "standalone, HDR Vivid: %d cases, differences %d; %d with Delta mode 7, not compared\n",
	    alone_cases, alone_failures, divergent);
	return failures + alone_failures;
}

int main(void)
{
	canary_slot[0] = 0;
	void *lib = dlopen("libhdr_params_parser.so", RTLD_NOW);
	int (*hdr_parser)(void *) =
	    (int (*)(void *))dlsym(lib, "_Z10hdr_parserP22rk_hdr_parser_params_t");
	stock_run =
	    (int (*)(void *, void *))dlsym(lib, "_ZN20rkvop_pq_hdrvivid_sw3runEP12rk_hdr_reg_t");
	const uint8_t *obj = snapshot;
	static uint8_t params[PARAMS_SIZE], mine[REG_SIZE];
	int cases = 0, failures = 0, modes[16] = {0};
	int standalone_cases = 0, standalone_failures = 0;
	srand48(2);
	for (int i = 0; i < 800; i++) {
		memset(params, 0, sizeof(params));
		*(uint32_t *)(params + DATASPACE) = i % 8 < 4 ? 2 : 3;
		struct target_display t = {.eotf = (uint32_t[]){0, 0, 3, 2}[i % 4],
					   .max_luminance = 50 + (uint32_t)(drand48() * 950),
					   .min_luminance = (uint32_t)(drand48() * 500)};
		struct user_cfg u = {.gamma = 1.8f + (float)drand48() * 0.8f,
				     .s2h_sm_ratio = 1.0f,
				     .s2h_scale_ratio = 1.0f,
				     .sdr_colorspace = 2};
		memcpy(params + TARGET, &t, sizeof(t));
		memcpy(params + USER_CFG, &u, sizeof(u));
		if (hdr_parser(params))
			continue;
		{
			struct rkhdrvivid_input in = {.dataspace =
							  *(uint32_t *)(params + DATASPACE)};
			memcpy(in.target, params + TARGET, sizeof(in.target));
			memcpy(in.user, params + USER_CFG, sizeof(in.user));
			static uint8_t alone[REG_SIZE];
			rkhdrvivid_regs(&in, alone);
			standalone_cases++;
			if (memcmp(params + REG_IMAGE + COMPARE_FROM, alone + COMPARE_FROM,
				   COMPARE_TO - COMPARE_FROM) &&
			    standalone_failures++ < 5)
				for (int k = COMPARE_FROM; k < COMPARE_TO; k += 4)
					if (memcmp(params + REG_IMAGE + k, alone + k, 4)) {
						printf("standalone case %d first difference at "
						       "%#x: %08x/%08x\n",
						       i, k, *(uint32_t *)(params + REG_IMAGE + k),
						       *(uint32_t *)(alone + k));
						break;
					}
		}
		int mode = i32(obj, 0x20a0);
		modes[mode & 15]++;
		if (mode < MODE_HLG_TO_PQ || mode > MODE_HDR10_TO_SDR)
			continue;
		struct mode7_in m7 = {.gamma = f32(obj, 0x209c),
				      .dst_max = f32(obj, 0x20ac),
				      .dst_min = f32(obj, 0x20a8),
				      .master_max = f32(obj, 0x28),
				      .color_space = obj[0],
				      .target_prim = i32(obj, 0x2dc)};
		struct sdr2hdr10_in s2 = {.sm_ratio = f32(obj, 0x20d0),
					  .scale = f32(obj, 0x20d4),
					  .dst_space = i32(obj, 0x2228),
					  .src_space = i32(obj, 0x222c)};
		memset(mine, 0, sizeof(mine));
		run_static(mode, obj[0x2098], &m7, &s2, mine);
		cases++;
		const uint8_t *stock = params + REG_IMAGE;
		if (memcmp(stock + COMPARE_FROM, mine + COMPARE_FROM, COMPARE_TO - COMPARE_FROM)) {
			if (failures++ < 5)
				for (int k = COMPARE_FROM; k < COMPARE_TO; k += 4)
					if (memcmp(stock + k, mine + k, 4)) {
						printf(
						    "case %d first difference at %#x: %08x/%08x\n",
						    i, k, *(uint32_t *)(stock + k),
						    *(uint32_t *)(mine + k));
						break;
					}
		}
	}
	printf("modes seen:");
	for (int m = 0; m < 16; m++)
		if (modes[m])
			printf(" %d x%d", m, modes[m]);
	printf("\nmodes 4 to 7 cases %d, differences %d\n", cases, failures);
	printf("standalone, no metadata: %d cases, differences %d\n", standalone_cases,
	       standalone_failures);
	failures += standalone_failures;
	failures += dynamic_cases(lib, hdr_parser, obj);
	fflush(stdout);
	_exit(failures != 0);
}
