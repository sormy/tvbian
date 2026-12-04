/* libhdr_params_parser.so ported: its float32 steps, fused where it fuses */
#include "rkhdrvivid.h"
#include <math.h>
#include <stdint.h>
#include <string.h>

/* rodata, by the library's own bit patterns */
static inline float bits(uint32_t u)
{
	float f;
	memcpy(&f, &u, sizeof(f));
	return f;
}
#define K_AVG_LOW_SPLINE bits(0x3e99999a) /* 0.3 */
#define K_AVG_LOW	 bits(0x3dcccccd) /* 0.1 */
#define K_AVG_HIGH	 bits(0x3f19999a) /* 0.6 */
#define K_SRC_HIGH	 bits(0x3f666666) /* 0.9 */
#define K_SRC_LOW	 bits(0x3f2b851f) /* 0.67 */
#define K_BASIC_M	 bits(0x4019999a) /* 2.4 */
#define K_SPLINE_OFFSET	 bits(0xbe99999a) /* -0.3 */
#define K_SPLINE_SLOPE1	 bits(0xbeaaaab0)
#define K_SPLINE_SLOPE0A bits(0xbeffffff)
#define K_SPLINE_SLOPE0B bits(0xbe088890)
#define K_SPLINE_HIGH0	 bits(0x3f75c28f) /* 0.96 */

/* BaseFuncParam_t, by offset */
struct base_func_param {
	int32_t mode;	/* 0x00 */
	float max_dst;	/* 0x04, PQ */
	float min_dst;	/* 0x08, PQ */
	float max_src;	/* 0x0c, PQ */
	float avg;	/* 0x10 */
	float meta_max; /* 0x14: the metadata's target display, PQ */
	float unused18; /* 0x18 */
	float meta[8];	/* 0x1c: the metadata's p, m, a, b, n, k1..k3 */
	float strength; /* 0x3c */
	float *out;	/* 0x40: p, m, a, b, n, k1..k3 */
};

/* RkBaseCurveParams_t: a * (p L^n / ((k1 p - k2) L^n + k3))^m + b */
float basic_curve(const float *c, float l)
{
	float ln = powf(l, c[4]);
	float den = fmaf(ln, fmaf(c[5], c[0], -c[6]), c[7]);
	return fmaf(powf(ln * c[0] / den, c[1]), c[2], c[3]);
}

int get_basic_curve0(struct base_func_param *bp)
{
	float s0, s1;
	if (bp->mode == 0) {
		s1 = K_AVG_LOW_SPLINE;
		s0 = 4.0f;
	} else {
		s1 = K_AVG_LOW;
		s0 = 6.0f;
	}
	float avg = bp->avg;
	float above = avg > K_AVG_HIGH ? 1.0f : 0.0f;
	float not_above = avg > K_AVG_HIGH ? 0.0f : 1.0f;
	float t = (avg - s1) / (K_AVG_HIGH - s1);
	float t35 = t * 3.5f;
	float omt = 1.0f - t;
	float p_above = above * 3.5f;
	float between = avg < s1 ? 0.0f : not_above;
	float below = avg < s1 ? 1.0f : 0.0f;
	float lerp = fmaf(omt, s0, t35);
	float p_between = lerp * between;
	float p_below = below * s0;

	float k_low, k_high, base;
	if (bp->mode == 0) {
		k_high = K_SRC_HIGH;
		k_low = 0.75f;
		base = 0.0f;
	} else {
		k_low = K_SRC_LOW;
		base = K_AVG_LOW_SPLINE;
		k_high = 0.75f;
	}
	float src = bp->max_src;
	float span = k_high - k_low;
	float p_a = (p_below + p_above) + p_between;
	float u = (src - k_low) / span;
	float s_above = src > k_high ? 1.0f : 0.0f;
	float s_not_above = src > k_high ? 0.0f : 1.0f;
	float u6 = u * K_AVG_HIGH;
	float omu = 1.0f - u;
	float s_below = src < k_low ? 1.0f : 0.0f;
	float s_between = src < k_low ? 0.0f : s_not_above;
	float acc = fmaf(s_above, K_AVG_HIGH, p_a);
	float lerp2 = fmaf(omu, base, u6);
	float acc2 = fmaf(s_below, base, acc);
	float p = fmaf(lerp2, s_between, acc2);

	float num = p * src;
	float den = fmaf(p - 1.0f, src, 1.0f);
	float shaped = powf(num / den, K_BASIC_M);
	float a = (bp->max_dst - bp->min_dst) / shaped;
	float *o = bp->out;
	o[0] = p;
	o[1] = K_BASIC_M;
	o[2] = a;
	memcpy(&o[3], &bp->min_dst, sizeof(float));
	o[4] = o[5] = o[6] = o[7] = 1.0f;
	return 0;
}

/* SplineFuncParam_t, by offset */
struct spline_func_param {
	int32_t mode;	   /* 0x00 */
	float max_dst;	   /* 0x04 */
	float min_dst;	   /* 0x08 */
	float max_src;	   /* 0x0c */
	float avg;	   /* 0x10 */
	float y3_override; /* 0x14 */
	float *meta;  /* 0x18: the metadata's three spline: th1 delta 0x10, th2 delta 0x14, strength
			 0x20 */
	float *basic; /* 0x20 */
	float *one_spline;   /* 0x28 */
	float *three_spline; /* 0x30 */
	uint8_t second_done; /* 0x38: getThreeSplineCurve2 made the second segment */
};

int get_one_spline_curve0(struct spline_func_param *sp)
{
	float avg = sp->avg, lo, hi;
	float above = avg > K_AVG_HIGH ? 1.0f : 0.0f;
	float not_above = avg > K_AVG_HIGH ? 0.0f : 1.0f;
	float below = avg < K_AVG_LOW_SPLINE ? 1.0f : 0.0f;
	float between = avg < K_AVG_LOW_SPLINE ? 0.0f : not_above;
	float shifted = avg + K_SPLINE_OFFSET;
	if (sp->mode == 0) {
		float lo_line = fmaf(shifted, K_SPLINE_SLOPE0A, 0.25f);
		float hi_line = fmaf(shifted, K_SPLINE_SLOPE0B, 1.0f);
		lo = fmaf(lo_line, between, fmaf(below, 0.25f, above * K_AVG_LOW));
		hi = fmaf(hi_line, between, fmaf(above, K_SPLINE_HIGH0, below));
	} else if (sp->mode == 1) {
		float hi_line = fmaf(shifted, K_SPLINE_SLOPE1, 1.0f);
		lo = 0.0f;
		hi = fmaf(hi_line, between, fmaf(above, K_SRC_HIGH, below));
	} else {
		lo = hi = 0.0f;
	}
	sp->one_spline[0] = lo;
	sp->one_spline[1] = hi;
	sp->one_spline[2] = 0.0f;
	return 0;
}

static inline float fnmsubf(float n, float m, float a)
{
	return fmaf(n, m, -a);
}
static inline float fmsubf(float n, float m, float a)
{
	return fmaf(-n, m, a);
}
static inline double fnmsubd(double n, double m, double a)
{
	return fma(n, m, -a);
}
static inline double fmsubd(double n, double m, double a)
{
	return fma(-n, m, a);
}
static inline double dbits(uint64_t u)
{
	double d;
	memcpy(&d, &u, sizeof(d));
	return d;
}

#define K_TH_STEP    bits(0x3e19999a)	       /* 0.15 */
#define K_TH_NEG     bits(0xbee66667)	       /* -0.45 */
#define K_TH_SQ	     bits(0x3cb851ec)	       /* 0.0225 */
#define KD_Y_WEIGHT  dbits(0x3fb147ae2b851ec0) /* 0.0675 */
#define KD_HI_WEIGHT dbits(0xbfd3333340000000) /* -0.3 */
#define KD_SCALE3    dbits(0x404638e37f684be4) /* 44.44 */
#define KD_SCALE1    dbits(0x407284bd83b156ec) /* 296.30 */
#define KD_MIX	     dbits(0x3fdccccce0000000) /* 0.45 */

int get_three_spline_curve0(struct spline_func_param *sp)
{
	const float *b = sp->basic, *os = sp->one_spline;
	float lo = os[0], hi = os[1], os2 = os[2];
	float n = b[4], k1 = b[5], p = b[0], m = b[1], a = b[2], off = b[3], k2 = b[6], k3 = b[7];
	float th2 = lo + K_TH_STEP;
	float th3 = fmaf(th2, 1.5f, lo * -0.5f);
	float y1 = fmaf(hi, lo, os2);

	float ln3 = powf(th3, n);
	float kp = fnmsubf(k1, p, k2);
	float pln3 = ln3 * p;
	float inner3 = pln3 / fmaf(ln3, kp, k3);
	float y3 = fmaf(powf(inner3, m), a, off);

	float y2;
	if (sp->mode == 0) {
		y2 = (y3 - y1) * K_TH_STEP / (th3 - lo) + y1;
	} else if (sp->mode == 1) {
		float ln2 = powf(th2, n);
		float inner2 = ln2 * p / fmaf(ln2, kp, k3);
		y2 = fmaf(powf(inner2, m), a, off);
	} else {
		hi = os[1];
		y2 = 0.0f;
	}

	float powm1 = powf(inner3, m + 1.0f);
	double recip = (double)(1.0f / pln3);
	float shape = (float)(recip * (recip * (double)powm1));
	float pown1 = powf(th3, n + -1.0f);

	float d = th3 - th2;
	double dy1 = y1, dy2 = y2, dd = d, dd2 = dd * dd;
	double acc = fnmsubd((double)y3, KD_Y_WEIGHT, fma(dd2, dy1 * 3.0, dy2 * KD_Y_WEIGHT));
	float coef = m * p * n * a * k3;
	double hi_term = (double)hi * KD_HI_WEIGHT;
	float slope3 = coef * (pown1 * shape);
	float r = fmaf(slope3, d, y2 - y3);
	double y_lin = fma(dy2 - dy1, 3.0, hi_term);
	float *t = sp->three_spline;
	t[0] = lo;
	t[1] = th2;
	float d2 = d * d;
	float w = fmaf(d, K_TH_STEP, K_TH_SQ);
	float slope_term = d * (K_TH_SQ * slope3);
	acc = fma(dd2 * 3.0, dy2, acc);
	float hi_d2 = d2 * (K_TH_STEP * hi);
	double c_num = acc - (double)slope_term - (double)hi_d2;
	double c_den = dd * ((double)w + (double)w);
	float c = (float)(c_num / c_den);
	t[2] = th3;
	t[3] = y1;
	float two_d3 = d * (d2 + d2);
	float q = fmaf(c + hi, K_TH_STEP, y1 + y1);
	float c15 = c * K_TH_STEP;
	float e3 = (float)((y_lin - (double)c15) * KD_SCALE3);
	float e1 = (float)(fmsubd(dy2, 2.0, (double)q) * KD_SCALE1);
	float r2 = fmaf(d2 * K_TH_NEG, e1, fmsubf(e3, d2, r));
	t[4] = hi;
	t[5] = e3;
	t[6] = e1;
	t[7] = y2;
	t[8] = c;
	t[9] = (float)fma((double)e1, KD_MIX, (double)e3);
	t[10] = r2 / two_d3;
	return 0;
}

#define K_NITS_TO_PQ	 bits(0x38d1b717) /* 1e-4: nits over the PQ peak */
#define K_PQ_M1		 bits(0x3e232000)
#define K_PQ_C1		 bits(0x3f560000)
#define K_PQ_C2		 bits(0x4196d000)
#define K_PQ_C3		 bits(0x41958000)
#define K_PQ_M2		 bits(0x429db000)
#define K_MASTER_MIN	 bits(0x43480000) /* 200 nits */
#define K_MASTER_DEFAULT bits(0x447a0000) /* 1000 nits */
#define K_GRID_STEP	 bits(0x3a802008) /* 1/1023 */
#define K_TONE_SCALE	 bits(0x45ffc000) /* 8184 */
#define K_SAT_STRENGTH	 bits(0x3f4ccccd) /* 0.8 */
#define K_SAT_SCALE	 bits(0x44800000) /* 1024 */

enum { GRID = 1024, TONE_TAB = 257, SAT_MAX = 0x3ff };
/* a tone register's tone, below its saturation */
#define TONE_MASK 0x1fffu

/* SMPTE ST 2084 inverse EOTF, nits to PQ */
static float pq_from_nits(float nits)
{
	float l = powf(nits * K_NITS_TO_PQ, K_PQ_M1);
	return powf(fmaf(l, K_PQ_C2, K_PQ_C1) / fmaf(l, K_PQ_C3, 1.0f), K_PQ_M2);
}

