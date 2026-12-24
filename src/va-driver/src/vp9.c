/* VP9: VA hands over the whole frame, uncompressed header included: nothing to rebuild. */
#include <errno.h>

#include "bitstream.h"
#include "driver.h"

#define SUPERFRAME_MARKER 0xc0
#define SUPERFRAME_SIZE_BYTES 4
#define BYTE_BITS 8

static int append_le(struct annexb *out, uint32_t value)
{
    uint8_t bytes[SUPERFRAME_SIZE_BYTES];
    for (unsigned i = 0; i < SUPERFRAME_SIZE_BYTES; i++)
        bytes[i] = value >> (i * BYTE_BITS);
    return annexb_append_raw(out, bytes, sizeof(bytes));
}

int vp9_superframe_add(struct vp9_superframe *superframe, const struct annexb *frame)
{
    if (superframe->frames == VP9_SUPERFRAME_FRAMES)
        return -E2BIG;
    if (!superframe->frames)
        superframe->data.size = 0;
    int ret = annexb_append_raw(&superframe->data, frame->data, frame->size);
    if (!ret)
        superframe->sizes[superframe->frames++] = frame->size;
    return ret;
}

int vp9_superframe_end(struct vp9_superframe *superframe)
{
    const uint8_t marker =
        SUPERFRAME_MARKER | (SUPERFRAME_SIZE_BYTES - 1) << 3 | (superframe->frames - 1);
    int ret = annexb_append_raw(&superframe->data, &marker, 1);
    for (unsigned i = 0; !ret && i < superframe->frames; i++)
        ret = append_le(&superframe->data, superframe->sizes[i]);
    superframe->frames = 0;
    return ret ? ret : annexb_append_raw(&superframe->data, &marker, 1);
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
