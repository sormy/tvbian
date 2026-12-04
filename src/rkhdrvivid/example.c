/* every case rkhdrvivid handles: a film, a TV, and the engine registers for them */
#include <stdio.h>
#include <string.h>

#include "rkhdrvivid.h"

/* byte offsets in rkhdrvivid_input's target and user blocks */
enum { TARGET_EOTF = 0x04, TARGET_MAX = 0x2c };
enum { USER_GAMMA = 0x04, USER_SM = 0x08, USER_SCALE = 0x0c, USER_COLOURS = 0x10 };
/* MPP's HdrStaticMeta words, and the values used here */
enum { STATIC_PRIMARIES = 0, STATIC_MATRIX = 1, STATIC_TRC = 2, STATIC_MAX = 12 };
enum { PRIMARIES_BT2020 = 9, COLOURS_BT709 = 2, DATASPACE_SDR = 0 };
/* the units each takes: metadata in 0.0001 nits, the TV in 0.01 nits */
enum { META_PER_NIT = 10000, TV_PER_NIT = 100 };

/* a film with HDR10 or HLG static metadata, peaking at nits */
static void film(struct rkhdrvivid_input *in, uint32_t meta[RKHDRVIVID_STATIC_WORDS], uint32_t trc,
		 uint32_t nits)
{
	memset(meta, 0, RKHDRVIVID_STATIC_WORDS * sizeof(*meta));
	meta[STATIC_PRIMARIES] = meta[STATIC_MATRIX] = PRIMARIES_BT2020;
	meta[STATIC_TRC] = trc;
	meta[STATIC_MAX] = nits * META_PER_NIT;
	in->codec_meta = 1;
	in->format = RKHDRVIVID_FORMAT_HDR10;
	in->codec = RKHDRVIVID_CODEC_HEVC;
	in->static_meta = meta;
}

/* a TV taking SDR, PQ or HLG, peaking at nits; gamma is the user's, for SDR */
static void tv(struct rkhdrvivid_input *in, uint32_t eotf, uint32_t nits, float gamma)
{
	uint32_t peak = nits * TV_PER_NIT;
	float one = 1.0f;

	memset(in->target, 0, sizeof(in->target));
	memset(in->user, 0, sizeof(in->user));
	memcpy(in->target + TARGET_EOTF, &eotf, sizeof(eotf));
	memcpy(in->target + TARGET_MAX, &peak, sizeof(peak));
	memcpy(in->user + USER_GAMMA, &gamma, sizeof(gamma));
	memcpy(in->user + USER_SM, &one, sizeof(one));
	memcpy(in->user + USER_SCALE, &one, sizeof(one));
	in->user[USER_COLOURS] = COLOURS_BT709;
}

/* one scene's HDR Vivid metadata, as FFmpeg's AVDynamicHDRVivid holds it */
static const struct vivid_syntax scene = {
	.system_start_code = 1,
	.min_maxrgb = 0,
	.avg_maxrgb = 1200,
	.var_maxrgb = 400,
	.max_maxrgb = 3000,
	.tm_mode = 1,
	.tm_num = 1,
	.tm = {{.target_max = 2500}},
};

static int show(const char *name, const struct rkhdrvivid_input *in)
{
	uint8_t image[RKHDRVIVID_IMAGE_SIZE];
	double tone[RKHDRVIVID_TONE_POINTS];

	if (rkhdrvivid_regs(in, image) < 0) {
		printf("%-32s refused\n", name);
		return 1;
	}
	rkhdrvivid_tone_points(image, tone);
	if (tone[RKHDRVIVID_TONE_POINTS - 1] == 0)
		printf("%-32s tone table unused\n", name);
	else
		printf("%-32s tone map ends at %.3f\n", name, tone[RKHDRVIVID_TONE_POINTS - 1]);
	return 0;
}

int main(void)
{
	struct rkhdrvivid_input in;
	uint32_t meta[RKHDRVIVID_STATIC_WORDS];
	int failed = 0;

	memset(&in, 0, sizeof(in));
	film(&in, meta, RKHDRVIVID_TRC_PQ, 1000);
	tv(&in, RKHDRVIVID_EOTF_SDR, 300, 2.2f);
	failed |= show("HDR10 on an SDR TV", &in);

	tv(&in, RKHDRVIVID_EOTF_PQ, 1000, 2.2f);
	failed |= show("HDR10 on a PQ TV", &in);

	tv(&in, RKHDRVIVID_EOTF_HLG, 1000, 2.2f);
	failed |= show("HDR10 on an HLG TV", &in);

	film(&in, meta, RKHDRVIVID_TRC_HLG, 1000);
	tv(&in, RKHDRVIVID_EOTF_PQ, 1000, 2.2f);
	failed |= show("HLG on a PQ TV", &in);

	tv(&in, RKHDRVIVID_EOTF_HLG, 1000, 2.2f);
	failed |= show("HLG on an HLG TV", &in);

	tv(&in, RKHDRVIVID_EOTF_SDR, 300, 2.2f);
	failed |= show("HLG on an SDR TV", &in);

	film(&in, meta, RKHDRVIVID_TRC_PQ, 1000);
	in.format = RKHDRVIVID_FORMAT_VIVID;
	in.dynamic = &scene;
	tv(&in, RKHDRVIVID_EOTF_PQ, 1000, 2.2f);
	failed |= show("HDR Vivid, PQ, on a PQ TV", &in);

	tv(&in, RKHDRVIVID_EOTF_SDR, 300, 2.2f);
	failed |= show("HDR Vivid, PQ, on an SDR TV", &in);

	meta[STATIC_TRC] = RKHDRVIVID_TRC_HLG;
	tv(&in, RKHDRVIVID_EOTF_PQ, 1000, 2.2f);
	failed |= show("HDR Vivid, HLG, on a PQ TV", &in);

	tv(&in, RKHDRVIVID_EOTF_SDR, 300, 2.2f);
	failed |= show("HDR Vivid, HLG, on an SDR TV", &in);

	/* SDR planes beside HDR video: no metadata, the TV in PQ or HLG for the video */
	memset(&in, 0, sizeof(in));
	in.dataspace = DATASPACE_SDR;
	tv(&in, RKHDRVIVID_EOTF_PQ, 1000, 2.2f);
	failed |= show("SDR on a PQ TV", &in);

	tv(&in, RKHDRVIVID_EOTF_HLG, 1000, 2.2f);
	failed |= show("SDR on an HLG TV", &in);

	return failed;
}