/* the curve at x: the one spline, two cubics, then the basic curve */
static float tone_map(const struct spline_func_param *sp, float x)
{
	const float *t = sp->three_spline, *b = sp->basic;
	if (x <= t[0])
		return fmaf(sp->one_spline[1], x, sp->one_spline[2]);
	if (x <= t[1]) {
		float dx = x - t[0];
		return fmaf(fmaf(fmaf(t[6], dx, t[5]), dx, t[4]), dx, t[3]);
	}
	if (x <= t[2]) {
		float dx = x - t[1];
		return fmaf(fmaf(fmaf(t[10], dx, t[9]), dx, t[8]), dx, t[7]);
	}
	float ln = powf(x, b[4]);
	float inner = ln * b[0] / fmaf(ln, fnmsubf(b[5], b[0], b[6]), b[7]);
	return fmaf(powf(inner, b[1]), b[2], b[3]);
}

struct hdr10_curve {
	float base_out[8], one_out[3], three_out[11];
	float table[GRID];
	uint16_t tone[TONE_TAB], sat[TONE_TAB];
};

/* Generate_hdr10_curve for HDR10 to SDR: mastering peak and target range in nits */
void hdr10_curve(float master_max, float dst_max, float dst_min, struct hdr10_curve *c)
{
	if (!(master_max >= K_MASTER_MIN))
		master_max = K_MASTER_DEFAULT;
	float src = pq_from_nits(master_max);
	float max_dst = pq_from_nits(dst_max);
	float min_dst = pq_from_nits(dst_min);

	struct base_func_param bp = {
	    .mode = 1,
	    .max_dst = max_dst,
	    .min_dst = min_dst,
	    .max_src = src,
	    .avg = 0.5f,
	    .out = c->base_out,
	};
	get_basic_curve0(&bp);
	struct spline_func_param sp = {
	    .mode = 1,
	    .max_dst = max_dst,
	    .min_dst = min_dst,
	    .max_src = src,
	    .avg = 0.5f,
	    .basic = c->base_out,
	    .one_spline = c->one_out,
	    .three_spline = c->three_out,
	};
	get_one_spline_curve0(&sp);
	get_three_spline_curve0(&sp);
	for (int i = 0; i < GRID; i++)
		c->table[i] = tone_map(&sp, (float)i * K_GRID_STEP);

	for (int i = 0; i < TONE_TAB - 1; i++)
		c->tone[i] = (uint16_t)(int)((double)(c->table[4 * i] * K_TONE_SCALE) + 0.5);
	c->tone[TONE_TAB - 1] = (uint16_t)(int)((double)(c->table[GRID - 1] * K_TONE_SCALE) + 0.5);

	float sat_gamma = bits(0x3e4ccccd); /* 0.2 */
	float at_zero = (float)pow(0.0, (double)sat_gamma);
	for (int k = 0; k < TONE_TAB; k++) {
		int idx = 4 * k < SAT_MAX ? 4 * k : SAT_MAX;
		float x = (float)idx * K_GRID_STEP;
		float r = at_zero;
		if (x > 0.0f)
			r = powf(c->table[idx] / x, sat_gamma);
		r = fmaxf(fminf(r * K_SAT_STRENGTH, 1.0f), 0.0f);
		int v = (int)((double)fmsubf(r, K_SAT_SCALE, K_SAT_SCALE) + 0.5);
		c->sat[k] = (unsigned)v < SAT_MAX ? v : SAT_MAX;
	}
}

/* g_sw_gamma_tab_diff: each gamma point's step, as a power of two */
static const uint8_t gamma_step_log2[130] = {
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4,
    4, 4, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6,
    6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6,
    6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 7, 7, 7, 7, 7, 7, 7, 7,
    7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 9, 10,
};

/* BT.2020 to BT.709 in Q10, row-major */
static const int16_t bt2020_to_bt709[9] = {1700, -602, -75, -128, 1160, -9, -19, -103, 1146};

#define K_GAMMA_SCALE bits(0x43000000)		/* 128 */
#define KD_LOW_SCALE  dbits(0x410ff80000000000) /* 261888 */

enum {
	HW_TONE = 0x000,
	HW_SAT = 0x202,
	HW_GAMMA = 0x404,
	HW_GAMMA_LOW = 0x50a,
	HW_GAMMA_LOW11 = 0x52a,
	HW_FLAG_52C = 0x52c,
	HW_MATRIX = 0x52e,
	HW_FLAG_540 = 0x540,
	HW_FLAG_541 = 0x541,
	HW_FLAG_542 = 0x542,
	HW_RANGE_INV = 0x544,
	HW_SIZE = 0x548,
	GAMMA_POINTS = 131,
	LOW_POINTS = 16,
	LOW_FIRST = -27,
};

struct mode7_in {
	float gamma, dst_max, dst_min, master_max;
	uint8_t color_space;
	int32_t target_prim;
};

static void put16(uint8_t *hw, int off, int v)
{
	uint16_t u = (uint16_t)v;
	memcpy(hw + off, &u, 2);
}

/* the display gamma's curve, its low points, and the range's inverse the engine scales by */
static int gamma_section(float gamma, float range, uint8_t *hw)
{
	float inv = 1.0f / gamma;
	put16(hw, HW_GAMMA, (int)((double)(powf(0.0f, inv) * K_GAMMA_SCALE) + 0.5));
	uint16_t x = 0;
	for (int k = 0; k < GAMMA_POINTS - 1; k++) {
		x = (uint16_t)(x + (1 << gamma_step_log2[k]));
		put16(hw, HW_GAMMA + 2 * (k + 1),
		      (int)((double)(powf((float)x, inv) * K_GAMMA_SCALE) + 0.5));
	}
	float range_g = powf(range, gamma);
	for (int k = 0; k < LOW_POINTS; k++) {
		double e = exp2((double)(inv * (float)(LOW_FIRST + k)));
		put16(hw, HW_GAMMA_LOW + 2 * k, (int)(uint64_t)fma(KD_LOW_SCALE, e, 0.5));
	}
	double e11 = exp2((double)(-11.0f / gamma));
	put16(hw, HW_GAMMA_LOW11, (int)fma(e11, KD_LOW_SCALE, 0.5));
	return (int)((double)(K_GAMMA_SCALE / powf(range_g, inv)) + 0.5);
}

/* GenerateHardWareParams_Mode7: HDR10 to SDR, into the hardware-params block */
void mode7(const struct mode7_in *in, uint8_t *hw, struct hdr10_curve *c)
{
	hdr10_curve(in->master_max, in->dst_max, in->dst_min, c);
	memcpy(hw + HW_TONE, c->tone, sizeof(c->tone));
	memcpy(hw + HW_SAT, c->sat, sizeof(c->sat));

	float inv = 1.0f / in->gamma;
	float range = powf(in->dst_max * K_NITS_TO_PQ, inv) - powf(in->dst_min * K_NITS_TO_PQ, inv);
	int range_inv = gamma_section(in->gamma, range, hw);

	int unit = (in->color_space == 1 && in->target_prim == 0) ||
		   (in->color_space == 9 && in->target_prim == 1);
	for (int i = 0; i < 9; i++)
		put16(hw, HW_MATRIX + 2 * i, unit ? (i % 4 ? 0 : 0x400) : bt2020_to_bt709[i]);
	hw[HW_FLAG_540] = 1;
	put16(hw, HW_RANGE_INV, range_inv);
	hw[HW_FLAG_542] = 0;
	hw[HW_FLAG_52C] = 1;
	hw[HW_FLAG_541] = 1; /* Mode7 sets this[0x2224] first */
}

#include "tables.h"

#define K_SCALE_IN  bits(0x3ca64c30) /* 0.0203 */
#define K_SCALE_OUT bits(0x447f0000) /* 1020 */

enum {
	S2H_CHANGE_IDX = 0x00,
	S2H_START_IDX = 0x16,
	S2H_DIFF_SHIFT = 0x2c,
	S2H_MATRIX = 0x13e,
	S2H_SCALE = 0x150,
	S2H_ZERO_152 = 0x152,
	S2H_CONST_154 = 0x154,
	S2H_SMGAIN = 0x156,
	S2H_FLAG_256 = 0x256,
	S2H_SIZE = 0x258,
	SMGAIN_POINTS = 128,
	S2H_CONST = 4913,
	COLOR_BT2020 = 3,
};

struct sdr2hdr10_in {
	float sm_ratio, scale;
	int32_t dst_space, src_space;
};

#define K_HLG_SCALE_IN	bits(0x3e4fdf3b) /* 0.203 */
#define K_HLG_SCALE_OUT bits(0x44547fff) /* 850 */
enum { S2H_HLG_R_FIX = -171, S2H_HLG_T_FIX = 4094 };

/* the inverse gamma, gamut and gain an SDR plane takes beside HDR, either target */
static void sdr_beside_hdr(const struct sdr2hdr10_in *in, uint8_t *s2h, int hlg)
{
	const uint8_t *matrix = s2h_matrix_default;
	if (in->src_space == COLOR_BT2020) {
		if (in->dst_space == 0)
			matrix = s2h_matrix_0_3;
		else if (in->dst_space == 1)
			matrix = s2h_matrix_1_3;
		else if (in->dst_space == 2)
			matrix = s2h_matrix_2_3;
	}
	memcpy(s2h + S2H_CHANGE_IDX, inv1886_change_idx_709, sizeof(inv1886_change_idx_709));
	memcpy(s2h + S2H_START_IDX, inv1886_start_idx_709, sizeof(inv1886_start_idx_709));
	memcpy(s2h + S2H_DIFF_SHIFT, inv1886_diff_shift_709, sizeof(inv1886_diff_shift_709));
	memcpy(s2h + S2H_MATRIX, matrix, sizeof(s2h_matrix_default));
	int gain = (int)((double)(in->sm_ratio * K_SAT_SCALE) + 0.5);
	for (int i = 0; i < SMGAIN_POINTS; i++)
		put16(s2h, S2H_SMGAIN + 2 * i, gain);
	float lg = hlg ? log10f(in->scale * K_HLG_SCALE_IN) * K_HLG_SCALE_OUT
		       : log10f(in->scale * K_SCALE_IN) * K_SCALE_OUT;
	put16(s2h, S2H_SCALE, -(int)((double)lg + (lg > 0.0f ? 0.5 : -0.5)));
	put16(s2h, S2H_ZERO_152, hlg ? S2H_HLG_R_FIX : 0);
	put16(s2h, S2H_CONST_154, hlg ? S2H_HLG_T_FIX : S2H_CONST);
	s2h[S2H_FLAG_256] = (uint8_t)hlg;
}

/* GenerateHardWareParams_Sdr2Hdr10: SDR planes beside HDR10 */
void sdr2hdr10(const struct sdr2hdr10_in *in, uint8_t *s2h)
{
	sdr_beside_hdr(in, s2h, 0);
}

/* GenerateHardWareParams_Sdr2Hlg: SDR planes beside HLG */
void sdr2hlg(const struct sdr2hdr10_in *in, uint8_t *s2h)
{
	sdr_beside_hdr(in, s2h, 1);
}

/* g_sw_gamma_inv_idx_bits: each inverse-gamma point's step, as a power of two */
static const uint8_t inv_gamma_step_log2[162] = {
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
    1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
    2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3,
    3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4,
    4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4,
    4, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7};

/* BT.2020 to BT.709 in Q13, row-major */
static const int16_t bt2020_to_bt709_q13[9] = {13603, -4814, -597, -1020, 9280,
					       -68,   -149,  -824, 9165};

enum {
	HW5_GAMUT = 0x554,
	HW5_MATRIX = 0x556,
	HW5_TONE = 0x56a,
	HW5_SAT = 0x76c,
	HW5_GAMMA = 0x96e,
	HW5_GAMMA_LOW = 0xab2,
	HLG_POINTS = 256,
	HW5_TONE_LAST = 5224,
	HW5_GAMMA_POINTS = 163,
	HW5_LOW_POINTS = 13,
	Q13_ONE = 0x2000,
	HW_BLOCK = 0xad4, /* path 5 reads 17 low points */
};

