/* A video its client draws itself, turned, filtered or on a canvas, and its GPU cannot read in AFBC:
 * our Mesa tells of a refused picture, the display's planes whether they show the video all the same,
 * and one they do not goes on linear, with another decoder, until they do. */
#ifndef VAAPI_DRAWN_H
#define VAAPI_DRAWN_H

#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

/* in the session's runtime directory, by Mesa: the process refused, and when, by CLOCK_MONOTONIC in
 * milliseconds */
#define DRAWN_FILE "tvb-video-drawn"

/* what is known of a decoder's video */
struct drawn_watch {
    bool refused;
    bool on_plane;
    /* on a plane or not since, and last looked at */
    int64_t since_ms;
    int64_t looked_ms;
};

/* at each picture: whether its client draws the video, which a first picture drawn before its plane
 * is found does not tell */
bool drawn_by_client(struct drawn_watch *watch, unsigned width, unsigned height);
/* at each picture of a video gone linear: whether a plane shows it after all */
bool drawn_no_more(struct drawn_watch *watch, unsigned width, unsigned height);
/* how long a video has been as it is now, on a plane or not, looked at again at now_ms */
int64_t drawn_lasting_ms(struct drawn_watch *watch, bool on_plane, int64_t now_ms);
/* a decoder told of a refusal ends: Mesa's file goes with it */
void drawn_forget(const struct drawn_watch *watch);
/* Mesa just refused the process a picture, by the file in runtime_dir */
bool drawn_refused(const char *runtime_dir, pid_t process, int64_t now_ms);

/* a decoder fails so that another takes its video on, linear */
void drawn_hand_over(void);
/* a new decoder: whether it is that one, and holds AFBC off until it is released */
bool drawn_take_over(void);
void drawn_release(void);
/* a video is linear for this, or about to be: no layout for a new surface but linear */
bool drawn_held(void);

#endif
