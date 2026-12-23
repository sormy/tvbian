/* drawn.c: whom Mesa's file speaks of and for how long, how long a video is on a plane or off,
 * and a decoder's hand-over to the next. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "../../src/drawn.h"
#include "unit.h"

#define PROCESS 4242
#define REFUSED_MS 100000

static void write_file(const char *path, const char *text)
{
    FILE *f = fopen(path, "w");
    fputs(text, f);
    fclose(f);
}

int main(void)
{
    char dir[] = "/tmp/tvb-drawn-XXXXXX";
    CHECK(mkdtemp(dir), "mkdtemp");
    char path[sizeof(dir) + sizeof(DRAWN_FILE)];
    snprintf(path, sizeof(path), "%s/" DRAWN_FILE, dir);
    CHECK(!drawn_refused(dir, PROCESS, REFUSED_MS) && !drawn_refused(NULL, PROCESS, REFUSED_MS),
          "drawn without a file");

    const struct {
        const char *text;
        pid_t process;
        int64_t now_ms;
        bool drawn;
    } cases[] = {
        { "4242 100000", PROCESS, REFUSED_MS, true },
        { "4242 100000", PROCESS, REFUSED_MS + 1999, true },
        { "4242 100000", PROCESS, REFUSED_MS + 2000, false },
        { "4242 100000", PROCESS + 1, REFUSED_MS, false },
        { "4242", PROCESS, REFUSED_MS, false },
        { "", PROCESS, REFUSED_MS, false },
    };
    for (unsigned i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        write_file(path, cases[i].text);
        CHECK(drawn_refused(dir, cases[i].process, cases[i].now_ms) == cases[i].drawn,
              "\"%s\" for %d at %lld", cases[i].text, (int)cases[i].process,
              (long long)cases[i].now_ms);
    }

    /* looked at each 250 ms, on a plane or not, 5 s passing at a blank: how long it is as it ends */
    const struct {
        const char *what;
        const char *on_plane;
        int64_t lasting_ms;
    } videos[] = {
        { "never on a plane", ".......", 1500 },
        { "just found its plane", ".......+", 0 },
        { "on it a while", "...+++++", 1000 },
        { "off it for a moment", "+..+..+..", 250 },
        { "paused off its plane", ".... ...", 500 },
    };
    for (unsigned i = 0; i < sizeof(videos) / sizeof(videos[0]); i++) {
        struct drawn_watch watch = { 0 };
        int64_t now_ms = 1000, lasting_ms = 0;
        for (const char *look = videos[i].on_plane; *look; look++) {
            if (*look == ' ')
                now_ms += 5000;
            else
                lasting_ms = drawn_lasting_ms(&watch, *look == '+', now_ms);
            now_ms += 250;
        }
        CHECK(lasting_ms == videos[i].lasting_ms, "%s: %lld", videos[i].what,
              (long long)lasting_ms);
    }

    setenv("XDG_RUNTIME_DIR", dir, 1);
    CHECK(!drawn_held() && !drawn_take_over(), "held before any hand-over");
    drawn_hand_over();
    CHECK(drawn_held(), "not held between the two decoders");
    CHECK(drawn_take_over() && drawn_held(), "not taken over");
    CHECK(!drawn_take_over(), "taken over twice");
    char own[64];
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    snprintf(own, sizeof(own), "%d %lld", (int)getpid(), (long long)now.tv_sec * 1000);
    write_file(path, own);
    drawn_release();
    CHECK(!drawn_held(), "held after the last decoder");
    drawn_forget(&(struct drawn_watch){ .refused = false });
    CHECK(!access(path, F_OK), "another decoder's file removed");
    drawn_forget(&(struct drawn_watch){ .refused = true });
    CHECK(access(path, F_OK), "its file left behind");
    rmdir(dir);
    return unit_report("drawn");
}