/* GenerateHardWareParams_Mode5: HLG to SDR, its inverse OETF a fitted curve in three pieces */
void mode5(float gamma, uint8_t color_space, int32_t target_prim, uint8_t *hw)
{
	const float step = bits(0x3b802008), lo = bits(0x3f0652bd), hi = bits(0x3f4075f7);
	for (int i = 0; i < HLG_POINTS; i++) {
		float f = (float)i;
		float t2 = f * bits(0x3c002008);
		float x = f * step;
		float gain_exp = f * bits(0xbc4d9a67);
		float a = x + bits(0xbf0652bd), b = x + bits(0xbf4077e4);
		float b2 = b * b;
		float q = a * (a * (bits(0x3fdd8a78) - t2));
		float cubic = b2 * (a * bits(0x419b1356));
		cubic = fmaf(bits(0x4259e61e), q, cubic);
		cubic = fmaf(bits(0x42331f73), (t2 + bits(0xbf528054)) * b2, cubic);
		float below = x <= lo ? 1.0f : 0.0f, above = x > hi ? 1.0f : 0.0f;
		float between = (x > lo && x <= hi) ? 1.0f : 0.0f;
		float v =
		    fmaf(between, cubic, fmaf(bits(0x3f2366b0), above, below * x)) * K_TONE_SCALE;
		put16(hw, HW5_TONE + 2 * i, (int)(uint64_t)((double)v + 0.5));
		uint64_t g = (uint64_t)fma(-pow(10.0, (double)gain_exp), 1024.0, 1024.5);
		put16(hw, HW5_SAT + 2 * i, (int)(g < SAT_MAX ? g : SAT_MAX));
	}
	put16(hw, HW5_TONE + 2 * HLG_POINTS, HW5_TONE_LAST);
	put16(hw, HW5_SAT + 2 * HLG_POINTS, SAT_MAX);

	float inv = 1.0f / gamma;
	put16(hw, HW5_GAMMA, (int)((double)(powf(0.0f, inv) * K_GAMMA_SCALE) + 0.5));
	uint16_t acc = 0;
	for (int k = 0; k < HW5_GAMMA_POINTS - 1; k++) {
		acc = (uint16_t)(acc + (1 << inv_gamma_step_log2[k]));
		put16(hw, HW5_GAMMA + 2 * (k + 1),
		      (int)((double)(powf((float)acc, inv) * K_GAMMA_SCALE) + 0.5));
	}
	/* the low points overwrite the curve's last entry, as the library writes them */
	for (int k = 0; k < HW5_LOW_POINTS; k++)
		put16(hw, HW5_GAMMA_LOW + 2 * k,
		      (int)((double)(exp2f((float)k / gamma) * K_GAMMA_SCALE) + 0.5));

	int unit = (color_space == 1 && target_prim == 0) || (color_space == 9 && target_prim == 1);
	for (int i = 0; i < 9; i++)
		put16(hw, HW5_MATRIX + 2 * i,
		      unit ? (i % 4 ? 0 : Q13_ONE) : bt2020_to_bt709_q13[i]);
	put16(hw, 0x548, 205);
	put16(hw, 0x54a, 0x3fc);
	put16(hw, 0x54c, 1229);
	put16(hw, 0x54e, 0x3fc);
	put16(hw, 0x550, 2595);
	put16(hw, 0x552, 3060);
	put16(hw, 0x568, 465);
	hw[HW5_GAMUT] = 1;
}

/* rk_hdr_reg_t: type, size, then the vendor kernel's struct hdrvivid_regs, by byte offset */
enum {
	REG_SDR2HDR_CTRL = 0x08,
	REG_SDR_CFG0 = 0x0c,
	REG_SDR_CFG1 = 0x10,
	REG_SDR_CSC = 0x14,
	REG_HDRVIVID_CTRL = 0x28,
	REG_PQ_GAMMA = 0x2c,
	REG_HLG_RFIX = 0x30,
	REG_HLG_MAXLUMA = 0x34,
	REG_HLG_LIN2NON = 0x38,
	REG_HDR_CSC = 0x3c,
	REG_TONE_SCA = 0x50,
	REG_GAMMA_CURVE = 0x454,
	REG_GAMMA_MDF = 0x598,
	REG_INVGAMMA = 0x5bc,
	REG_INVGAMMA_START = 0x6d0,
	REG_INVGAMMA_CHANGE = 0x6e8,
	REG_SMGAIN = 0x700,
	REG_HDR_MODE = 0x800,
	REG_AXI_TONE = 0x804,
	REG_AXI_SAT = 0xa14,
	REG_SIZE = RKHDRVIVID_IMAGE_SIZE,
};

static uint16_t get16(const uint8_t *p, int off)
{
	uint16_t v;
	memcpy(&v, p + off, 2);
	return v;
}
static uint32_t *word(uint8_t *regs, int off)
{
	return (uint32_t *)(regs + off);
}

static void field(uint8_t *regs, int off, int shift, int width, uint32_t v)
{
	uint32_t mask = (width == 32 ? 0xffffffffu : ((1u << width) - 1)) << shift;
	*word(regs, off) = (*word(regs, off) & ~mask) | ((v << shift) & mask);
}

/* u16 pairs from src into words at dst, each masked; an odd count's last stands alone */
static void pairs(uint8_t *regs, int dst, const uint8_t *src, int entries, uint32_t mask)
{
	for (int j = 0; j < entries / 2; j++)
		*word(regs, dst + 4 * j) =
		    (get16(src, 4 * j) | (uint32_t)get16(src, 4 * j + 2) << 16) & mask;
	if (entries % 2)
		*word(regs, dst + 4 * (entries / 2)) = get16(src, 2 * (entries - 1));
}

struct path_ctrl {
	uint8_t sdr2hdr_en, path_mode;
	uint16_t sdr2hdr_gate_bypass, vivid_en_gate;
	uint8_t vivid_bypass;
};

/* Generate_hdrvivid_reg_data: path 5 reads its own block of the hardware params */
void pack_regs(const struct path_ctrl *pc, const uint8_t *hw, const uint8_t *s2h, uint8_t *regs)
{
	field(regs, REG_SDR2HDR_CTRL, 0, 1, pc->sdr2hdr_en);
	field(regs, REG_SDR2HDR_CTRL, 1, 1, pc->sdr2hdr_gate_bypass & 0xff);
	field(regs, REG_SDR2HDR_CTRL, 2, 1, pc->sdr2hdr_gate_bypass >> 8);
	field(regs, REG_SDR2HDR_CTRL, 3, 1, s2h[S2H_FLAG_256]);
	field(regs, REG_SDR_CFG0, 0, 12, (uint32_t)(int16_t)get16(s2h, S2H_SCALE));
	field(regs, REG_SDR_CFG0, 16, 12, (uint32_t)(int16_t)get16(s2h, S2H_ZERO_152));
	field(regs, REG_SDR_CFG1, 0, 14, (uint32_t)(int16_t)get16(s2h, S2H_CONST_154));
	for (int i = 0; i < 9; i++)
		field(regs, REG_SDR_CSC + 4 * (i / 2), 16 * (i % 2), 14,
		      get16(s2h, S2H_MATRIX + 2 * i));

	uint16_t scale = get16(hw, HW_FLAG_540);
	field(regs, REG_HDRVIVID_CTRL, 9, 1, 1u - (scale >> 8));
	field(regs, REG_HDRVIVID_CTRL, 8, 1, scale & 0xff);
	int hlg = pc->path_mode == 5;
	field(regs, REG_HDRVIVID_CTRL, 6, 1, hw[hlg ? HW5_GAMUT : HW_FLAG_52C]);
	field(regs, REG_HDRVIVID_CTRL, 3, 3, pc->path_mode);
	field(regs, REG_HDRVIVID_CTRL, 2, 1, pc->vivid_bypass);
	field(regs, REG_HDRVIVID_CTRL, 1, 1, pc->vivid_en_gate >> 8);
	field(regs, REG_HDRVIVID_CTRL, 0, 1, pc->vivid_en_gate & 0xff);
	field(regs, REG_PQ_GAMMA, 16, 11, get16(hw, HW_RANGE_INV));
	regs[REG_PQ_GAMMA] = (uint8_t)(int8_t)hw[HW_FLAG_542];
	field(regs, REG_HLG_RFIX, 16, 10, get16(hw, hlg ? 0x54e : 0x54a));
	field(regs, REG_HLG_RFIX, 0, 12, (uint32_t)(int16_t)get16(hw, hlg ? 0x54c : 0x548));
	field(regs, REG_HLG_MAXLUMA, 16, 12, get16(hw, 0x552));
	field(regs, REG_HLG_MAXLUMA, 0, 12, get16(hw, 0x550));
	field(regs, REG_HLG_LIN2NON, 0, 10, get16(hw, 0x568));
	memcpy(regs + REG_HDR_CSC, hw + (hlg ? HW5_MATRIX : HW_MATRIX), 18);

	for (int k = 0; k < TONE_TAB; k++)
		*word(regs, REG_TONE_SCA + 4 * k) =
		    (get16(hw, (hlg ? HW5_TONE : HW_TONE) + 2 * k) |
		     (uint32_t)get16(hw, (hlg ? HW5_SAT : HW_SAT) + 2 * k) << 16) &
		    0x03ff1fffu;
	pairs(regs, REG_GAMMA_CURVE, hw + (hlg ? HW5_GAMMA : HW_GAMMA), 161, 0x3fff3fffu);
	pairs(regs, REG_GAMMA_MDF, hw + (hlg ? HW5_GAMMA_LOW : HW_GAMMA_LOW), 17, 0x7fff7fffu);
	pairs(regs, REG_INVGAMMA, s2h + S2H_DIFF_SHIFT, 137, 0x1fff1fffu);
	pairs(regs, REG_INVGAMMA_START, s2h + S2H_START_IDX, 11, 0x07ff07ffu);
	pairs(regs, REG_INVGAMMA_CHANGE, s2h + S2H_CHANGE_IDX, 11, 0x07ff07ffu);
	pairs(regs, REG_SMGAIN, s2h + S2H_SMGAIN, 128, 0x07ff07ffu);
}

enum {
	MODE_SDR_TO_PQ = 100,
	MODE_SDR_TO_HLG = 101,
	MODE_HLG_TO_PQ = 4,
	MODE_HLG_TO_SDR = 5,
	MODE_BYPASS = 6,
	MODE_HDR10_TO_SDR = 7,
	PATH_HLG_TO_PQ = 4,
	PATH_HLG_TO_SDR = 5,
	PATH_BYPASS = 6,
	PATH_HDR10_TO_SDR = 1,
	HW_HLG_R_FIX = 0x548,
	HW_HLG_SCALEFAC = 0x54a,
	HLG_R_FIX = 205,
	HLG_SCALEFAC = 0x3fc
};

/* run() for modes 4 to 7, as hdr_parser reaches them: the register image from the object's
 * fields; modes 4 and 6 compute no curve, 6 leaving the hardware block as cfg() zeroed it */
void run_static(int mode, int sdr_to_hlg, const struct mode7_in *m7, const struct sdr2hdr10_in *s2,
		uint8_t *regs)
{
	static uint8_t hw[HW_BLOCK], s2h[S2H_SIZE];
	static struct hdr10_curve c;
	memset(hw, 0, sizeof(hw));
	memset(s2h, 0, sizeof(s2h));
	if (mode == MODE_HDR10_TO_SDR)
		mode7(m7, hw, &c);
	if (mode == MODE_HLG_TO_SDR)
		mode5(m7->gamma, m7->color_space, m7->target_prim, hw);
	if (mode == MODE_HLG_TO_PQ) {
		put16(hw, HW_HLG_R_FIX, HLG_R_FIX);
		put16(hw, HW_HLG_SCALEFAC, HLG_SCALEFAC);
	}
	if (sdr_to_hlg)
		sdr2hlg(s2, s2h);
	else
		sdr2hdr10(s2, s2h);
	struct path_ctrl pc = {.sdr2hdr_en = 0,
			       .sdr2hdr_gate_bypass = 0x0001,
			       .vivid_en_gate = 0x0101,
			       .vivid_bypass = 0,
			       .path_mode = mode == MODE_BYPASS	      ? PATH_BYPASS
					    : mode == MODE_HLG_TO_PQ  ? PATH_HLG_TO_PQ
					    : mode == MODE_HLG_TO_SDR ? PATH_HLG_TO_SDR
					    : mode >= MODE_SDR_TO_PQ  ? 0
								      : PATH_HDR10_TO_SDR};
	pack_regs(&pc, hw, s2h, regs);
	regs[REG_HDR_MODE] = (uint8_t)mode;
	int hlg = mode == MODE_HLG_TO_SDR;
	memcpy(regs + REG_AXI_TONE, hw + (hlg ? HW5_TONE : HW_TONE), 0x202);
	memcpy(regs + REG_AXI_SAT, hw + (hlg ? HW5_SAT : HW_SAT), 0x202);
}

