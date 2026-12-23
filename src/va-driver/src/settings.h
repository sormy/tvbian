/* The driver's settings: a client's environment first, then the box's config file. */
#ifndef VAAPI_SETTINGS_H
#define VAAPI_SETTINGS_H

#include <stdbool.h>

#define CAPTURED_FLAG "tvb-screen-captured"
#define UNSEEN_FLAG "tvb-video-unseen"

/* the value of env, else of key in /etc/tvb-va-driver.conf, else NULL; valid until the next call */
const char *setting(const char *env, const char *key);
/* the same, from the config file at path */
const char *setting_from(const char *path, const char *env, const char *key);
/* a switch's value: on for "1", off for "0", empty or none */
bool setting_is_on(const char *value);
/* a stream captures the screen: its flag file exists in the session's runtime directory */
bool screen_captured(void);
/* a client shows an AFBC video that neither a plane nor the GPU does: labwc's flag file */
bool video_unseen(void);
/* a flag file in runtime_dir */
bool flag_in(const char *runtime_dir, const char *flag);

#endif
