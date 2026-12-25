/* A video its client draws itself, turned, filtered or on a canvas, and its GPU cannot read in AFBC:
 * our Mesa tells of the refused picture, our labwc which video a display plane shows, and one no
 * plane does goes on linear, with another decoder, until one does. */
#ifndef VAAPI_DRAWN_H
#define VAAPI_DRAWN_H

#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

/* in the session's runtime directory, by labwc: "shown 3840 2160", the size of the video on a plane,
 * and "unseen", while a plane takes none in AFBC; no file while there is neither */
#define SHOWN_FILE "tvb-video-shown"
/* there too, by our Mesa: the process last refused an AFBC picture as a texture, and the inode of the
 * picture's dma-buf */
#define REFUSED_FILE "tvb-video-drawn"

struct shown_videos {
    unsigned width, height;
    bool unseen;
};

struct shown_videos drawn_shown(const char *runtime_dir);

enum drawn_verdict {
    DRAWN_AS_DECODED, /* the decoder's layout suits what shows the video */
    DRAWN_OTHERWISE,  /* it does not: another decoder, at a key frame */
    DRAWN_FROM_THE_START, /* its client draws it, no plane ever showed it: as soon as can be */
};

/* what the files say at a moment */
struct drawn_look {
    bool on_plane;
    bool unseen;
    /* one of this decoder's pictures, so it has put one out: an earlier video's may be drawn first
     * just as this one starts */
    bool refused;
};

/* what is known of a decoder's video */
struct drawn_watch {
    /* no GPU here has its pictures' format: Chromium shows them on a plane or, untried, not at all */
    bool for_planes_alone;
    struct drawn_look last;
    bool was_on_plane;
    unsigned pictures;
    /* on a plane or not since, and last looked at */
    int64_t since_ms;
    int64_t looked_ms;
    /* the files last read, not at each picture */
    int64_t read_ms;
};

/* whether a decoder wrote a picture into the dma-buf of that inode */
typedef bool drawn_wrote(const void *decoder, ino_t buffer);

/* at each picture of a decoder that writes AFBC, or linear for this */
enum drawn_verdict drawn_judged(struct drawn_watch *watch, bool linear, unsigned width,
                                unsigned height, drawn_wrote *wrote, const void *decoder);
/* the same, with what the files say and the time given */
enum drawn_verdict drawn_judged_at(struct drawn_watch *watch, bool linear, struct drawn_look look,
                                   int64_t now_ms);

/* a decoder fails so that another takes its video on, linear */
void drawn_hand_over(void);
/* a new decoder: whether it is that one, and holds AFBC off until it is released */
bool drawn_take_over(void);
void drawn_release(void);
/* a video is linear for this, or about to be: no layout for a new surface but linear */
bool drawn_held(void);

#endif