#define K_PQ_INV_M2 bits(0x3c4fcdac) /* 1/m2 */
#define K_PQ_NEG_C1 bits(0xbf560000) /* -c1 */
#define K_PQ_INV_M1 bits(0x40c8e06b) /* 1/m1 */
#define K_LUM_W0    bits(0x3e4ccccd) /* 0.2 */
#define K_LUM_W1    bits(0x3f4ccccd) /* 0.8 */
#define K_LUM_W2    bits(0x3ecccccE) /* 0.4 */
#define K_LUM_KNEE  bits(0x3f0212d7) /* 0.5081 */
#define K_HUNDRED   bits(0x42c80000)
#define KD_P_MIN    3.0
#define KD_P_MAX    7.5

/* SMPTE ST 2084 EOTF, PQ to linear, 1 the PQ peak */
static float linear_from_pq(float e)
{
	float em = powf(e, K_PQ_INV_M2);
	return powf(fmaxf(em + K_PQ_NEG_C1, 0.0f) / fmsubf(em, K_PQ_C3, K_PQ_C2), K_PQ_INV_M1);
}

float correct_max_lum(float a, float floor, float c, float d, float e)
{
	float t = fmaf(e, K_LUM_W2, fmaf(d, K_LUM_W1, c * K_LUM_W0));
	float above = t > a ? 1.0f : 0.0f, not_above = t > a ? 0.0f : 1.0f;
	float below = t < K_LUM_KNEE ? 1.0f : 0.0f;
	float mid = t < K_LUM_KNEE ? 0.0f : not_above;
	float r = fmaf(mid, t, fmaf(below, K_LUM_KNEE, above * a));
	return fmaxf(r, floor);
}

/* how far the display's peak is from the metadata's, as the adjusters weigh it */
static float peak_distance(float max_dst, float meta_max)
{
	float d = linear_from_pq(max_dst) - linear_from_pq(meta_max);
	return sqrtf((d >= 0.0f ? d : -d) * K_HUNDRED);
}

int adj_basic_curve1(struct base_func_param *bp)
{
	float range = bp->max_dst - bp->min_dst;
	float a = bp->meta[2] * range / bp->meta_max;
	float b = range * bp->meta[3] / bp->meta_max;
	double p =
	    (double)fmaf(peak_distance(bp->max_dst, bp->meta_max), bp->strength, bp->meta[0]);
	float *o = bp->out;
	o[0] = (float)fmin(fmax(p, KD_P_MIN), KD_P_MAX);
	o[1] = bp->meta[1];
	o[2] = a;
	o[3] = b;
	memcpy(&o[4], &bp->meta[4], 4 * sizeof(float));
	return 0;
}

int adj_basic_curve2(struct base_func_param *bp)
{
	get_basic_curve0(bp);
	float *o = bp->out;
	float w = fminf(fmaxf(peak_distance(bp->max_dst, bp->meta_max) * bp->strength, 0.0f), 1.0f);
	float r = 1.0f - w;
	float p = fmaf(r, bp->meta[0], w * o[0]), m = fmaf(r, bp->meta[1], w * o[1]);
	float n = fmaf(r, bp->meta[4], w * o[4]), k1 = fmaf(r, bp->meta[5], w * o[5]);
	float k2 = fmaf(r, bp->meta[6], w * o[6]), k3 = fmaf(r, bp->meta[7], w * o[7]);
	float ln = powf(bp->max_src, n);
	float shaped = powf(ln * p / fmaf(fnmsubf(k1, p, k2), ln, k3), m);
	float min_dst;
	memcpy(&min_dst, &bp->min_dst, sizeof(float));
	o[0] = p;
	o[1] = m;
	o[2] = (bp->max_dst - min_dst) / shaped;
	o[3] = min_dst;
	o[4] = n;
	o[5] = k1;
	o[6] = k2;
	o[7] = k3;
	return 0;
}

/* adjOneSplineCurve0's threshold on a, by p: 0.99 under 2.5, 0.54 over 7.5, lines between */
static float one_spline_threshold(float p)
{
	if (p < 2.5f)
		return bits(0x3f7d70a4);
	float upper = p < 4.5f ? 0.0f : 1.0f, below = p < 3.5f ? 1.0f : 0.0f;
	float mid = p < 3.5f ? 0.0f : (p < 4.5f ? 1.0f : 0.0f);
	if (p > 7.5f)
		return bits(0x3f0a3d71);
	float line_mid = fmaf(p, bits(0xbdd0e560), bits(0x3f9e3540));
	float line_low = fmaf(p, bits(0xbde353f8), bits(0x3fa23d71));
	float line_high = fmaf(p, bits(0xbda1cac0), bits(0x3f90f5c2));
	return fmaf(line_high, upper, fmaf(line_low, below, line_mid * mid));
}

/* one limit, as the library selects it: raised only toward 1, and 1 once reached */
static float raised(float moved, float old)
{
	float top = fmaxf(moved, old);
	float capped = top >= 1.0f ? 1.0f : old;
	return moved > old && !(top >= 1.0f) ? moved : capped;
}

#define KD_M_LOW  dbits(0x4002cccccccccccd) /* 2.35 */
#define KD_M_HIGH dbits(0x400399999999999a) /* 2.45 */
#define KD_N_LOW  dbits(0x3fee666666666666) /* 0.95 */
#define KD_N_HIGH dbits(0x3ff0cccccccccccd) /* 1.05 */

/* adjOneSplineCurve0: the one spline raised toward the display when the basic curve is a plain one
 */
int adj_one_spline_curve0(struct spline_func_param *sp, uint8_t kind, uint8_t enabled)
{
	float *os = sp->one_spline, *b = sp->basic;
	float lo = os[0], hi = os[1];
	if (kind > 2 || !enabled)
		goto out;
	float p = b[0], threshold = one_spline_threshold(p);
	if (!(b[2] > threshold))
		goto out;
	float m = b[1], n = b[4];
	if ((double)m < KD_M_LOW || (double)m > KD_M_HIGH || (double)n < KD_N_LOW ||
	    (double)n > KD_N_HIGH)
		goto out;
	float ln = powf(sp->max_src, n);
	float y = powf(ln * p / fmaf(ln, fnmsubf(b[5], p, b[6]), b[7]), m) * threshold;
	float t = (sp->max_dst - y) / (sp->max_src - y);
	float new_hi = fmaf(t, 1.0f - hi, hi), new_lo = fmaf(sp->max_src - lo, t, lo);
	hi = raised(new_hi, hi);
	lo = raised(new_lo, lo);
	b[3] = 0.0f;
out:
	os[0] = lo;
	os[1] = hi;
	return 0;
}

enum { BASIC_KIND = 0x20, KINDS_UNCAPPED = 0x4c, KIND_LAST = 6 };

/* a three-spline value past its threshold is held there, unless the curve's kind is 2, 3 or 6 */
static float capped(const float *basic, float y, float threshold)
{
	uint16_t kind;
	memcpy(&kind, (const uint8_t *)basic + BASIC_KIND, sizeof(kind));
	if (y > threshold && !(kind <= KIND_LAST && ((1u << kind) & KINDS_UNCAPPED)))
		return threshold;
	return y;
}

/* getThreeSplineCurve1: the three spline from the metadata's thresholds */
int get_three_spline_curve1(struct spline_func_param *sp)
{
	const float *b = sp->basic, *os = sp->one_spline, *md = sp->meta;
	float p = b[0], m = b[1], a = b[2], off = b[3], n = b[4], k1 = b[5], k2 = b[6], k3 = b[7];
	float lo = os[0], hi = os[1], d1 = md[4], d2 = md[5];
	float y1 = fmaf(hi, lo, os[2]);
	float th2 = d1 + lo, th3 = th2 + d2;
	float ln = powf(th3, n);
	float pln = ln * p;
	float inner = pln / fmaf(ln, fnmsubf(k1, p, k2), k3);
	float y3 = capped(b, fmaf(powf(inner, m), a, off), th3);
	float rise = y3 - y1;
	float y2 = capped(b, fmaf(rise * 0.5f, md[8], rise * d1 / (th3 - lo) + y1), th2);

	float powm1 = powf(inner, m + 1.0f);
	double recip = (double)(1.0f / pln);
	float shape = (float)(recip * (recip * (double)powm1));
	float pown1 = powf(th3, n + -1.0f);
	double dd1 = d1, dd2 = d2, dy1 = y1, dy2 = y2, dd1sq = dd1 * dd1, dd2sq = dd2 * dd2;
	double acc = fma(-3.0 * dd1sq, (double)y3, fma(dy1 * 3.0, dd2sq, dy2 * (3.0 * dd1sq)));
	float coef = m * p * n * a * k3;
	double y_lin = fma(dy2 - dy1, 3.0, dd1 * (-2.0 * (double)hi));
	float d1sq = d1 * d1, d2sq = d2 * d2;
	float slope3 = coef * (pown1 * shape);
	float r = fmaf(slope3, d2, y2 - y3);
	double den = dd2 * (double)(((d2 + d1) * d1) + ((d2 + d1) * d1));
	float hi_term = d2sq * d1 * hi;
	acc = fma(dd2sq * -3.0, dy2, acc);
	float c = (float)(-(acc + ((double)(d1sq * d2 * slope3) + (double)hi_term)) / den);
	float *t = sp->three_spline;
	t[0] = lo;
	t[1] = th2;
	t[2] = th3;
	t[3] = y1;
	float q = fmaf(c + hi, d1, y1 + y1);
	float e3 = (float)((y_lin - (double)(c * d1)) / (double)d1sq);
	float e1 = (float)(fmsubd(dy2, 2.0, (double)q) / (double)(d1sq * d1));
	float r2 = fmaf(d1 * -3.0f * d2sq, e1, fmsubf(e3, d2sq, r));
	t[4] = hi;
	t[5] = e3;
	t[6] = e1;
	t[7] = y2;
	t[8] = c;
	t[9] = (float)fma(dd1 * 3.0, (double)e1, (double)e3);
	t[10] = r2 / (d2 * (d2sq + d2sq));
	return 0;
}

#define KD_SLOPE_SHARE dbits(0x3fb999999999999a)			  /* 0.1 */
static const float end_slope_by_kind[5] = {0.0f, 0.0f, 1.0f, 1.0f, 0.0f}; /* kinds 2 to 6 */
enum { TS2_FIRST = 0x2c / 4, TS2_TOO_LOW = 0x58 };

static uint16_t basic_kind(const float *basic)
{
	uint16_t kind;
	memcpy(&kind, (const uint8_t *)basic + BASIC_KIND, sizeof(kind));
	return kind;
}

/* the basic curve's value and its pL^n, at x */
static float basic_at(const float *b, float kp, float x, float *pln)
{
	float ln = powf(x, b[4]);
	*pln = ln * b[0];
	return *pln / fmaf(ln, kp, b[7]);
}

