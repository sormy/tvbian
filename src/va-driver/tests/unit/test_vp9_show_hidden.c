/* A hidden VP9 frame joined with the header that shows it: the slot it was stored in, by the header's
 * bits, and the packet read back as VP9's Annex B says. */
#include <errno.h>
#include <string.h>

#include "../../src/bitstream.h"
#include "../../src/driver.h"
#include "unit.h"

#define FRAME_SIZE 300
#define INDEX_SIZE 10

struct header {
    uint8_t bytes[6];
    int want;
    uint8_t show;
};

/* marker, profile, show_existing, frame_type, show_frame, error_res, then what each kind has */
static const struct header headers[] = {
    { { 0x80 }, 0, 0x88 },                               /* a key frame: every slot, the first */
    { { 0x84, 0x00, 0x80 }, 0, 0x8a },                   /* inter, stored in slot 2 */
    { { 0x84, 0x10, 0x00 }, 0, 0x8f },                   /* slot 7 */
    { { 0x85, 0x40 }, 0, 0x8f },                         /* error resilient: no reset field */
    { { 0x84, 0x89, 0x30, 0x68, 0x40, 0x20 }, 0, 0x88 }, /* intra only, its sync code passed */
    { { 0x94, 0x00, 0x80 }, 0, 0x9a },                   /* 10 bits, profile 2 */
    { { 0x84, 0x00, 0x00 }, -ENOENT, 0 },                /* stored nowhere */
    { { 0x88 }, -EINVAL, 0 },                            /* shows a frame itself */
    { { 0x40 }, -EINVAL, 0 },                            /* no frame marker */
};

int main(void)
{
    struct annexb out = { 0 };
    for (unsigned i = 0; i < sizeof(headers) / sizeof(headers[0]); i++) {
        uint8_t bytes[FRAME_SIZE];
        memset(bytes, 0, sizeof(bytes));
        memcpy(bytes, headers[i].bytes, sizeof(headers[i].bytes));
        const struct annexb frame = { .data = bytes, .size = sizeof(bytes) };
        int ret = vp9_show_hidden(&frame, &out);
        CHECK(ret == headers[i].want, "header %u: %d, not %d", i, ret, headers[i].want);
        if (ret)
            continue;
        const uint8_t index[INDEX_SIZE] = { 0xd9, FRAME_SIZE & 0xff, FRAME_SIZE >> 8, 0, 0, 1, 0, 0,
                                            0, 0xd9 };
        CHECK(out.size == FRAME_SIZE + 1 + INDEX_SIZE, "header %u: %zu bytes", i, out.size);
        CHECK(!memcmp(out.data, bytes, FRAME_SIZE), "header %u: the frame changed", i);
        CHECK(out.data[FRAME_SIZE] == headers[i].show, "header %u shows %02x, not %02x", i,
              out.data[FRAME_SIZE], headers[i].show);
        CHECK(!memcmp(out.data + FRAME_SIZE + 1, index, INDEX_SIZE), "header %u: the index", i);
    }
    annexb_free(&out);
    return unit_report("vp9_show_hidden");
}
