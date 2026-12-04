/* rkhdrvivid: the RK3528 VOP's HDR engine registers, as Rockchip's libhdr_params_parser.so makes
 * them; the vendor kernel takes the image as its CRTC's HDR_EXT_DATA */
#ifndef RKHDRVIVID_H
#define RKHDRVIVID_H

#include <stdint.h>

enum {
	RKHDRVIVID_STATIC_WORDS = 19, /* MPP's HdrStaticMeta */
	RKHDRVIVID_TARGET_SIZE =
	    48, /* the display: primaries word, EOTF, primaries, white, min, max */
	RKHDRVIVID_USER_SIZE =
	    20, /* log level 1, max Y mode 2, gamma 4, S2H ratios 8 and 0xc, colours 0x10 */
	RKHDRVIVID_IMAGE_SIZE = 0xc84,	/* rk_hdr_reg_t: type, size, struct hdrvivid_regs */
	RKHDRVIVID_EXTEND_SIZE = 12428, /* the vendor kernel's struct hdr_extend */
	RKHDRVIVID_EOTF_SDR = 0,
	RKHDRVIVID_EOTF_PQ = 2,
	RKHDRVIVID_EOTF_HLG = 3,
	RKHDRVIVID_TRC_PQ = 16,
	RKHDRVIVID_TRC_HLG = 18,
	RKHDRVIVID_FORMAT_HDR10 = 1,
	RKHDRVIVID_FORMAT_VIVID = 5,
	RKHDRVIVID_CODEC_HEVC = 1,
};

/* CUVA's dynamic metadata as FFmpeg's AVDynamicHDRVivid holds it: each AVRational's numerator,
 * the syntax's own integer; counts with their +1 */
struct vivid_spline {
	uint8_t th_mode, th_enable_mb;
	uint16_t th_enable, th_delta1, th_delta2;
	uint8_t enable_strength;
};

struct vivid_tm {
	uint16_t target_max;
	uint8_t base_enable;
	uint16_t m_p, m_m, m_a, m_b, m_n;
	uint8_t k1, k2, k3, delta_mode, delta;
	uint8_t spline_enable, spline_num;
	struct vivid_spline spline[2];
};

struct vivid_syntax {
	uint8_t system_start_code;
	uint16_t min_maxrgb, avg_maxrgb, var_maxrgb, max_maxrgb;
	uint8_t tm_mode, tm_num;
	struct vivid_tm tm[2];
	uint8_t sat_flag, sat_num, sat_gain[8];
};

/* what hdr_parser takes: MPP's metadata, or none and a dataspace; the display; the user */
struct rkhdrvivid_input {
	int codec_meta;			    /* MPP's messages present */
	uint16_t format, codec;		    /* their hdr_format and codec */
	uint32_t dataspace;		    /* without them: 0 SDR, 2 HDR10, 3 HLG */
	uint32_t bt2020;		    /* without them: params[0x10] */
	const uint32_t *static_meta;	    /* HdrStaticMeta, or NULL */
	const struct vivid_syntax *dynamic; /* FFmpeg's AVDynamicHDRVivid, or NULL */
	uint8_t target[RKHDRVIVID_TARGET_SIZE], user[RKHDRVIVID_USER_SIZE];
};

/* the register image for a film, a display and the user; negative where the library refuses */
int rkhdrvivid_regs(const struct rkhdrvivid_input *in, uint8_t image[RKHDRVIVID_IMAGE_SIZE]);

enum { RKHDRVIVID_TONE_POINTS = 257 };
/* the image's tone map on luminance, its points from 0 to 1: what a DRM "1D LUT Luminance" colorop
 * takes, each point times 0xffffffff in its entry's red */
void rkhdrvivid_tone_points(const uint8_t image[RKHDRVIVID_IMAGE_SIZE],
			    double points[RKHDRVIVID_TONE_POINTS]);

#endif