/* getThreeSplineCurve2: the metadata's second spline segment, after the first */
int get_three_spline_curve2(struct spline_func_param *sp)
{
	const float *md = sp->meta, *b = sp->basic;
	float *ts = sp->three_spline;
	uint16_t mode;
	memcpy(&mode, md, sizeof(mode));
	sp->second_done = 0;
	float a0 = md[3], th2 = md[4] + a0, th3 = th2 + md[5], t = ts[2];
	if (!(th3 >= t)) {
		uint16_t one = 1;
		memcpy((uint8_t *)ts + TS2_TOO_LOW, &one, sizeof(one));
		return 0;
	}
	float p = b[0], m = b[1], a = b[2], off = b[3], n = b[4], k3 = b[7];
	if (a0 < t)
		th2 = (th3 + t) * 0.5f;
	float th1 = fmaxf(a0, t);
	float kp = fnmsubf(b[5], p, b[6]);
	float pln1, pln3;
	float inner1 = basic_at(b, kp, th1, &pln1);
	float y1 = fmaf(powf(inner1, m), a, off);
	float inner3 = basic_at(b, kp, th3, &pln3);
	float y3 = fmaf(powf(inner3, m), a, off);
	uint16_t kind = basic_kind(b);
	int early = mode == 1 || mode == 2;
	if (early && kind != 3) {
		y3 = sp->max_dst;
		if (sp->max_dst > th3 && (kind | 4) != 6) {
			th3 = sp->max_dst;
			th2 = (float)fma((double)(y3 - th1), 0.5, (double)th1);
		}
	}
	if (early && kind == 3)
		y3 = sp->y3_override;

	float d2 = th2 - th1, rise = y3 - y1, span = th3 - th1;
	float y2 = fmaf(rise * 0.5f, md[8], rise * d2 / span + y1);
	if (early)
		y2 = capped(b, y2, th2);

	double recip = (double)(1.0f / pln1);
	float shape1 = (float)(recip * (recip * (double)powf(inner1, m + 1.0f)));
	float coef = m * p * n * a * k3;
	float slope1 = powf(th1, n + -1.0f) * (coef * shape1);
	float end = 0.0f;
	if (y3 == th3 && early) {
		end = 1.0f;
		if (kind >= 2 && kind <= 6)
			end = end_slope_by_kind[kind - 2];
	}
	if (mode == 1) {
		float lin = rise / span;
		float s_a = (float)((double)rise * KD_SLOPE_SHARE / (double)span);
		float s_b = rise / (th3 - th2);
		s_a = fmaf(s_a < slope1 ? 1.0f : 0.0f, slope1, (s_a >= slope1 ? 1.0f : 0.0f) * s_a);
		s_b = fmaf(s_b < slope1 ? 1.0f : 0.0f, slope1, (s_b >= slope1 ? 1.0f : 0.0f) * s_b);
		float w = md[8];
		float neg = fnmsubf(w + 1.0f, lin, w * s_a);
		float pos = fmaf(1.0f - w, lin, w * s_b);
		end =
		    fminf(fmaf(neg, w < 0.0f ? 1.0f : 0.0f, pos * (w >= 0.0f ? 1.0f : 0.0f)), 1.0f);
	}
	float pln3b;
	float inner3b = basic_at(b, kp, th3, &pln3b);
	double recip3 = (double)(1.0f / pln3b);
	float shape3 = (float)(recip3 * (recip3 * (double)powf(inner3b, m + 1.0f)));
	float slope3 = powf(th3, n + -1.0f) * coef * shape3;
	float end_slope = mode == 3 ? slope3 : (mode == 2 ? slope3 - md[1] : end);

	float dd = th3 - th2;
	double dd2 = d2, dy1 = y1, dy2 = y2;
	double d2sq = dd2 * dd2, ddd = dd, ddsq = ddd * ddd;
	ts[TS2_FIRST + 0] = th1;
	ts[TS2_FIRST + 1] = th2;
	ts[TS2_FIRST + 2] = th3;
	ts[TS2_FIRST + 3] = y1;
	double y_lin = fma(dy2 - dy1, 3.0, dd2 * (-2.0 * (double)slope1));
	double acc = fma(ddsq, dy1 * 3.0, dy2 * (3.0 * d2sq));
	float ddsqf = dd * dd;
	double den = ddd * (double)(d2 * span + d2 * span);
	float r = fmaf(end_slope, dd, y2 - y3);
	float d2sqf = d2 * d2;
	acc = fma(d2sq * -3.0, (double)y3, acc);
	acc = fma(ddsq * -3.0, dy2, acc);
	double tail = (double)(d2sqf * (dd * end_slope)) + (double)(ddsqf * d2 * slope1);
	float c = (float)(-(acc + tail) / den);
	float q = fmaf(c + slope1, d2, y1 + y1);
	float e3 = (float)((y_lin - (double)(c * d2)) / (double)d2sqf);
	float e1 = (float)(fmsubd(dy2, 2.0, (double)q) / (double)(d2sqf * d2));
	ts[TS2_FIRST + 4] = slope1;
	ts[TS2_FIRST + 5] = e3;
	ts[TS2_FIRST + 6] = e1;
	ts[TS2_FIRST + 7] = y2;
	ts[TS2_FIRST + 8] = c;
	ts[TS2_FIRST + 9] = (float)fma(dd2 * 3.0, (double)e1, (double)e3);
	ts[TS2_FIRST + 10] =
	    fmaf(d2 * -3.0f * ddsqf, e1, fmsubf(e3, ddsqf, r)) / (dd * (ddsqf + ddsqf));
	sp->second_done = 1;
	return 0;
}

enum { TS_SEG3 = 0x38 / 4, TS_SEG4 = 0x48 / 4, OS_TAIL_SLOPE = 3, OS_TAIL_VALUE = 4 };

static float cubic_at(const float *c, float dx)
{
	return fmaf(fmaf(fmaf(c[3], dx, c[2]), dx, c[1]), dx, c[0]);
}

/* the basic curve at x, as the samplers evaluate it */
static float basic_curve_at(const float *b, float x)
{
	float ln = powf(x, b[4]);
	return fmaf(powf(ln * b[0] / fmaf(ln, fnmsubf(b[5], b[0], b[6]), b[7]), b[1]), b[2], b[3]);
}

/* the curve at x with the second segment: past its end the basic curve, or with a tail a line */
static float tone_map_second(const struct spline_func_param *sp, float x, int tail)
{
	const float *t = sp->three_spline, *os = sp->one_spline;
	float th1b = t[TS2_FIRST], th2b = t[TS2_FIRST + 1], th3b = t[TS2_FIRST + 2];
	if (x <= t[0])
		return fmaf(os[1], x, os[2]);
	if (x <= t[1])
		return cubic_at(t + 3, x - t[0]);
	if (x <= t[2])
		return cubic_at(t + 7, x - t[1]);
	if (x <= th1b)
		return basic_curve_at(sp->basic, x);
	if (x <= th2b)
		return cubic_at(t + TS_SEG3, x - th1b);
	if (x <= th3b)
		return cubic_at(t + TS_SEG4, x - th2b);
	return tail ? fmaf(os[OS_TAIL_SLOPE], x - th3b, os[OS_TAIL_VALUE])
		    : basic_curve_at(sp->basic, x);
}

/* toneCurveMapping: rows of samples through the dynamic metadata's curve */
void tone_curve_mapping(int basic_beyond, struct spline_func_param *sp, const float *in,
			int in_stride, int rows, int cols, int out_stride, float *out)
{
	const float *t = sp->three_spline;
	int tail = sp->second_done && !basic_beyond;
	if (tail) {
		float d = t[TS2_FIRST + 2] - t[TS2_FIRST + 1];
		const float *c = t + TS_SEG4;
		float slope = fmaf(3.0f * (d * d), c[3], fmaf(d + d, c[2], c[1]));
		float value = fmaf(fmaf(c[3], d, c[2]), d * d, fmaf(c[1], d, c[0]));
		sp->one_spline[OS_TAIL_SLOPE] = slope;
		sp->one_spline[OS_TAIL_VALUE] = value;
	}
	for (int r = 0; r < rows; r++)
		for (int k = 0; k < cols; k++) {
			float x = in[r * in_stride + k];
			out[r * out_stride + k] =
			    sp->second_done ? tone_map_second(sp, x, tail) : tone_map(sp, x);
		}
}

/* getOneSplineCurve1: the one spline as the metadata gives it */
int get_one_spline_curve1(struct spline_func_param *sp)
{
	sp->one_spline[0] = sp->meta[3];
	sp->one_spline[1] = sp->meta[1];
	sp->one_spline[2] = sp->meta[2];
	return 0;
}

/* Generate_ToneCurve_LUT: the curve sampled at i/1023, through mode 7's sampler or the dynamic one
 */
void generate_tone_curve_lut(int mode, int basic_beyond, struct spline_func_param *sp,
			     float table[GRID])
{
	static float grid[GRID];
	for (int i = 0; i < GRID; i++)
		grid[i] = (float)i * K_GRID_STEP;
	if (mode == MODE_HDR10_TO_SDR)
		for (int i = 0; i < GRID; i++)
			table[i] = tone_map(sp, grid[i]);
	else
		tone_curve_mapping(basic_beyond, sp, grid, GRID, 1, GRID, GRID, table);
}

/* the object Generate_pq_curve works on, by byte offset */
enum {
	OB_MASTER = 0x28,
	OB_AVG = 0x3c,
	OB_STAT40 = 0x40,
	OB_STAT44 = 0x44,
	OB_TM_MODE = 0x48,
	OB_TM_NUM = 0x4a,
	OB_GROUP = 0x4c,
	OB_GROUP_SIZE = 0x80,
	OB_SAT_CTRL = 0x14c,
	OB_SAT_GAMMA = 0x150,
	OB_SAT_GAIN = 0x154,
	OB_SAT_EXP = 0x172,
	OB_TABLE = 0x310,
	OB_MODE = 0x20a0,
	OB_DST_MIN = 0x20a8,
	OB_DST_MAX = 0x20ac,
	OB_BASIC = 0x20d8,
	OB_BP = 0x2100,
	OB_ONE = 0x2148,
	OB_THREE = 0x215c,
	OB_SP = 0x21b8,
	OB_BASIC_BEYOND = 0x21f1,
	OB_SAT_KIND = 0x21f8,
	OB_SAT_GAMMA_USED = 0x21fc,
	OB_SAT_GAIN_USED = 0x2200,
	OB_SAT_EXP_USED = 0x2204,
	OB_SAT_X = 0x2208,
	OB_SAT_SRC = 0x220c,
	OB_SAT_Y = 0x2210,
	OB_SAT_SLOPE = 0x2214,
	OB_SAT_POW = 0x2218,
	OB_SAT_RATIO = 0x221c,
	OB_SAT_TOP = 0x2220,
	OB_SAT_ON = 0x2224,
	/* within a group */
	GR_CODE = 0x00,
	GR_MAX = 0x04,
	GR_BASE = 0x08,
	GR_CURVE = 0x0c,
	GR_KIND = 0x2c,
	GR_STRENGTH = 0x30,
	GR_SPLINE_ON = 0x34,
	GR_SPLINE_NUM = 0x36,
	GR_SPLINES = 0x38,
	SPLINE_ENTRY = 0x24,
	SPLINE_ENTRIES = 2,
	TARGET_CODE = 0x820,
	PQ_CODE_SCALE = 4095,
};

static float obf(const uint8_t *o, int off)
{
	float f;
	memcpy(&f, o + off, 4);
	return f;
}
static void obf_put(uint8_t *o, int off, float f)
{
	memcpy(o + off, &f, 4);
}
static uint16_t ob16(const uint8_t *o, int off)
{
	return get16(o, off);
}

/* the group whose target matches the display's code, as the library chooses it: index, or -1 */
static int matched_group(const uint8_t *o, int code, int *fallback)
{
	int display = code == TARGET_CODE;
	int g0 = ob16(o, OB_GROUP + GR_CODE) == TARGET_CODE;
	int g1 = ob16(o, OB_GROUP + OB_GROUP_SIZE + GR_CODE) == TARGET_CODE;
	int g0_on = o[OB_GROUP + GR_SPLINE_ON] != 0,
	    g1_on = o[OB_GROUP + OB_GROUP_SIZE + GR_SPLINE_ON] != 0;
	if (g0 == display && g0_on) {
		*fallback = 0;
		return 0;
	}
	int chosen = (g1 == display && g1_on) ? 1 : -1;
	*fallback = display == g0 ? 0 : (display == g1 ? 1 : -1);
	return chosen;
}

