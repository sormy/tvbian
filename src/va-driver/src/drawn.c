#include "drawn.h"

#include <limits.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define LOST_MS 500
#define SHOWN_MS 3000
/* decoded before an ordinary start is on its plane, at most, with every core busy; a browser's first
 * video takes longer, and waits for as long as a client holds the pictures since its first */
#define PICTURES_AHEAD 36
#define PICTURES_AHEAD_OF_THE_FIRST 100
#define LOOK_EVERY_MS 50
/* pictures this far apart are of a video that was paused or hidden */
#define PAUSED_MS 1000
/* the next decoder starts at a key frame, seconds away in some streams */
#define HAND_OVER_MS 30000
/* a client may show the coded size or the picture's own */
#define BLOCK 16
#define LINE_SIZE 64

static atomic_uint linear_decoders;
static atomic_bool plane_seen;
static _Atomic int64_t handed_over_until_ms;

static int64_t clock_ms(void)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (int64_t)now.tv_sec * 1000 + now.tv_nsec / 1000000;
}

struct shown_videos drawn_shown(const char *runtime_dir)
{
    struct shown_videos shown = { 0 };
    char path[PATH_MAX], line[LINE_SIZE];
    if (!runtime_dir || snprintf(path, sizeof(path), "%s/" SHOWN_FILE, runtime_dir) >= PATH_MAX)
        return shown;
    FILE *f = access(path, F_OK) ? NULL : fopen(path, "re");
    while (f && fgets(line, sizeof(line), f)) {
        sscanf(line, "shown %u %u", &shown.width, &shown.height);
        shown.unseen |= !strcmp(line, "unseen\n");
    }
    if (f)
        fclose(f);
    return shown;
}

static bool is_size(const struct shown_videos *shown, unsigned width, unsigned height)
{
    return abs((int)shown->width - (int)width) < BLOCK &&
           abs((int)shown->height - (int)height) < BLOCK;
}

/* the dma-buf Mesa last refused this process as a texture; 0 for none */
static ino_t refused_buffer(void)
{
    const char *runtime_dir = getenv("XDG_RUNTIME_DIR");
    char path[PATH_MAX];
    if (!runtime_dir || snprintf(path, sizeof(path), "%s/" REFUSED_FILE, runtime_dir) >= PATH_MAX)
        return 0;
    FILE *f = access(path, F_OK) ? NULL : fopen(path, "re");
    if (!f)
        return 0;
    intmax_t process;
    uintmax_t buffer;
    int fields = fscanf(f, "%jd %ju", &process, &buffer);
    fclose(f);
    return fields == 2 && process == getpid() ? (ino_t)buffer : 0;
}

static bool refused(drawn_wrote *wrote, const void *decoder)
{
    ino_t buffer = refused_buffer();
    return buffer && wrote(decoder, buffer);
}

enum drawn_verdict drawn_judged_at(struct drawn_watch *watch, bool linear, struct drawn_look look,
                                   int64_t now_ms)
{
    if (!watch->looked_ms || look.on_plane != watch->last.on_plane ||
        now_ms - watch->looked_ms > PAUSED_MS)
        watch->since_ms = now_ms;
    watch->was_on_plane |= look.on_plane;
    plane_seen |= look.on_plane;
    watch->last = look;
    watch->looked_ms = now_ms;
    int64_t for_ms = now_ms - watch->since_ms;
    if (linear)
        return look.on_plane && !look.unseen && for_ms >= SHOWN_MS ? DRAWN_OTHERWISE
                                                                  : DRAWN_AS_DECODED;
    /* an ordinary start is never drawn: its first picture shown is on its plane */
    unsigned ahead = plane_seen ? PICTURES_AHEAD : PICTURES_AHEAD_OF_THE_FIRST;
    bool drawn = look.refused || (watch->for_planes_alone && watch->pictures > ahead);
    if (!watch->was_on_plane && drawn)
        return DRAWN_FROM_THE_START;
    bool lost = watch->was_on_plane && !look.on_plane && for_ms >= LOST_MS;
    return lost || look.unseen ? DRAWN_OTHERWISE : DRAWN_AS_DECODED;
}

enum drawn_verdict drawn_judged(struct drawn_watch *watch, bool linear, unsigned width,
                                unsigned height, drawn_wrote *wrote, const void *decoder)
{
    int64_t now_ms = clock_ms();
    struct drawn_look look = watch->last;
    watch->pictures++;
    if (now_ms - watch->read_ms >= LOOK_EVERY_MS) {
        watch->read_ms = now_ms;
        struct shown_videos shown = drawn_shown(getenv("XDG_RUNTIME_DIR"));
        look = (struct drawn_look){ .on_plane = is_size(&shown, width, height),
                                    .unseen = shown.unseen,
                                    .refused = !linear && !watch->was_on_plane &&
                                               refused(wrote, decoder) };
    }
    return drawn_judged_at(watch, linear, look, now_ms);
}

void drawn_hand_over(void)
{
    handed_over_until_ms = clock_ms() + HAND_OVER_MS;
}

bool drawn_take_over(void)
{
    if (clock_ms() >= atomic_exchange(&handed_over_until_ms, 0))
        return false;
    linear_decoders++;
    return true;
}

void drawn_release(void)
{
    linear_decoders--;
}

bool drawn_held(void)
{
    return linear_decoders > 0 || clock_ms() < handed_over_until_ms;
}
