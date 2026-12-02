/* Differential test: each ported function against the stock one, same inputs, bit for bit */
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "../rkhdrvivid.c"

static __thread volatile uint8_t canary_slot[64] __attribute__((used));

enum { THIS_SIZE = 0x4000, CASES = 20000 };

static void *lib;
static uint8_t *self;
static int failures;

static void *sym(const char *name)
{
	void *f = dlsym(lib, name);
	if (!f) {
		fprintf(stderr, "no %s\n", name);
		_exit(1);
	}
	return f;
}

static float rnd(float lo, float hi)
{
	return lo + (hi - lo) * (float)drand48();
}

static void check(const char *what, int i, const void *a, const void *b, size_t n)
{
	if (memcmp(a, b, n) && failures++ < 10) {
		const uint32_t *x = a, *y = b;
		fprintf(stderr, "%s case %d differs:", what, i);
		for (size_t k = 0; k < n / 4; k++)
			if (x[k] != y[k])
				fprintf(stderr, " [%zu] %08x/%08x", k, x[k], y[k]);
		fprintf(stderr, "\n");
	}
}

static void test_basic_curve0(void)
{
	int (*stock)(void *, void *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw14getBasicCurve0EP15BaseFuncParam_t");
	for (int i = 0; i < CASES; i++) {
		float out_a[8] = {0}, out_b[8] = {0};
		struct base_func_param a = {
		    .mode = i & 1,
		    .max_dst = rnd(0.3f, 0.8f),
		    .min_dst = rnd(0.0f, 0.1f),
		    .max_src = rnd(0.4f, 1.0f),
		    .avg = rnd(0.0f, 1.0f),
		};
		struct base_func_param b = a;
		a.out = out_a;
		b.out = out_b;
		stock(self, &a);
		get_basic_curve0(&b);
		check("getBasicCurve0", i, out_a, out_b, sizeof(out_a));
	}
}

static void test_basic_curve(void)
{
	float (*stock)(void *, const float *, float) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw11basic_curveEP19RkBaseCurveParams_tf");
	for (int i = 0; i < CASES; i++) {
		float c[8] = {rnd(1, 7), 2.4f, rnd(0.2f, 2), rnd(0, 0.1f), 1, 1, 1, 1};
		float l = rnd(0, 1);
		float a = stock(self, c, l), b = basic_curve(c, l);
		check("basic_curve", i, &a, &b, sizeof(a));
	}
}

static void test_one_spline0(void)
{
	int (*stock)(void *, void *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw18getOneSplineCurve0EP17SplineFuncParam_t");
	for (int i = 0; i < CASES; i++) {
		float out_a[3] = {9, 9, 9}, out_b[3] = {9, 9, 9};
		struct spline_func_param a = {.mode = i % 3, .avg = rnd(0.0f, 1.0f)};
		struct spline_func_param b = a;
		a.one_spline = out_a;
		b.one_spline = out_b;
		stock(self, &a);
		get_one_spline_curve0(&b);
		check("getOneSplineCurve0", i, out_a, out_b, sizeof(out_a));
	}
}

static void test_three_spline0(void)
{
	int (*stock)(void *, void *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw20getThreeSplineCurve0EP17SplineFuncParam_t");
	for (int i = 0; i < CASES; i++) {
		float basic[8] = {rnd(2, 7), 2.4f, rnd(0.3f, 1.5f), rnd(0, 0.05f), 1, 1, 1, 1};
		float one[3] = {rnd(0, 0.3f), rnd(0.5f, 1.0f), rnd(0, 0.1f)};
		float out_a[11] = {0}, out_b[11] = {0};
		struct spline_func_param a = {.mode = i % 2, .basic = basic, .one_spline = one};
		struct spline_func_param b = a;
		a.three_spline = out_a;
		b.three_spline = out_b;
		stock(self, &a);
		get_three_spline_curve0(&b);
		check("getThreeSplineCurve0", i, out_a, out_b, sizeof(out_a));
	}
}

static void test_hdr10_curve(void)
{
	void (*stock)(void *, uint16_t *, uint16_t *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw20Generate_hdr10_curveEPtS0_");
	enum {
		MASTER = 0x28,
		MODE = 0x20a0,
		DST_MIN = 0x20a8,
		DST_MAX = 0x20ac,
		SAT_GAMMA = 0x21fc,
		TABLE = 0x310,
		ZERO_FROM = 0x21f8,
		ZERO_TO = 0x2228
	};
	static struct hdr10_curve c;
	for (int i = 0; i < CASES / 20; i++) {
		uint16_t tone[257], sat[257];
		float master = i % 7 ? rnd(100, 4000) : 0, dmax = rnd(80, 600), dmin = rnd(0, 0.5f);
		memset(self, 0, THIS_SIZE);
		memcpy(self + MASTER, &master, 4);
		memcpy(self + DST_MAX, &dmax, 4);
		memcpy(self + DST_MIN, &dmin, 4);
		*(int32_t *)(self + MODE) = 7;
		float g = 0.2f;
		memset(self + ZERO_FROM, 0, ZERO_TO - ZERO_FROM);
		memcpy(self + SAT_GAMMA, &g, 4);
		stock(self, tone, sat);
		hdr10_curve(master, dmax, dmin, &c);
		check("hdr10 table", i, self + TABLE, c.table, sizeof(c.table));
		check("hdr10 tone", i, tone, c.tone, sizeof(tone));
		check("hdr10 sat", i, sat, c.sat, sizeof(sat));
	}
}

static void test_mode7(void)
{
	int (*stock)(void *) = sym("_ZN20rkvop_pq_hdrvivid_sw28GenerateHardWareParams_Mode7Ev");
	enum {
		COLOR_SPACE = 0x0,
		MASTER = 0x28,
		TARGET_PRIM = 0x2dc,
		P1318 = 0x1318,
		P1328 = 0x1328,
		P1338 = 0x1338,
		GAMMA = 0x209c,
		MODE = 0x20a0,
		DST_MIN = 0x20a8,
		DST_MAX = 0x20ac
	};
	static uint8_t hw_a[HW_SIZE], hw_b[HW_SIZE], f1318[8], f1328[8];
	static struct hdr10_curve c;
	static const uint8_t spaces[] = {1, 1, 9, 9, 2};
	for (int i = 0; i < CASES / 20; i++) {
		struct mode7_in in = {
		    .gamma = i % 3 ? rnd(1.8f, 2.6f) : 2.2f,
		    .dst_max = rnd(80, 600),
		    .dst_min = rnd(0, 0.5f),
		    .master_max = rnd(100, 4000),
		    .color_space = spaces[i % 5],
		    .target_prim = (i / 5) % 2,
		};
		memset(self, 0, THIS_SIZE);
		memset(hw_a, 0, sizeof(hw_a));
		memset(hw_b, 0, sizeof(hw_b));
		self[COLOR_SPACE] = in.color_space;
		memcpy(self + MASTER, &in.master_max, 4);
		memcpy(self + TARGET_PRIM, &in.target_prim, 4);
		uint8_t *pa = hw_a, *p18 = f1318, *p28 = f1328;
		memcpy(self + P1318, &p18, 8);
		memcpy(self + P1328, &p28, 8);
		memcpy(self + P1338, &pa, 8);
		memcpy(self + GAMMA, &in.gamma, 4);
		*(int32_t *)(self + MODE) = 7;
		memcpy(self + DST_MIN, &in.dst_min, 4);
		memcpy(self + DST_MAX, &in.dst_max, 4);
		stock(self);
		mode7(&in, hw_b, &c);
		check("mode7 hw", i, hw_a, hw_b, sizeof(hw_a));
	}
}

static void test_sdr2hdr10(void)
{
	int (*stock)(void *) = sym("_ZN20rkvop_pq_hdrvivid_sw32GenerateHardWareParams_Sdr2Hdr10Ev");
	int (*stock_hlg)(void *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw30GenerateHardWareParams_Sdr2HlgEv");
	enum {
		P1318 = 0x1318,
		P1E20 = 0x1e20,
		SM = 0x20d0,
		SCALE = 0x20d4,
		DST = 0x2228,
		SRC = 0x222c
	};
	static uint8_t a[S2H_SIZE], b[S2H_SIZE], f1318[8];
	for (int i = 0; i < CASES / 20; i++) {
		struct sdr2hdr10_in in = {.sm_ratio = rnd(0.5f, 1.5f),
					  .scale = rnd(0.5f, 1.5f) * (i % 4 < 2 ? 100 : 203),
					  .dst_space = i % 4,
					  .src_space = (i / 4) % 5};
		memset(self, 0, THIS_SIZE);
		memset(a, 0, sizeof(a));
		memset(b, 0, sizeof(b));
		uint8_t *pa = a, *p18 = f1318;
		memcpy(self + P1318, &p18, 8);
		memcpy(self + P1E20, &pa, 8);
		memcpy(self + SM, &in.sm_ratio, 4);
		memcpy(self + SCALE, &in.scale, 4);
		memcpy(self + DST, &in.dst_space, 4);
		memcpy(self + SRC, &in.src_space, 4);
		int hlg = i % 2;
		(hlg ? stock_hlg : stock)(self);
		(hlg ? sdr2hlg : sdr2hdr10)(&in, b);
		check(hlg ? "sdr2hlg" : "sdr2hdr10", i, a, b, sizeof(a));
		uint32_t tail[2] = {0, hlg ? 3 : 2};
		check("sdr state", i, self + 0x2230, tail, sizeof(tail));
	}
}

static void fill_base(struct base_func_param *bp, int i)
{
	*bp = (struct base_func_param){.mode = i & 1,
				       .max_dst = rnd(0.3f, 0.8f),
				       .min_dst = rnd(0.0f, 0.1f),
				       .max_src = rnd(0.4f, 1.0f),
				       .avg = rnd(0.0f, 1.0f),
				       .meta_max = rnd(0.4f, 0.9f),
				       .meta = {rnd(2, 7), rnd(1.5f, 3), rnd(0.3f, 1.5f),
						rnd(0, 0.05f), rnd(0.8f, 1.2f), rnd(0.8f, 1.2f),
						rnd(0, 0.3f), rnd(0.8f, 1.2f)},
				       .strength = rnd(0, 2)};
}

static void test_adjusters(void)
{
	float (*stock_lum)(void *, float, float, float, float, float) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw13correctMaxLumEfffff");
	int (*stock_adj1)(void *, void *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw14adjBasicCurve1EP15BaseFuncParam_t");
	int (*stock_adj2)(void *, void *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw14adjBasicCurve2EP15BaseFuncParam_t");
	for (int i = 0; i < CASES; i++) {
		float v[5] = {rnd(0, 1), rnd(0, 1), rnd(0, 1), rnd(0, 1), rnd(0, 1)};
		float a = stock_lum(self, v[0], v[1], v[2], v[3], v[4]);
		float b = correct_max_lum(v[0], v[1], v[2], v[3], v[4]);
		check("correctMaxLum", i, &a, &b, sizeof(a));
		struct base_func_param pa, pb;
		float oa[8] = {0}, ob[8] = {0};
		fill_base(&pa, i);
		pb = pa;
		pa.out = oa;
		pb.out = ob;
		stock_adj1(self, &pa);
		adj_basic_curve1(&pb);
		check("adjBasicCurve1", i, oa, ob, sizeof(oa));
		memset(oa, 0, sizeof(oa));
		memset(ob, 0, sizeof(ob));
		stock_adj2(self, &pa);
		adj_basic_curve2(&pb);
		check("adjBasicCurve2", i, oa, ob, sizeof(oa));
	}
}

static void test_adj_one_spline0(void)
{
	int (*stock)(void *, void *, unsigned, unsigned) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw18adjOneSplineCurve0EP17SplineFuncParam_thh");
	for (int i = 0; i < CASES; i++) {
		float ba[8] = {rnd(1.5f, 8.5f), rnd(2.3f, 2.5f), rnd(0.4f, 1.2f), rnd(0, 0.05f),
			       rnd(0.9f, 1.1f), rnd(0.8f, 1.2f), rnd(0, 0.3f),	  rnd(0.8f, 1.2f)};
		float oa[3] = {rnd(0, 0.5f), rnd(0.3f, 1.1f), 0.01f};
		float bb[8], ob[3];
		memcpy(bb, ba, sizeof(ba));
		memcpy(ob, oa, sizeof(oa));
		struct spline_func_param a = {.max_dst = rnd(0.3f, 0.8f),
					      .max_src = rnd(0.5f, 1.0f)};
		struct spline_func_param b = a;
		a.basic = ba, a.one_spline = oa;
		b.basic = bb, b.one_spline = ob;
		unsigned kind = i % 4, enabled = i % 7 != 0;
		stock(self, &a, kind, enabled);
		adj_one_spline_curve0(&b, kind, enabled);
		check("adjOneSplineCurve0 spline", i, oa, ob, sizeof(oa));
		check("adjOneSplineCurve0 basic", i, ba, bb, sizeof(ba));
	}
}

static void test_three_spline1(void)
{
	int (*stock)(void *, void *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw20getThreeSplineCurve1EP17SplineFuncParam_t");
	for (int i = 0; i < CASES; i++) {
		float basic[12] = {rnd(2, 7), 2.4f, rnd(0.3f, 1.5f), rnd(0, 0.05f),
				   1,	      1,    rnd(0, 0.2f),    1};
		uint16_t kind = (uint16_t)(i % 8);
		memcpy((uint8_t *)basic + 0x20, &kind, sizeof(kind));
		float one[3] = {rnd(0, 0.3f), rnd(0.5f, 1.0f), rnd(0, 0.1f)};
		float meta[12] = {0};
		meta[4] = rnd(0.02f, 0.2f), meta[5] = rnd(0.02f, 0.2f), meta[8] = rnd(0, 1);
		float out_a[11] = {0}, out_b[11] = {0};
		struct spline_func_param a = {.meta = meta, .basic = basic, .one_spline = one};
		struct spline_func_param b = a;
		a.three_spline = out_a;
		b.three_spline = out_b;
		stock(self, &a);
		get_three_spline_curve1(&b);
		check("getThreeSplineCurve1", i, out_a, out_b, sizeof(out_a));
	}
}

static void test_three_spline2(void)
{
	int (*stock)(void *, void *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw20getThreeSplineCurve2EP17SplineFuncParam_t");
	for (int i = 0; i < CASES; i++) {
		float basic[12] = {rnd(2, 7), 2.4f, rnd(0.3f, 1.5f), rnd(0, 0.05f),
				   1,	      1,    rnd(0, 0.2f),    1};
		uint16_t kind = (uint16_t)((i / 4) % 8), mode = (uint16_t)(i % 4);
		memcpy((uint8_t *)basic + 0x20, &kind, sizeof(kind));
		float meta[12] = {0};
		memcpy(meta, &mode, sizeof(mode));
		meta[1] = rnd(0, 0.5f), meta[3] = rnd(0.2f, 0.5f), meta[4] = rnd(0.02f, 0.2f);
		meta[5] = rnd(0.02f, 0.2f), meta[8] = rnd(-1, 1);
		float ts_a[24] = {0}, ts_b[24];
		ts_a[2] = rnd(0.2f, 0.6f);
		memcpy(ts_b, ts_a, sizeof(ts_a));
		struct spline_func_param a = {.max_dst = rnd(0.3f, 0.9f),
					      .y3_override = rnd(0.3f, 0.9f),
					      .meta = meta,
					      .basic = basic};
		struct spline_func_param b = a;
		a.three_spline = ts_a;
		b.three_spline = ts_b;
		stock(self, &a);
		get_three_spline_curve2(&b);
		check("getThreeSplineCurve2", i, ts_a, ts_b, sizeof(ts_a));
		check("getThreeSplineCurve2 done", i, &a.second_done, &b.second_done, 1);
	}
}

static void test_tone_curve_mapping(void)
{
	void (*stock)(void *, void *, void *, const float *, int, int, int, int, int, int,
		      float *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw16toneCurveMappingEP17SplineFuncParam_tP24rk_hdrvivid_"
		"three_splinePfiiiiiiS4_");
	enum { POINTS = 256, BASIC_BEYOND = 0x21f1 };
	static float in[POINTS], out_a[POINTS], out_b[POINTS];
	for (int i = 0; i < CASES / 20; i++) {
		float basic[12] = {rnd(2, 7), 2.4f, rnd(0.5f, 1.2f), rnd(0, 0.05f),
				   1,	      1,    rnd(0, 0.2f),    1};
		float lo = rnd(0.02f, 0.1f), th2 = lo + rnd(0.02f, 0.1f),
		      th3 = th2 + rnd(0.02f, 0.1f);
		float th1b = th3 + rnd(0.05f, 0.2f), th2b = th1b + rnd(0.02f, 0.1f),
		      th3b = th2b + rnd(0.02f, 0.1f);
		float ts[24];
		for (int k = 0; k < 24; k++)
			ts[k] = rnd(-1, 1);
		ts[0] = lo, ts[1] = th2, ts[2] = th3, ts[11] = th1b, ts[12] = th2b, ts[13] = th3b;
		float one_a[6] = {0, rnd(0.5f, 1), rnd(0, 0.05f), 0, 0, 0}, one_b[6];
		memcpy(one_b, one_a, sizeof(one_a));
		for (int k = 0; k < POINTS; k++)
			in[k] = (float)k / (POINTS - 1);
		struct spline_func_param a = {
		    .basic = basic, .three_spline = ts, .second_done = (uint8_t)(i % 3 != 0)};
		struct spline_func_param b = a;
		a.one_spline = one_a;
		b.one_spline = one_b;
		memset(self, 0, THIS_SIZE);
		self[BASIC_BEYOND] = (uint8_t)(i % 2);
		stock(self, &a, ts, in, 0, 0, POINTS, 1, POINTS, POINTS, out_a);
		tone_curve_mapping(i % 2, &b, in, POINTS, 1, POINTS, POINTS, out_b);
		check("toneCurveMapping", i, out_a, out_b, sizeof(out_a));
		check("toneCurveMapping tail", i, one_a, one_b, sizeof(one_a));
	}
}

static void test_tone_curve_lut(void)
{
	void (*stock)(void *, void *, void *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw22Generate_ToneCurve_LUTEP17SplineFuncParam_tP24rk_"
		"hdrvivid_three_spline");
	int (*stock_one1)(void *, void *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw18getOneSplineCurve1EP17SplineFuncParam_t");
	enum { MODE = 0x20a0, BASIC_BEYOND = 0x21f1, TABLE = 0x310 };
	static float mine[GRID];
	for (int i = 0; i < CASES / 20; i++) {
		float basic[12] = {rnd(2, 7), 2.4f, rnd(0.5f, 1.2f), rnd(0, 0.05f),
				   1,	      1,    rnd(0, 0.2f),    1};
		float lo = rnd(0.02f, 0.1f), th2 = lo + rnd(0.02f, 0.1f),
		      th3 = th2 + rnd(0.02f, 0.1f);
		float ts[24];
		for (int k = 0; k < 24; k++)
			ts[k] = rnd(-1, 1);
		ts[0] = lo, ts[1] = th2, ts[2] = th3;
		ts[11] = th3 + 0.1f, ts[12] = th3 + 0.2f, ts[13] = th3 + 0.3f;
		float meta[12];
		for (int k = 0; k < 12; k++)
			meta[k] = rnd(0, 1);
		float one_a[6] = {0}, one_b[6] = {0};
		struct spline_func_param a = {.meta = meta,
					      .basic = basic,
					      .three_spline = ts,
					      .second_done = (uint8_t)(i % 2)};
		struct spline_func_param b = a;
		a.one_spline = one_a;
		b.one_spline = one_b;
		stock_one1(self, &a);
		get_one_spline_curve1(&b);
		check("getOneSplineCurve1", i, one_a, one_b, sizeof(one_a));
		int mode = i % 3 ? 0 : 7, beyond = (i / 2) % 2;
		memset(self, 0, THIS_SIZE);
		*(int32_t *)(self + MODE) = mode;
		self[BASIC_BEYOND] = (uint8_t)beyond;
		stock(self, &a, ts);
		generate_tone_curve_lut(mode, beyond, &b, mine);
		check("Generate_ToneCurve_LUT", i, self + TABLE, mine, sizeof(mine));
		check("Generate_ToneCurve_LUT tail", i, one_a, one_b, sizeof(one_a));
	}
}

static void random_object(uint8_t *o, int i)
{
	memset(o, 0, THIS_SIZE);
	float f;
#define PUTF(off, v) (f = (v), memcpy(o + (off), &f, 4))
	PUTF(0x28, rnd(200, 4000));
	PUTF(0x3c, rnd(0.2f, 0.8f));
	PUTF(0x40, rnd(0.2f, 0.9f));
	PUTF(0x44, rnd(0, 0.5f));
	put16(o, 0x48, (uint16_t)(i % 3 != 0));
	put16(o, 0x4a, (uint16_t)(i % 4));
	for (int k = 0; k < 2; k++) {
		uint8_t *g = o + 0x4c + 0x80 * k;
		float max = (i + k) % 3 ? rnd(0.45f, 0.75f) : 0.5081f;
		put16(g, 0, (uint16_t)((i / 3 + k) % 2 ? 0x820 : (int)(max * 4095)));
		PUTF(0x4c + 0x80 * k + 4, max);
		put16(g, 8, (uint16_t)((i / 5 + k) % 3 != 0));
		float curve[8] = {rnd(2, 7),	 rnd(2.3f, 2.5f), rnd(0.4f, 1.2f),
				  rnd(0, 0.05f), rnd(0.9f, 1.1f), rnd(0.8f, 1.2f),
				  rnd(0, 0.3f),	 rnd(0.8f, 1.2f)};
		memcpy(g + 0x0c, curve, sizeof(curve));
		put16(g, 0x2c, (uint16_t)((i / 7 + k) % 8));
		PUTF(0x4c + 0x80 * k + 0x30, rnd(0, 1.5f));
		put16(g, 0x34, (uint16_t)((i / 11 + k) % 2));
		g[0x36] = (uint8_t)((i / 13 + k) % 3);
		for (int j = 0; j < 2; j++) {
			uint8_t *e = g + 0x38 + 0x24 * j;
			put16(e, 0, (uint16_t)((i / 17 + j + k) % 4));
			float ev[8] = {rnd(0, 0.3f),
				       rnd(0.5f, 1.0f),
				       rnd(0, 0.05f),
				       rnd(0.1f, 0.4f),
				       rnd(0.02f, 0.15f),
				       rnd(0.02f, 0.15f),
				       0,
				       rnd(-1, 1)};
			memcpy(e + 4, ev, sizeof(ev));
		}
	}
	uint32_t sat = (uint32_t)((i % 2) | ((i / 2 % 3) << 16));
	memcpy(o + 0x14c, &sat, 4);
	PUTF(0x150, rnd(0.1f, 1));
	PUTF(0x154, rnd(0, 1));
	put16(o, 0x172, (uint16_t)(i % 4));
	PUTF(0x20a8, rnd(0, 0.5f));
	PUTF(0x20ac, i % 5 ? rnd(100, 1000) : 100.0f);
#undef PUTF
}

static void test_pq_curve(void)
{
	void (*stock)(void *, uint16_t *, uint16_t *) =
	    sym("_ZN20rkvop_pq_hdrvivid_sw17Generate_pq_curveEPtS0_");
	static uint8_t mine[THIS_SIZE] __attribute__((aligned(16)));
	static const int pointers[] = {0x2140, 0x21d0, 0x21d8, 0x21e0, 0x21e8};
	for (int i = 0; i < CASES / 20; i++) {
		uint16_t tone_a[257], sat_a[257], tone_b[257], sat_b[257];
		random_object(self, i);
		memcpy(mine, self, THIS_SIZE);
		stock(self, tone_a, sat_a);
		generate_pq_curve(mine, tone_b, sat_b);
		for (unsigned p = 0; p < sizeof(pointers) / sizeof(pointers[0]); p++) {
			memset(self + pointers[p], 0, 8);
			memset(mine + pointers[p], 0, 8);
		}
		check("Generate_pq_curve tone", i, tone_a, tone_b, sizeof(tone_a));
		check("Generate_pq_curve sat", i, sat_a, sat_b, sizeof(sat_a));
		check("Generate_pq_curve state", i, self + 0x20d8, mine + 0x20d8, 0x2228 - 0x20d8);
		check("Generate_pq_curve table", i, self + 0x310, mine + 0x310, 0x1000);
	}
}

static void test_run_dynamic(void)
{
	int (*stock_run)(void *, void *) = sym("_ZN20rkvop_pq_hdrvivid_sw3runEP12rk_hdr_reg_t");
	static uint8_t mine[THIS_SIZE] __attribute__((aligned(16)));
	static uint8_t hw[0xc00], s2h[0x258], ctrl[16], en[8], path[8], regs_a[0xc84],
	    regs_b[0xc84];
	for (int i = 0; i < CASES / 20; i++) {
		random_object(self, i);
		int32_t mode = i % 4;
		*(int32_t *)(self + 0x20a0) = mode;
		float g = i % 3 ? rnd(1.8f, 2.6f) : 2.2f, sm = rnd(0.5f, 1.5f),
		      scale = rnd(0.5f, 1.5f);
		memcpy(self + 0x209c, &g, 4);
		memcpy(self + 0x20d0, &sm, 4);
		memcpy(self + 0x20d4, &scale, 4);
		*(int32_t *)(self + 0x2228) = i % 3;
		*(int32_t *)(self + 0x222c) = i % 2 ? 3 : 2;
		self[0x2098] = (uint8_t)(i % 5 == 0);
		memcpy(mine, self, THIS_SIZE);
		memset(hw, 0, sizeof(hw));
		memset(s2h, 0, sizeof(s2h));
		memset(regs_a, 0, sizeof(regs_a));
		memset(regs_b, 0, sizeof(regs_b));
		uint8_t *p;
		p = en, memcpy(self + 0x1318, &p, 8);
		p = path, memcpy(self + 0x1328, &p, 8);
		p = hw, memcpy(self + 0x1338, &p, 8);
		p = s2h, memcpy(self + 0x1e20, &p, 8);
		p = ctrl, memcpy(self + 0x2080, &p, 8);
		stock_run(self, regs_a);
		run_dynamic(mine, regs_b);
		check("run dynamic", i, regs_a + 8, regs_b + 8, 0xc24 - 8);
	}
}

static void test_update_dynamic(void)
{
	int (*stock)(const void *, void *) = sym(
	    "_Z32rk_hdrvivid_updateDynamicParamesP17RkDynamicMeta_tagP24rk_hdrvivid_dynamic_meta");
	static uint8_t raw[0x200], a[0x400], b[0x400];
	int returned_ok = 0;
	for (int i = 0; i < CASES; i++) {
		for (unsigned k = 0; k < sizeof(raw); k++)
			raw[k] = (uint8_t)lrand48();
		put16(raw, 2, (uint16_t)(1 + i % 2));
		for (int g = 0; g < 2; g++) {
			uint8_t *gi = raw + 0xa8 * g;
			put16(gi, 0xc, (uint16_t)(i % 5 != 0));
			put16(gi, 0xe, (uint16_t)(i % 3));
			for (int j = 0; j < 2; j++) {
				uint8_t *ij = gi + 0x10 + 0x44 * j;
				put16(ij, 0, (uint16_t)(i % 13 ? 0x7c6 + lrand48() % 2000 : 0x700));
				put16(ij, 2, (uint16_t)(1 + lrand48() % 4095));
				put16(ij, 4, (uint16_t)(i % 7 != 0));
				for (int k = 0; k < 3; k++)
					put16(
					    ij, 0x1c + 2 * k,
					    (uint16_t)(i % 17 ? lrand48() % (k == 2 ? 3 : 2) : 5));
				put16(ij, 0x22, (uint16_t)(lrand48() % 8));
				put16(ij, 0x26, (uint16_t)(i % 4 != 0));
				put16(ij, 0x28, (uint16_t)(i % 3));
			}
			put16(gi, 0x98, (uint16_t)(i % 2));
			put16(gi, 0x9a, (uint16_t)(i % 19 ? 1 + lrand48() % 6 : 0));
		}
		memset(a, 0x55, sizeof(a));
		memset(b, 0x55, sizeof(b));
		int ra = stock(raw, a), rb = update_dynamic_params(raw, b);
		returned_ok += ra == 0;
		check("updateDynamicParames ret", i, &ra, &rb, sizeof(ra));
		check("updateDynamicParames", i, a, b, sizeof(a));
	}
	printf("updateDynamicParames returned 0 in %d of %d\n", returned_ok, CASES);
}

#include "sei_writer.h"

static void test_vivid_syntax(void)
{
	int (*stock)(void *, int, void *) = sym("_Z18ParsingDynamicMetaPviP17RkDynamicMeta_tag");
	static uint8_t sei[256], a[0x400], b[0x400];
	for (int i = 0; i < CASES; i++) {
		struct vivid_syntax v;
		random_vivid(&v);
		memset(sei, 0, sizeof(sei));
		int size = write_vivid(&v, sei);
		memset(a, 0, sizeof(a));
		memset(b, 0, sizeof(b));
		int ret = stock(sei, size, a);
		raw_from_vivid(&v, b);
		int zero = 0;
		check("ParsingDynamicMeta ret", i, &ret, &zero, sizeof(ret));
		check("raw_from_vivid", i, a, b, sizeof(a));
	}
}

int main(void)
{
	canary_slot[0] = 0;
	lib = dlopen("libhdr_params_parser.so", RTLD_NOW);
	if (!lib) {
		fprintf(stderr, "%s\n", dlerror());
		return 1;
	}
	self = aligned_alloc(16, THIS_SIZE);
	srand48(1);
	test_basic_curve();
	test_basic_curve0();
	test_one_spline0();
	test_three_spline0();
	test_hdr10_curve();
	test_mode7();
	test_sdr2hdr10();
	test_adjusters();
	test_adj_one_spline0();
	test_three_spline1();
	test_three_spline2();
	test_tone_curve_mapping();
	test_tone_curve_lut();
	test_pq_curve();
	test_run_dynamic();
	test_update_dynamic();
	test_vivid_syntax();
	printf("%d differences\n", failures);
	fflush(stdout);
	_exit(failures != 0);
}