/* Generate_pq_curve: dynamic metadata's tone and saturation tables, run() having zeroed the mode */
void generate_pq_curve(uint8_t *o, uint16_t *tone, uint16_t *sat)
{
	struct base_func_param *bp = (struct base_func_param *)(o + OB_BP);
	struct spline_func_param *sp = (struct spline_func_param *)(o + OB_SP);
	float master = pq_from_nits(obf(o, OB_MASTER));
	float max_dst = pq_from_nits(obf(o, OB_DST_MAX));
	float min_dst = pq_from_nits(obf(o, OB_DST_MIN));
	float avg = obf(o, OB_AVG);
	float t =
	    fmaf(obf(o, OB_STAT40), K_LUM_W2, fmaf(avg, K_LUM_W1, obf(o, OB_STAT44) * K_LUM_W0));
	float above = t > master ? 1.0f : 0.0f, not_above = t > master ? 0.0f : 1.0f;
	float mid = t < K_LUM_KNEE ? 0.0f : not_above, below = t < K_LUM_KNEE ? 1.0f : 0.0f;
	float src = fmaxf(fmaf(mid, t, fmaf(above, master, below * K_LUM_KNEE)), max_dst);
	uint16_t tm_mode = ob16(o, OB_TM_MODE), tm_num = ob16(o, OB_TM_NUM);
	if (tm_num == 0) {
		memset(o + OB_GROUP + GR_MAX, 0, 4);
		put16(o, OB_GROUP + GR_BASE, 0);
		put16(o, OB_GROUP + GR_SPLINE_ON, 0);
	}
	if (tm_num < 2) {
		memset(o + OB_GROUP + OB_GROUP_SIZE + GR_MAX, 0, 4);
		put16(o, OB_GROUP + OB_GROUP_SIZE + GR_BASE, 0);
		put16(o, OB_GROUP + OB_GROUP_SIZE + GR_SPLINE_ON, 0);
	}
	int code = (int)(max_dst * bits(0x457ff000));
	bp->out = (float *)(o + OB_BASIC);
	int mode = *(int32_t *)(o + OB_MODE);
	float meta_max = 0.0f;
	int curve_made = 0;
	for (int k = 0; k < 2; k++) {
		const uint8_t *g = o + OB_GROUP + OB_GROUP_SIZE * k;
		meta_max = obf(g, GR_MAX);
		uint16_t base = ob16(g, GR_BASE);
		int display = code == TARGET_CODE,
		    group = (int)(meta_max * bits(0x457ff000)) != TARGET_CODE;
		int usable = tm_mode && base && !(display && group) && (display || group);
		if (!usable) {
			bp->mode = mode, bp->max_dst = max_dst, bp->min_dst = min_dst,
			bp->max_src = src, bp->avg = avg;
			get_basic_curve0(bp);
			curve_made = 1;
			continue;
		}
		if (tm_mode != 1 && base != 1)
			continue;
		bp->mode = mode, bp->max_dst = max_dst, bp->min_dst = min_dst, bp->max_src = src,
		bp->avg = avg;
		bp->meta_max = meta_max;
		memcpy(bp->meta, g + GR_CURVE, sizeof(bp->meta));
		bp->strength = obf(g, GR_STRENGTH);
		uint16_t kind = ob16(g, GR_KIND);
		float target_nits = linear_from_pq(meta_max) * bits(0x461c4000);
		if (kind == 3 || target_nits == obf(o, OB_DST_MAX)) {
			memcpy(bp->out, bp->meta, sizeof(bp->meta));
			curve_made = 1;
			break;
		}
		if (kind <= 6 && ((1u << kind) & 0x55)) {
			adj_basic_curve1(bp);
			curve_made = 1;
			break;
		}
		if (kind <= 6 && ((1u << kind) & 0x22)) {
			adj_basic_curve2(bp);
			curve_made = 1;
			break;
		}
	}
	/* the library leaves the curve unmade for Delta mode 7, and uses what its stack held: the
	 * default */
	if (!curve_made) {
		bp->mode = mode, bp->max_dst = max_dst, bp->min_dst = min_dst, bp->max_src = src,
		bp->avg = avg;
		get_basic_curve0(bp);
	}

	int fallback;
	int chosen = matched_group(o, code, &fallback);
	static uint8_t entries[SPLINE_ENTRIES * SPLINE_ENTRY];
	int splines = chosen >= 0, all_moded = 1;
	if (splines) {
		const uint8_t *g = o + OB_GROUP + OB_GROUP_SIZE * chosen;
		memcpy(entries, g + GR_SPLINES, sizeof(entries));
		int num = g[GR_SPLINE_NUM], any_zero = 0;
		for (int j = 0; j < num; j++)
			if (ob16(entries, SPLINE_ENTRY * j) == 0)
				any_zero = 1;
		all_moded = !any_zero;
	}
	sp->basic = (float *)(o + OB_BASIC);
	sp->one_spline = (float *)(o + OB_ONE);
	sp->three_spline = (float *)(o + OB_THREE);
	sp->second_done = 0;
	sp->mode = mode, sp->max_dst = max_dst, sp->min_dst = min_dst, sp->max_src = src,
	sp->avg = avg;
	sp->y3_override = meta_max;
	if (!splines || all_moded) {
		int pick = splines ? chosen : fallback;
		uint8_t enabled = 0, kind = 0;
		if (pick >= 0) {
			const uint8_t *g = o + OB_GROUP + OB_GROUP_SIZE * pick;
			enabled = g[GR_BASE];
			kind = g[GR_KIND];
		}
		get_one_spline_curve0(sp);
		adj_one_spline_curve0(sp, kind, enabled);
		get_three_spline_curve0(sp);
	}
	o[OB_BASIC_BEYOND] = 0;
	if (splines) {
		const uint8_t *g = o + OB_GROUP + OB_GROUP_SIZE * chosen;
		memcpy(entries, g + GR_SPLINES, sizeof(entries));
		put16((uint8_t *)sp->basic, BASIC_KIND, ob16(g, GR_KIND));
		put16((uint8_t *)sp->basic, BASIC_KIND + 2, ob16(g, GR_BASE));
		int num = g[GR_SPLINE_NUM];
		for (int j = 0; j < num; j++) {
			uint8_t *e = entries + SPLINE_ENTRY * j;
			uint8_t emode = e[0];
			sp->meta = (float *)e;
			if (emode >= 1 && emode <= 3) {
				put16((uint8_t *)sp->three_spline, TS2_TOO_LOW, num);
				get_three_spline_curve2(sp);
				int beyond = sp->second_done && emode == 3;
				if (beyond)
					o[OB_BASIC_BEYOND] = 1;
				if (ob16((uint8_t *)sp->three_spline, TS2_TOO_LOW) == 1) {
					put16((uint8_t *)sp->three_spline, TS2_TOO_LOW, 2);
					put16(entries, SPLINE_ENTRY, ob16(entries, 0));
					if (beyond)
						o[OB_BASIC_BEYOND] = 1;
					break;
				}
			} else if (emode == 0) {
				sp->one_spline[0] = obf(e, 0xc);
				sp->one_spline[1] = obf(e, 0x4);
				sp->one_spline[2] = obf(e, 0x8);
				uint8_t *b = (uint8_t *)sp->basic;
				adj_one_spline_curve0(sp, b[BASIC_KIND], b[BASIC_KIND + 2]);
				get_three_spline_curve1(sp);
			}
		}
	}

	float *table = (float *)(o + OB_TABLE);
	generate_tone_curve_lut(mode, o[OB_BASIC_BEYOND], sp, table);

	uint32_t sat_ctrl;
	memcpy(&sat_ctrl, o + OB_SAT_CTRL, 4);
	o[OB_SAT_ON] = (uint8_t)sat_ctrl;
	if (sat_ctrl & 0xff) {
		o[OB_SAT_KIND] = (uint8_t)(sat_ctrl >> 16);
		memcpy(o + OB_SAT_GAMMA_USED, o + OB_SAT_GAMMA, 4);
		memcpy(o + OB_SAT_GAIN_USED, o + OB_SAT_GAIN, 4);
		put16(o, OB_SAT_EXP_USED, ob16(o, OB_SAT_EXP));
		obf_put(o, OB_SAT_X, max_dst);
		obf_put(o, OB_SAT_SRC, master); /* the mastering peak, before its correction */
		tone_curve_mapping(o[OB_BASIC_BEYOND], sp, (float *)(o + OB_SAT_X), 1, 1, 1, 1,
				   (float *)(o + OB_SAT_Y));
		obf_put(o, OB_SAT_SLOPE, bits(0x3ecccccd));
		put16(o, OB_SAT_POW, 1 << (ob16(o, OB_SAT_EXP_USED) & 3));
		float x = obf(o, OB_SAT_X), sx = obf(o, OB_SAT_SRC);
		obf_put(o, OB_SAT_RATIO, x / sx);
		float r = powf(obf(o, OB_SAT_Y) / x, obf(o, OB_SAT_GAMMA_USED));
		double top = (double)fminf(r, 1.0f) < 0.8 ? 0.8 : (r >= 1.0f ? 1.0 : (double)r);
		obf_put(o, OB_SAT_TOP, (float)top);
	}
	float gamma = obf(o, OB_SAT_GAMMA_USED);
	float knee = obf(o, OB_SAT_SRC) * obf(o, OB_SAT_RATIO);
	float at_zero = (float)pow(0.0, (double)gamma);
	int linear = o[OB_SAT_KIND] < 2;
	float past =
	    linear ? 0.0f
		   : fmsubf(obf(o, OB_SAT_SLOPE), obf(o, OB_SAT_GAIN_USED), obf(o, OB_SAT_TOP));
	for (int k = 0; k < TONE_TAB; k++) {
		int idx = 4 * k < SAT_MAX ? 4 * k : SAT_MAX;
		int v = (int)((double)(table[idx] * K_TONE_SCALE) + 0.5);
		tone[k] = (uint16_t)((unsigned)v < 0x1fff
					 ? v
					 : 0x1fff); /* unsigned, as the library compares */
	}
	for (int k = 0; k < TONE_TAB; k++) {
		int idx = 4 * k < SAT_MAX ? 4 * k : SAT_MAX;
		float x = (float)idx * K_GRID_STEP, r;
		if (x <= obf(o, OB_SAT_X) || linear) {
			r = at_zero;
			if (x > 0.0f)
				r = powf(table[idx] / x, gamma);
			if (mode == MODE_HDR10_TO_SDR)
				r = fmaxf(fminf(r * K_SAT_STRENGTH, 1.0f), 0.0f);
			else
				r = (float)fmax((double)fminf(r, 1.0f), 0.8);
		} else if (x >= obf(o, OB_SAT_SRC)) {
			r = past;
		} else {
			float f = (float)pow((double)((x - knee) / (obf(o, OB_SAT_SRC) - knee)),
					     (double)ob16(o, OB_SAT_POW));
			r = fmaxf(fminf(fmsubf(obf(o, OB_SAT_GAIN_USED) * f, obf(o, OB_SAT_SLOPE),
					       obf(o, OB_SAT_TOP)),
					1.0f),
				  0.0f);
		}
		int v = (int)((double)fmsubf(r, K_SAT_SCALE, K_SAT_SCALE) + 0.5);
		sat[k] = (uint16_t)((unsigned)v < SAT_MAX ? v : SAT_MAX);
	}
}

/* modes 0 to 3, HDR Vivid: what run() and Mode1/Mode3 do on the object, by byte offset */
enum {
	OB_SDR2HDR_EN = 0x1318,
	OB_PATH = 0x1328,
	OB_HW = 0x1338,
	OB_S2H = 0x1e20,
	OB_CTRL = 0x2080,
	OB_GAMMA = 0x209c,
	OB_SDR_TO_HLG = 0x2098,
	OB_SM = 0x20d0,
	OB_SCALE = 0x20d4,
	OB_DST_SPACE = 0x2228,
	OB_SRC_SPACE = 0x222c,
	MODE_PQ_TO_SDR = 1,
	MODE_HLG_TO_PQ_DYN = 2,
	MODE_HLG_TO_SDR_DYN = 3,
	OB_RESET_FROM = 0x21f8,
	OB_RESET_TO = 0x2228,
};

static const uint16_t hlg_low_points[16] = {53,	 73,  99,   136,  187,	256,  350,  480,
					    658, 902, 1236, 1694, 2321, 3180, 4358, 5972};
enum { HLG_LOW11 = 0x1ff8 };

/* each dynamic mode's start: the saturation state cleared, 0.2 its gamma */
static void dynamic_start(uint8_t *o)
{
	memset(o + OB_RESET_FROM, 0, OB_RESET_TO - OB_RESET_FROM);
	o[OB_SAT_ON] = 1;
	obf_put(o, OB_SAT_GAMMA_USED, bits(0x3e4ccccd));
}

/* the curves under a mode Generate_pq_curve is to see in place of the object's own */
static void pq_curve_as(uint8_t *o, int32_t as, uint8_t *hw)
{
	int32_t mode = *(int32_t *)(o + OB_MODE);
	*(int32_t *)(o + OB_MODE) = as;
	generate_pq_curve(o, (uint16_t *)(hw + HW_TONE), (uint16_t *)(hw + HW_SAT));
	*(int32_t *)(o + OB_MODE) = mode;
}

static void dynamic_to_sdr_flags(const uint8_t *o, uint8_t *hw, int range_inv)
{
	for (int i = 0; i < 9; i++)
		put16(hw, HW_MATRIX + 2 * i, bt2020_to_bt709[i]);
	hw[HW_FLAG_540] = 0;
	put16(hw, HW_RANGE_INV, range_inv);
	hw[HW_FLAG_542] = 0;
	hw[HW_FLAG_52C] = 1;
	hw[HW_FLAG_541] = o[OB_SAT_ON];
}

/* GenerateHardWareParams_Mode1: PQ HDR Vivid to SDR */
void mode1(uint8_t *o, uint8_t *hw)
{
	dynamic_start(o);
	generate_pq_curve(o, (uint16_t *)(hw + HW_TONE), (uint16_t *)(hw + HW_SAT));
	float gamma = obf(o, OB_GAMMA), inv = 1.0f / gamma;
	float range = powf(obf(o, OB_DST_MAX) * K_NITS_TO_PQ, inv) - powf(0.0f, inv);
	dynamic_to_sdr_flags(o, hw, gamma_section(gamma, range, hw));
}

