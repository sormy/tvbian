/* rkhdrvivid-image <master nits> <display nits> <gamma>: an HDR10 film into an SDR display, as the
 * vendor kernel's HDR_EXT_DATA takes it (struct hdr_extend), on stdout */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "rkhdrvivid.h"

enum {
	MASTER_UNIT = 10000,
	DISPLAY_MAX_UNIT = 100,
	PRIMARIES_BT2020 = 9,
	STATIC_MAX = 12,
	TARGET_EOTF = 0x04,
	TARGET_MAX = 0x2c,
	USER_GAMMA = 0x04,
	USER_SM = 0x08,
	USER_SCALE = 0x0c,
	USER_COLOURS = 0x10,
	COLOURS_BT709 = 2
};

static void put(uint8_t *p, int off, const void *v)
{
	memcpy(p + off, v, 4);
}

int main(int argc, char **argv)
{
	if (argc != 4 && !(argc == 5 && !strcmp(argv[4], "tone"))) {
		fprintf(stderr,
			"usage: rkhdrvivid-image <master nits> <display nits> <gamma> [tone]\n");
		return 2;
	}
	uint32_t st[RKHDRVIVID_STATIC_WORDS] = {PRIMARIES_BT2020, PRIMARIES_BT2020,
						RKHDRVIVID_TRC_PQ};
	st[STATIC_MAX] = (uint32_t)(atof(argv[1]) * MASTER_UNIT);
	struct rkhdrvivid_input in = {.codec_meta = 1,
				      .format = RKHDRVIVID_FORMAT_HDR10,
				      .codec = RKHDRVIVID_CODEC_HEVC,
				      .static_meta = st};
	uint32_t eotf = RKHDRVIVID_EOTF_SDR, max = (uint32_t)(atof(argv[2]) * DISPLAY_MAX_UNIT);
	float gamma = (float)atof(argv[3]), one = 1.0f;
	put(in.target, TARGET_EOTF, &eotf);
	put(in.target, TARGET_MAX, &max);
	put(in.user, USER_GAMMA, &gamma);
	put(in.user, USER_SM, &one);
	put(in.user, USER_SCALE, &one);
	in.user[USER_COLOURS] = COLOURS_BT709;
	static uint8_t image[RKHDRVIVID_EXTEND_SIZE];
	if (rkhdrvivid_regs(&in, image) < 0) {
		fprintf(stderr, "rkhdrvivid-image: the library's path refuses these\n");
		return 1;
	}
	if (argc == 5) {
		double points[RKHDRVIVID_TONE_POINTS];

		rkhdrvivid_tone_points(image, points);
		for (int k = 0; k < RKHDRVIVID_TONE_POINTS; k++)
			printf("%.9f\n", points[k]);
		return 0;
	}
	fwrite(image, 1, sizeof(image), stdout);
	return 0;
}
