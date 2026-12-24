#include "drawn.h"

#include <drm_fourcc.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>
#include <xf86drm.h>
#include <xf86drmMode.h>

#define FRESH_MS 2000
/* a video fading in is drawn for a while, then finds its plane; one that took longer goes linear,
 * and back once its plane has shown it */
#define DRAWN_MS 1000
#define SHOWN_MS 3000
#define LOOK_EVERY_MS 250
/* pictures this far apart are of a video that was paused or hidden */
#define PAUSED_MS 1000
/* the next decoder starts at a key frame, seconds away in some streams */
#define HAND_OVER_MS 30000
#define MAX_CARDS 4
/* a client may show the coded size or the picture's own */
#define BLOCK 16

static atomic_uint linear_decoders;
static _Atomic int64_t handed_over_until_ms;

static int64_t clock_ms(void)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (int64_t)now.tv_sec * 1000 + now.tv_nsec / 1000000;
}

static bool file_path(char *path, const char *runtime_dir)
{
    return runtime_dir && snprintf(path, PATH_MAX, "%s/" DRAWN_FILE, runtime_dir) < PATH_MAX;
}

/* when the file says the process was last refused; -1 where it says nothing of it */
static int64_t refused_ms(const char *path, pid_t process)
{
    /* asked at each picture and hardly ever there: an open that fails costs three times as much */
    FILE *f = access(path, F_OK) ? NULL : fopen(path, "re");
    if (!f)
        return -1;
    intmax_t refused;
    int64_t at_ms;
    int fields = fscanf(f, "%jd %" SCNd64, &refused, &at_ms);
    fclose(f);
    return fields == 2 && refused == process ? at_ms : -1;
}

bool drawn_refused(const char *runtime_dir, pid_t process, int64_t now_ms)
{
    char path[PATH_MAX];
    int64_t at_ms = file_path(path, runtime_dir) ? refused_ms(path, process) : -1;
    return at_ms >= 0 && now_ms - at_ms < FRESH_MS;
}

static bool is_video(const drmModeFB2 *fb, unsigned width, unsigned height)
{
    bool video = fb->pixel_format == DRM_FORMAT_YUV420_8BIT ||
                 fb->pixel_format == DRM_FORMAT_YUV420_10BIT ||
                 fb->pixel_format == DRM_FORMAT_NV12 || fb->pixel_format == DRM_FORMAT_NV15;
    return video && abs((int)fb->width - (int)width) < BLOCK &&
           abs((int)fb->height - (int)height) < BLOCK;
}

static bool card_shows(int card, unsigned width, unsigned height)
{
    drmSetClientCap(card, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1);
    drmModePlaneRes *planes = drmModeGetPlaneResources(card);
    bool shows = false;
    for (unsigned i = 0; planes && i < planes->count_planes && !shows; i++) {
        drmModePlane *plane = drmModeGetPlane(card, planes->planes[i]);
        drmModeFB2 *fb = plane && plane->fb_id ? drmModeGetFB2(card, plane->fb_id) : NULL;
        shows = fb && is_video(fb, width, height);
        drmModeFreeFB2(fb);
        drmModeFreePlane(plane);
    }
    drmModeFreePlaneResources(planes);
    return shows;
}

/* a display plane shows a video of this size: any client may ask */
static bool plane_shows(unsigned width, unsigned height)
{
    bool shows = false;
    for (int i = 0; i < MAX_CARDS && !shows; i++) {
        char path[32];
        snprintf(path, sizeof(path), DRM_DIR_NAME "/card%d", i);
        int card = open(path, O_RDWR | O_CLOEXEC);
        if (card < 0)
            continue;
        /* opened while the compositor has no hold of it, it would be ours to drive */
        if (drmIsMaster(card))
            drmDropMaster(card);
        shows = card_shows(card, width, height);
        close(card);
    }
    return shows;
}

int64_t drawn_lasting_ms(struct drawn_watch *watch, bool on_plane, int64_t now_ms)
{
    if (!watch->looked_ms || on_plane != watch->on_plane || now_ms - watch->looked_ms > PAUSED_MS)
        watch->since_ms = now_ms;
    watch->on_plane = on_plane;
    watch->looked_ms = now_ms;
    return now_ms - watch->since_ms;
}

static bool lasts(struct drawn_watch *watch, bool on_plane, int64_t for_ms, unsigned width,
                  unsigned height)
{
    int64_t now_ms = clock_ms();
    if (now_ms - watch->looked_ms >= LOOK_EVERY_MS)
        drawn_lasting_ms(watch, plane_shows(width, height), now_ms);
    return watch->looked_ms - watch->since_ms >= for_ms && watch->on_plane == on_plane;
}

bool drawn_by_client(struct drawn_watch *watch, unsigned width, unsigned height)
{
    /* a client is refused each picture's memory once, and never again: remembered */
    if (!watch->refused)
        watch->refused = drawn_refused(getenv("XDG_RUNTIME_DIR"), getpid(), clock_ms());
    return watch->refused && lasts(watch, false, DRAWN_MS, width, height);
}

bool drawn_no_more(struct drawn_watch *watch, unsigned width, unsigned height)
{
    return lasts(watch, true, SHOWN_MS, width, height);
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

void drawn_forget(const struct drawn_watch *watch)
{
    char path[PATH_MAX];
    if (!watch->refused)
        return;
    if (file_path(path, getenv("XDG_RUNTIME_DIR")) && refused_ms(path, getpid()) >= 0)
        unlink(path);
}

bool drawn_held(void)
{
    return linear_decoders > 0 || clock_ms() < handed_over_until_ms;
}