/* GenerateHardWareParams_Mode3: HLG HDR Vivid to SDR, its gamma 2.2 */
void mode3(uint8_t *o, uint8_t *hw)
{
	const float inv = bits(0x3ee8ba2e), gamma = bits(0x400ccccd);
	put16(hw, HW_HLG_R_FIX, HLG_R_FIX);
	put16(hw, HW_HLG_SCALEFAC, HLG_SCALEFAC);
	dynamic_start(o);
	pq_curve_as(o, MODE_PQ_TO_SDR, hw);
	float range = powf(obf(o, OB_DST_MAX) * K_NITS_TO_PQ, inv);
	put16(hw, HW_GAMMA, 0);
	uint16_t x = 0;
	for (int k = 0; k < GAMMA_POINTS - 1; k++) {
		x = (uint16_t)(x + (1 << gamma_step_log2[k]));
		put16(hw, HW_GAMMA + 2 * (k + 1),
		      (int)((double)(powf((float)x, inv) * K_GAMMA_SCALE) + 0.5));
	}
	float range_g = powf(range, gamma);
	memcpy(hw + HW_GAMMA_LOW, hlg_low_points, sizeof(hlg_low_points));
	put16(hw, HW_GAMMA_LOW11, HLG_LOW11);
	dynamic_to_sdr_flags(o, hw, (int)((double)(K_GAMMA_SCALE / powf(range_g, inv)) + 0.5));
}

/* run() for modes 0 to 3, on the object as cfg() leaves it */
void run_dynamic(uint8_t *o, uint8_t *regs)
{
	static uint8_t hw[HW_BLOCK], s2h[S2H_SIZE];
	memset(hw, 0, sizeof(hw));
	memset(s2h, 0, sizeof(s2h));
	int32_t mode = *(int32_t *)(o + OB_MODE);
	if (mode == MODE_PQ_TO_SDR) {
		mode1(o, hw);
	} else if (mode == MODE_HLG_TO_SDR_DYN) {
		mode3(o, hw);
	} else {
		if (mode == MODE_HLG_TO_PQ_DYN) {
			put16(hw, HW_HLG_R_FIX, HLG_R_FIX);
			put16(hw, HW_HLG_SCALEFAC, HLG_SCALEFAC);
		}
		dynamic_start(o);
		pq_curve_as(o, 0, hw);
		hw[HW_FLAG_540] = 0;
		hw[HW_FLAG_52C] = 0;
		hw[HW_FLAG_541] = o[OB_SAT_ON];
	}
	struct sdr2hdr10_in s2 = {.sm_ratio = obf(o, OB_SM),
				  .scale = obf(o, OB_SCALE),
				  .dst_space = *(int32_t *)(o + OB_DST_SPACE),
				  .src_space = *(int32_t *)(o + OB_SRC_SPACE)};
	if (o[OB_SDR_TO_HLG])
		sdr2hlg(&s2, s2h);
	else
		sdr2hdr10(&s2, s2h);
	struct path_ctrl pc = {.sdr2hdr_en = 0,
			       .sdr2hdr_gate_bypass = 0x0001,
			       .vivid_en_gate = 0x0101,
			       .vivid_bypass = 0,
			       .path_mode = (uint8_t)mode};
	pack_regs(&pc, hw, s2h, regs);
	regs[REG_HDR_MODE] = (uint8_t)mode;
	memcpy(regs + REG_AXI_TONE, hw + HW_TONE, 0x202);
	memcpy(regs + REG_AXI_SAT, hw + HW_SAT, 0x202);
}

/* rk_hdrvivid_updateDynamicParames: CUVA's syntax values (RkDynamicMeta_tag) to the curves' units
 * (rk_hdrvivid_dynamic_meta), by byte offset; 1 where a value is out of the syntax's range */
enum {
	RAW_GROUPS = 0x02,
	RAW_GROUP = 0xa8,
	RAW_STATS = 0x04,
	RAW_TM_ON = 0x0c,
	RAW_TM_NUM = 0x0e,
	RAW_ITEM = 0x10,
	RAW_ITEM_SIZE = 0x44,
	RAW_SPLINE = 0x3a,
	RAW_SPLINE_SIZE = 0x0c,
	RAW_SAT_ON = 0x98,
	RAW_SAT_NUM = 0x9a,
	RAW_SAT_GAIN = 0x9c,
	DYN_GROUP = 0x148,
	DYN_STATS = 0x04,
	DYN_TM_ON = 0x14,
	DYN_TM_NUM = 0x16,
	DYN_ITEM = 0x18,
	DYN_ITEM_SIZE = 0x80,
	DYN_SPLINE = 0x50,
	DYN_SPLINE_SIZE = 0x24,
	DYN_SAT_ON = 0x118,
	DYN_SAT_NUM = 0x11a,
	DYN_SAT_GAIN = 0x11c,
	DYN_SAT_RAW = 0x13c,
	TARGET_MIN_CODE = 0x7c5, /* 80 nits */
};

#define KD_Q4095     dbits(0x3f30010010010010)
#define KD_P	     dbits(0x3f44005001400500) /* 10/16383 */
#define KD_TENTH     dbits(0x3fb999999999999a)
#define KD_A	     dbits(0x3f50040100401004) /* 1/1023 */
#define KD_B	     dbits(0x3f30040100401004) /* 1/4092 */
#define KD_DELTA     dbits(0x3f80204081020408) /* 1/127 */
#define KD_STRENGTH  dbits(0x3f71ab44de7811ac) /* 1.1/255 */
#define KD_STRENGTH0 dbits(0x3f90410410410410) /* 1/63 */
#define KD_OFFSET    dbits(0x3f80101010101010) /* 1/127.5 */
#define KD_SAT	     dbits(0x3f80000000000000) /* 1/128 */

static void putf(uint8_t *p, int off, float f)
{
	memcpy(p + off, &f, 4);
}
static uint32_t get32(const uint8_t *p, int off)
{
	uint32_t v;
	memcpy(&v, p + off, 4);
	return v;
}

int update_dynamic_params(const uint8_t *raw, uint8_t *dyn)
{
	put16(dyn, RAW_GROUPS, get16(raw, RAW_GROUPS));
	for (int g = 0; g < get16(dyn, RAW_GROUPS); g++) {
		const uint8_t *gi = raw + RAW_GROUP * g;
		uint8_t *go = dyn + DYN_GROUP * g;
		for (int k = 0; k < 4; k++)
			putf(go, DYN_STATS + 4 * k,
			     (float)((double)get16(gi, RAW_STATS + 2 * k) * KD_Q4095));
		uint16_t tm_on = get16(gi, RAW_TM_ON);
		put16(go, DYN_TM_ON, tm_on);
		if (tm_on != 1)
			put16(go, DYN_TM_NUM, 0);
		for (int j = 0; tm_on == 1 && j < (put16(go, DYN_TM_NUM, get16(gi, RAW_TM_NUM)),
						   get16(go, DYN_TM_NUM));
		     j++) {
			const uint8_t *ij = gi + RAW_ITEM + RAW_ITEM_SIZE * j;
			uint8_t *oj = go + DYN_ITEM + DYN_ITEM_SIZE * j;
			uint16_t code = get16(ij, 0);
			put16(oj, 0x0, code);
			putf(oj, 0x4, (float)code / (float)get16(ij, 0x2));
			if (code <= TARGET_MIN_CODE)
				return 1;
			uint16_t base_on = get16(ij, 0x4);
			put16(oj, 0x8, base_on);
			if (base_on == 1) {
				putf(oj, 0x0c, (float)((double)get32(ij, 0x08) * KD_P));
				putf(oj, 0x10, (float)((double)get32(ij, 0x0c) * KD_TENTH));
				putf(oj, 0x14, (float)((double)get32(ij, 0x10) * KD_A));
				putf(oj, 0x18, (float)((double)get32(ij, 0x14) * KD_B));
				putf(oj, 0x1c, (float)((double)get32(ij, 0x18) * KD_TENTH));
				static const int k_max[3] = {2, 2, 3};
				for (int k = 0; k < 3; k++) {
					uint16_t kv = get16(ij, 0x1c + 2 * k);
					putf(oj, 0x20 + 4 * k, (float)kv);
					if (kv >= k_max[k])
						return 1;
				}
				uint16_t delta_mode = get16(ij, 0x22);
				put16(oj, 0x2c, delta_mode);
				float delta = (float)((double)get16(ij, 0x24) * KD_DELTA);
				putf(oj, 0x30, (delta_mode | 4) == 6 ? -delta : delta);
			}
			uint16_t spline_on = get16(ij, 0x26);
			put16(oj, 0x34, spline_on);
			if (spline_on != 1) {
				uint32_t one = 1;
				memcpy(oj + 0x36, &one, 4);
				continue;
			}
			put16(oj, 0x36, get16(ij, 0x28));
			for (int t = 0; t < get16(oj, 0x36); t++) {
				const uint8_t *e =
				    gi + RAW_SPLINE + RAW_ITEM_SIZE * j + RAW_SPLINE_SIZE * t;
				uint8_t *o =
				    go + DYN_SPLINE + DYN_ITEM_SIZE * j + DYN_SPLINE_SIZE * t;
				uint16_t mode = get16(e, 0), raw_strength = get16(e, 2);
				put16(o, 0x0, mode);
				double strength;
				if (mode) {
					strength = (double)raw_strength * KD_STRENGTH;
				} else {
					strength = (double)(int)(raw_strength >> 2) * KD_STRENGTH0;
					memset(o + 0x8, 0, 4);
				}
				putf(o, 0x4, (float)strength);
				float th1 = (float)((double)get16(e, 4) * KD_Q4095);
				putf(o, 0xc, th1);
				float d1 = (float)((double)get16(e, 6) * KD_B);
				putf(o, 0x10, d1);
				float th2 = d1 + th1;
				float d2 = (float)((double)get16(e, 8) * KD_B);
				putf(o, 0x14, d2);
				putf(o, 0x18, th2);
				putf(o, 0x1c, th2 + d2);
				putf(o, 0x20, (float)fma((double)get16(e, 10), KD_OFFSET, -1.0));
			}
		}
		uint16_t sat_on = get16(gi, RAW_SAT_ON), sat_num = get16(gi, RAW_SAT_NUM);
		put16(go, DYN_SAT_ON, sat_on);
		put16(go, DYN_SAT_NUM, sat_num);
		if (sat_on == 1 && sat_num == 0)
			return 1;
		for (int t = 0; t < get16(go, DYN_SAT_NUM); t++) {
			uint16_t v = get16(gi, RAW_SAT_GAIN + 2 * t);
			putf(go, DYN_SAT_GAIN + 4 * t, (float)((double)v * KD_SAT));
			put16(go, DYN_SAT_RAW + 2 * t, v);
			if (t == 1)
				putf(go, DYN_SAT_GAIN + 4 * t,
				     (float)((double)(int)(v & 0xfc) * KD_SAT));
		}
	}
	return 0;
}

enum { RAW_START_CODE = 0x00, RAW_CODE_MAX = 0xfff };

/* the syntax into RkDynamicMeta_tag, as ParsingDynamicMeta leaves it */
void raw_from_vivid(const struct vivid_syntax *v, uint8_t *raw)
{
	put16(raw, RAW_START_CODE, v->system_start_code);
	put16(raw, RAW_GROUPS, 1);
	put16(raw, RAW_STATS + 0, v->min_maxrgb);
	put16(raw, RAW_STATS + 2, v->avg_maxrgb);
	put16(raw, RAW_STATS + 4, v->var_maxrgb);
	put16(raw, RAW_STATS + 6, v->max_maxrgb);
	put16(raw, RAW_TM_ON, v->tm_mode);
	if (v->tm_mode) {
		put16(raw, RAW_TM_NUM, v->tm_num);
		for (int i = 0; i < v->tm_num; i++) {
			const struct vivid_tm *t = &v->tm[i];
			uint8_t *it = raw + RAW_ITEM + RAW_ITEM_SIZE * i;
			put16(it, 0x00, t->target_max);
			put16(it, 0x02, RAW_CODE_MAX);
			put16(it, 0x04, t->base_enable);
			if (t->base_enable) {
				uint32_t w[5] = {t->m_p, t->m_m, t->m_a, t->m_b, t->m_n};
				memcpy(it + 0x08, w, sizeof(w));
				put16(it, 0x1c, t->k1);
				put16(it, 0x1e, t->k2);
				put16(it, 0x20, t->k3);
				put16(it, 0x22, t->delta_mode);
				put16(it, 0x24, t->delta);
			}
			put16(it, 0x26, t->spline_enable);
			if (!t->spline_enable) {
				/* one entry, mode 0, as the parser leaves a disabled spline */
				uint8_t *e = raw + RAW_SPLINE + RAW_ITEM_SIZE * i;
				put16(it, 0x28, 1);
				put16(e, 0, 0);
				put16(e, 10, 0);
				continue;
			}
			put16(it, 0x28, t->spline_num);
			for (int j = 0; j < t->spline_num; j++) {
				const struct vivid_spline *p = &t->spline[j];
				uint8_t *e =
				    raw + RAW_SPLINE + RAW_ITEM_SIZE * i + RAW_SPLINE_SIZE * j;
				put16(e, 0, p->th_mode);
				if (p->th_mode == 0 || p->th_mode == 2)
					put16(e, 2, p->th_enable_mb);
				put16(e, 4, p->th_enable);
				put16(e, 6, p->th_delta1);
				put16(e, 8, p->th_delta2);
				put16(e, 10, p->enable_strength);
			}
		}
	}
	put16(raw, RAW_SAT_ON, v->sat_flag);
	if (v->sat_flag) {
		put16(raw, RAW_SAT_NUM, v->sat_num);
		for (int k = 0; k < v->sat_num; k++)
			put16(raw, RAW_SAT_GAIN + 2 * k, v->sat_gain[k]);
	}
}

