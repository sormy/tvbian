/* Hidden VP9 frames joined with the shown one after them: read back as VP9's Annex B says. */
#include <errno.h>
#include <string.h>

#include "../../src/bitstream.h"
#include "../../src/driver.h"
#include "unit.h"

#define MAX_FRAME 300

static void add(struct vp9_superframe *superframe, uint8_t fill, size_t size, int want)
{
    uint8_t bytes[MAX_FRAME];
    memset(bytes, fill, size);
    const struct annexb frame = { .data = bytes, .size = size };
    int ret = vp9_superframe_add(superframe, &frame);
    CHECK(ret == want, "added: %d, not %d", ret, want);
}

static void check_joined(const struct vp9_superframe *superframe, const size_t *sizes, unsigned frames)
{
    const uint8_t *data = superframe->data.data;
    size_t size = superframe->data.size, index_size = 2 + frames * 4, at = 0;
    const uint8_t *index = data + size - index_size;
    CHECK(data[size - 1] == (0xc0 | 3 << 3 | (frames - 1)) && index[0] == data[size - 1],
          "%u frames, markers %02x and %02x", frames, index[0], data[size - 1]);
    for (unsigned i = 0; i < frames; i++) {
        const uint8_t *le = index + 1 + i * 4;
        uint32_t listed = le[0] | le[1] << 8 | le[2] << 16 | (uint32_t)le[3] << 24;
        CHECK(listed == sizes[i], "frame %u of %u: %u bytes, not %zu", i, frames, listed, sizes[i]);
        CHECK(data[at] == i + 1 && data[at + sizes[i] - 1] == i + 1, "frame %u of %u moved", i,
              frames);
        at += sizes[i];
    }
    CHECK(at + index_size == size, "%zu bytes, not %zu", size, at + index_size);
}

int main(void)
{
    struct vp9_superframe superframe = { 0 };
    const size_t sizes[VP9_SUPERFRAME_FRAMES] = { 300, 1, 256, 2, 3, 4, 5, 6 };

    /* one hidden, two in a row, and the most the format holds, each after another superframe */
    for (unsigned frames = 2; frames <= VP9_SUPERFRAME_FRAMES; frames++) {
        for (unsigned i = 0; i < frames; i++)
            add(&superframe, i + 1, sizes[i], 0);
        if (frames == VP9_SUPERFRAME_FRAMES)
            add(&superframe, 0, 1, -E2BIG);
        int ret = vp9_superframe_end(&superframe);
        CHECK(!ret, "ended: %d", ret);
        check_joined(&superframe, sizes, frames);
    }
    annexb_free(&superframe.data);
    return unit_report("vp9_superframe");
}
