/* VP9: VA hands over the whole frame, uncompressed header included: nothing to rebuild. */
#include <errno.h>

#include "bitstream.h"
#include "driver.h"

#define SUPERFRAME_MARKER 0xc0
#define SUPERFRAME_SIZE_BYTES 4
#define SHOWN_FRAMES 2
#define BYTE_BITS 8

enum {
    FRAME_MARKER = 2,
    KEY_FRAME = 0,
    SYNC_CODE_BITS = 24,
    COLOR_SPACE_RGB = 7,
    SLOTS = 8,
    SHOW_EXISTING_FRAME = 0x88,
    PROFILE_LOW_BIT = 0x20,
    PROFILE_HIGH_BIT = 0x10,
};

/* the uncompressed header read up to refresh_frame_flags (VP9 bitstream specification 6.2) */
static int stored_slot(const struct annexb *frame, unsigned *profile)
{
    struct bit_reader br;
    br_init_unescaped(&br, frame->data, frame->size);
    if (br_bits(&br, 2) != FRAME_MARKER)
        return -EINVAL;
    *profile = br_bits(&br, 1);
    *profile |= br_bits(&br, 1) << 1;
    if (*profile == 3 || br_bits(&br, 1))
        return -EINVAL;
    bool key = br_bits(&br, 1) == KEY_FRAME, shown = br_bits(&br, 1), resilient = br_bits(&br, 1);
    if (key)
        return 0;
    bool intra_only = !shown && br_bits(&br, 1);
    if (!resilient)
        br_bits(&br, 2);
    if (intra_only) {
        br_bits(&br, SYNC_CODE_BITS);
        if (*profile == 2) {
            br_bits(&br, 1);
            if (br_bits(&br, 3) == COLOR_SPACE_RGB)
                return -EINVAL;
            br_bits(&br, 1);
        } else if (*profile) {
            return -EINVAL;
        }
    }
    uint32_t refreshed = br_bits(&br, SLOTS);
    return refreshed ? __builtin_ctz(refreshed) : -ENOENT;
}

static int append_le(struct annexb *out, uint32_t value)
{
    uint8_t bytes[SUPERFRAME_SIZE_BYTES];
    for (unsigned i = 0; i < SUPERFRAME_SIZE_BYTES; i++)
        bytes[i] = value >> (i * BYTE_BITS);
    return annexb_append_raw(out, bytes, sizeof(bytes));
}

int vp9_show_hidden(const struct annexb *frame, struct annexb *out)
{
    unsigned profile = 0;
    int slot = stored_slot(frame, &profile), ret;
    if (slot < 0)
        return slot;
    const uint8_t show = SHOW_EXISTING_FRAME | (profile & 1 ? PROFILE_LOW_BIT : 0) |
                         (profile & 2 ? PROFILE_HIGH_BIT : 0) | slot;
    const uint8_t marker =
        SUPERFRAME_MARKER | (SUPERFRAME_SIZE_BYTES - 1) << 3 | (SHOWN_FRAMES - 1);
    out->size = 0;
    if ((ret = annexb_append_raw(out, frame->data, frame->size)) ||
        (ret = annexb_append_raw(out, &show, sizeof(show))) ||
        (ret = annexb_append_raw(out, &marker, sizeof(marker))) ||
        (ret = append_le(out, frame->size)) || (ret = append_le(out, sizeof(show))))
        return ret;
    return annexb_append_raw(out, &marker, sizeof(marker));
}

static int vp9_build_packet(void *state, const struct picture *pic, struct annexb *out,
                            struct packet_info *info)
{
    const VADecPictureParameterBufferVP9 *pp = pic->picture_param;
    int ret;

    if (!pp || !pic->num_slices)
        return -EINVAL;
    for (unsigned i = 0; i < pic->num_slices; i++)
        if ((ret = annexb_append_raw(out, pic->slices[i].data, pic->slices[i].size)))
            return ret;
    info->hidden = !pp->pic_fields.bits.show_frame;
    /* a frame sized from its references gives no size of its own */
    info->headerless = pp->pic_fields.bits.frame_type && !pp->pic_fields.bits.intra_only;
    return 0;
}

static bool vp9_is_key(const struct picture *pic)
{
    const VADecPictureParameterBufferVP9 *pp = pic->picture_param;
    return pp && !pp->pic_fields.bits.frame_type;
}

const struct codec codec_vp9 = {
    .kind = CODEC_VP9,
    .build_packet = vp9_build_packet,
    .is_key = vp9_is_key,
};