/* the stages hdr_parser runs before run(), in its own working block (hdr_parser_params) */
enum {
	PP_SIZE = 0xf60,
	PP_STATIC = 0x294,
	PP_USER = 0x2c8,
	PP_TARGET_RAW = 0x2dc,
	PP_HDMI = 0x30c,
	PP_PATH = 0x32c,
	PP_FORMAT = 0x32d,
	PP_DST_MIN = 0x330,
	PP_DST_MAX = 0x334,
	HDMI_EOTF = 0x04,
	HDMI_PRIMARIES = 0x06,
	HDMI_MAX = 0x16,
	HDMI_MIN = 0x18,
	HDMI_REF = 0x1a,
	HDMI_REF_NITS = 0x1c,
	HDMI_CLEARED = 0x1a,
	EOTF_SDR = 0,
	EOTF_PQ = 2,
	EOTF_HLG = 3,
	TRC_PQ_HEVC = 16,
	TRC_HLG_HEVC = 18,
	TRC_PQ_AVS = 12,
	TRC_HLG_AVS = 14,
	PATH_REFUSED = -3,
	STATIC_WORDS = RKHDRVIVID_STATIC_WORDS,
	USER_SIZE = RKHDRVIVID_USER_SIZE,
	TARGET_SIZE = RKHDRVIVID_TARGET_SIZE,
};

/* the display's HDMI metadata; a zero primary takes the EOTF's default */
static int update_target(const uint8_t *t, uint8_t *h)
{
	static const uint16_t bt2020[8] = {34000, 16000, 13250, 34500, 7500, 3000, 15635, 16450};
	static const uint16_t bt709[8] = {32000, 16500, 15000, 30000, 7500, 3000, 15635, 16450};
	uint32_t eotf = get32(t, 0x04);
	memset(h, 0, 4);
	h[HDMI_EOTF] = (uint8_t)eotf;
	h[HDMI_EOTF + 1] = 0;
	for (int k = 0; k < 8; k++)
		put16(h, HDMI_PRIMARIES + 2 * k, (uint16_t)get32(t, 0x08 + 4 * k));
	put16(h, HDMI_MAX, (uint16_t)(int)((float)get32(t, 0x2c) * bits(0x3c23d70a)));
	put16(h, HDMI_MIN, (uint16_t)(int)((float)get32(t, 0x28) * bits(0x42c80000)));
	memset(h + HDMI_CLEARED, 0, 4);
	if (eotf != EOTF_SDR && eotf != EOTF_PQ)
		return -2;
	const uint16_t *def = eotf == EOTF_PQ ? bt2020 : bt709;
	for (int k = 0; k < 8; k++)
		if (!get32(t, 0x08 + 4 * k))
			put16(h, HDMI_PRIMARIES + 2 * k, def[k]);
	put16(h, HDMI_REF,
	      eotf == EOTF_PQ ? (uint16_t)(int)((float)get32(t, 0x2c) * bits(0x3c23d70a)) : 0);
	put16(h, HDMI_REF_NITS, eotf == EOTF_PQ ? 100 : 0);
	return 0;
}

/* MPP's HdrStaticMeta into the library's units */
static void update_static(const uint32_t *m, uint8_t *o)
{
	o[0] = (uint8_t)m[0], o[1] = (uint8_t)m[1], o[2] = (uint8_t)m[2];
	for (int k = 0; k < 8; k++)
		putf(o, 4 + 4 * k, (float)m[3 + k] * bits(0x37a7c5ac));
	putf(o, 0x24, (float)m[11] * K_NITS_TO_PQ);
	putf(o, 0x28, (float)m[12] * K_NITS_TO_PQ);
	memcpy(o + 0x2c, &m[13], 4);
	memcpy(o + 0x30, &m[14], 4);
}

/* the user's settings, each out of range back to its default */
static void check_user(uint8_t *u)
{
	if (u[2] >= 3)
		u[2] = 0;
	float g = obf(u, 4);
	if (g > 4.0f || !(g >= 1.0f))
		putf(u, 4, bits(0x400ccccd));
	for (int off = 8; off <= 0xc; off += 4) {
		float r = obf(u, off);
		if (r > 1.5f || !(r >= 0.5f))
			putf(u, off, 1.0f);
	}
	if (u[0x10] >= 3)
		u[0x10] = 2;
}

/* hdr_parser_pre_processor's table: the path a film's format and transfer take to the display */
static int path_mode(uint32_t fmt_codec, int has_static, int has_dynamic, int dyn_status, int trc,
		     int eotf)
{
	int fmt = fmt_codec & 0xffff, codec = fmt_codec >> 16;
	if (!has_static && !has_dynamic) {
		if (eotf == EOTF_SDR)
			return fmt == 2 ? 5 : fmt == 1 ? 7 : 6;
		if (eotf == EOTF_HLG)
			return 6;
		if (eotf == EOTF_PQ)
			return fmt == 2 ? 4 : 6;
		return 6;
	}
	if (!(dyn_status & 0xffff) && has_dynamic) {
		int pq = codec == 1 ? TRC_PQ_HEVC : TRC_PQ_AVS,
		    hlg = codec == 1 ? TRC_HLG_HEVC : TRC_HLG_AVS;
		if (codec > 1)
			return PATH_REFUSED;
		if (trc == pq && eotf == EOTF_PQ)
			return 0;
		if (trc == pq && eotf == EOTF_SDR)
			return 1;
		if (trc == hlg && eotf == EOTF_PQ)
			return 2;
		if (trc == hlg && eotf == EOTF_SDR)
			return 3;
		return PATH_REFUSED;
	}
	if (codec > 1)
		return 6;
	int pq = codec == 1 ? TRC_PQ_HEVC : TRC_PQ_AVS,
	    hlg = codec == 1 ? TRC_HLG_HEVC : TRC_HLG_AVS;
	if (trc == hlg && eotf == EOTF_PQ)
		return 4;
	if (trc == hlg && eotf == EOTF_SDR)
		return 5;
	if (trc == pq && eotf == EOTF_PQ)
		return 6;
	if (trc == hlg && eotf == EOTF_HLG)
		return 6;
	if (trc == pq && eotf == EOTF_SDR)
		return 7;
	return 6;
}

int rkhdrvivid_regs(const struct rkhdrvivid_input *in, uint8_t regs[RKHDRVIVID_IMAGE_SIZE])
{
	static uint8_t pp[PP_SIZE], raw[0x168];
	static uint8_t obj[0x2240] __attribute__((aligned(16)));
	memset(pp, 0, sizeof(pp));
	uint32_t fmt_codec = 0;
	int has_static = 0, has_dynamic = 0;
	if (in->codec_meta) {
		fmt_codec = in->format | (uint32_t)in->codec << 16;
		has_static = in->static_meta != NULL;
		has_dynamic = in->dynamic != NULL;
	} else {
		fmt_codec = in->dataspace == 3 ? 2 : in->dataspace == 2 ? 1 : 0;
	}
	memcpy(pp + PP_TARGET_RAW, in->target, TARGET_SIZE);
	memcpy(pp + PP_USER, in->user, USER_SIZE);

	uint32_t st[STATIC_WORDS] = {0};
	if (has_static)
		memcpy(st, in->static_meta, sizeof(st));
	update_static(st, pp + PP_STATIC);
	int dyn_status = 0;
	if (has_dynamic) {
		memset(raw, 0, sizeof(raw));
		raw_from_vivid(in->dynamic, raw);
		dyn_status = update_dynamic_params(raw, pp);
	}
	update_target(in->target, pp + PP_HDMI);
	uint8_t user[USER_SIZE];
	memcpy(user, in->user, USER_SIZE);
	check_user(user);
	memcpy(pp + PP_USER, user, 0x10);
	memcpy(pp + PP_USER + 0x10, user + 0x10, 4);
	pp[PP_FORMAT] = (uint8_t)fmt_codec;
	int path = path_mode(fmt_codec, has_static, has_dynamic, dyn_status, pp[PP_STATIC + 2],
			     pp[PP_HDMI + HDMI_EOTF]);
	if (path == PATH_REFUSED) {
		pp[PP_PATH] = 6;
		return PATH_REFUSED;
	}
	pp[PP_PATH] = (uint8_t)path;
	obf_put(pp, PP_DST_MIN, (float)get16(pp, PP_HDMI + HDMI_MIN) * K_NITS_TO_PQ);
	obf_put(pp, PP_DST_MAX, (float)get16(pp, PP_HDMI + HDMI_MAX));
	if (pp[PP_HDMI + HDMI_EOTF] == EOTF_SDR)
		memset(pp + PP_HDMI, 0, 0x1e);

	if (in->codec_meta) {
		if (!in->codec) {
			if (pp[PP_STATIC] == 8)
				pp[PP_STATIC] = 9;
		}
	} else {
		put16(pp, PP_STATIC, in->bt2020 ? 0x909 : 0x101);
	}

	/* cfg() */
	memset(obj, 0, sizeof(obj));
	memcpy(obj, pp + PP_STATIC, 0x30);
	memcpy(obj + 0x30, pp + PP_STATIC + 0x30, 4);
	memcpy(obj + 0x34, pp, 0x294);
	memcpy(obj + 0x2c8, pp + 0x2c8, 0x44);
	uint16_t path16 = get16(pp, PP_PATH);
	uint8_t eotf = pp[PP_HDMI + HDMI_EOTF];
	int32_t mode = path16 & 0xff;
	if (path16 <= 0xff && eotf == EOTF_HLG)
		mode = MODE_SDR_TO_HLG;
	else if (path16 <= 0xff && eotf == EOTF_PQ)
		mode = MODE_SDR_TO_PQ;
	*(int32_t *)(obj + OB_MODE) = mode;
	memcpy(obj + OB_DST_MIN, pp + PP_DST_MIN, 4);
	memcpy(obj + OB_DST_MAX, pp + PP_DST_MAX, 4);
	memcpy(obj + OB_GAMMA, pp + 0x2cc, 4);
	memcpy(obj + OB_SM, pp + 0x2d0, 4);
	memcpy(obj + OB_SCALE, pp + 0x2d4, 4);
	*(int32_t *)(obj + OB_DST_SPACE) = pp[0x2d8];
	*(int32_t *)(obj + OB_SRC_SPACE) = *(int32_t *)(obj + 0x2dc) ? 3 : 2;
	obj[OB_SDR_TO_HLG] = eotf == EOTF_HLG;

	memset(regs, 0, REG_SIZE);
	put16(regs, 0, (uint16_t)(fmt_codec & 0xffff));
	*(uint32_t *)(regs + 4) = 0xc1c;
	int32_t m = *(int32_t *)(obj + OB_MODE);
	if (m <= MODE_HLG_TO_SDR_DYN) {
		run_dynamic(obj, regs);
	} else {
		struct mode7_in m7 = {.gamma = obf(obj, OB_GAMMA),
				      .dst_max = obf(obj, OB_DST_MAX),
				      .dst_min = obf(obj, OB_DST_MIN),
				      .master_max = obf(obj, OB_MASTER),
				      .color_space = obj[0],
				      .target_prim = *(int32_t *)(obj + 0x2dc)};
		struct sdr2hdr10_in s2 = {.sm_ratio = obf(obj, OB_SM),
					  .scale = obf(obj, OB_SCALE),
					  .dst_space = *(int32_t *)(obj + OB_DST_SPACE),
					  .src_space = *(int32_t *)(obj + OB_SRC_SPACE)};
		run_static(m, obj[OB_SDR_TO_HLG], &m7, &s2, regs);
	}
	return 0;
}

void rkhdrvivid_tone_points(const uint8_t image[RKHDRVIVID_IMAGE_SIZE],
			    double points[RKHDRVIVID_TONE_POINTS])
{
	for (int k = 0; k < RKHDRVIVID_TONE_POINTS; k++) {
		uint32_t w;

		memcpy(&w, image + REG_TONE_SCA + 4 * k, sizeof(w));
		points[k] = (double)(w & TONE_MASK) / K_TONE_SCALE;
	}
}
