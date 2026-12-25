/* drawn.c: what labwc's file says, what a decoder does with it over time, and a decoder's hand-over
 * to the next. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#include "../../src/drawn.h"
#include "unit.h"

#define LOOKS_MS 100

static void write_file(const char *path, const char *text)
{
    FILE *f = fopen(path, "w");
    fputs(text, f);
    fclose(f);
}

static bool wrote(const void *decoder, ino_t buffer)
{
    return buffer == *(const ino_t *)decoder;
}

int main(void)
{
    char dir[] = "/tmp/tvb-drawn-XXXXXX";
    CHECK(mkdtemp(dir), "mkdtemp");
    char path[sizeof(dir) + sizeof(SHOWN_FILE)];
    snprintf(path, sizeof(path), "%s/" SHOWN_FILE, dir);
    CHECK(!drawn_shown(dir).width && !drawn_shown(NULL).width, "shown without a file");

    const struct {
        const char *text;
        unsigned width, height;
        bool unseen;
    } files[] = {
        { "shown 3840 2160\n", 3840, 2160, false },
        { "unseen\n", 0, 0, true },
        { "shown 1920 1080\nunseen\n", 1920, 1080, true },
        { "", 0, 0, false },
    };
    for (unsigned i = 0; i < sizeof(files) / sizeof(files[0]); i++) {
        write_file(path, files[i].text);
        struct shown_videos s = drawn_shown(dir);
        CHECK(s.width == files[i].width && s.height == files[i].height &&
                  s.unseen == files[i].unseen,
              "\"%s\": %ux%u %d", files[i].text, s.width, s.height, s.unseen);
    }
    unlink(path);

    /* in a format no GPU here has nothing is refused: a plane shows it or nothing does, a client's
     * first video later than its next ones */
    const struct {
        const char *what;
        unsigned pictures;
        bool on_plane;
        enum drawn_verdict verdict;
    } untried[] = {
        { "the first, its plane not found yet", 100, false, DRAWN_AS_DECODED },
        { "the first, on none", 101, false, DRAWN_FROM_THE_START },
        { "on its plane", 101, true, DRAWN_AS_DECODED },
        { "the next, its plane not found yet", 36, false, DRAWN_AS_DECODED },
        { "the next, on none", 37, false, DRAWN_FROM_THE_START },
    };
    for (unsigned i = 0; i < sizeof(untried) / sizeof(untried[0]); i++) {
        struct drawn_watch watch = { .for_planes_alone = true, .pictures = untried[i].pictures };
        enum drawn_verdict verdict =
            drawn_judged_at(&watch, false, (struct drawn_look){ .on_plane = untried[i].on_plane },
                            1000);
        CHECK(verdict == untried[i].verdict, "%s: %d", untried[i].what, verdict);
    }

    /* read again while pictures come faster than the files are */
    setenv("XDG_RUNTIME_DIR", dir, 1);
    struct drawn_watch playing = { 0 };
    drawn_judged(&playing, false, 3840, 2160, wrote, &(ino_t){ 7 });
    write_file(path, "shown 3840 2160\n");
    for (int picture = 0; picture < 20 && !playing.last.on_plane; picture++) {
        usleep(16000);
        drawn_judged(&playing, false, 3840, 2160, wrote, &(ino_t){ 7 });
    }
    CHECK(playing.last.on_plane, "its plane not seen at 60 pictures a second");
    unlink(path);

    /* a refusal counts for the decoder whose picture it was */
    char refused_path[sizeof(dir) + sizeof(REFUSED_FILE)];
    snprintf(refused_path, sizeof(refused_path), "%s/" REFUSED_FILE, dir);
    for (ino_t mine = 7; mine < 9; mine++) {
        char refusal[64];
        snprintf(refusal, sizeof(refusal), "%d 7\n", (int)getpid());
        write_file(refused_path, refusal);
        struct drawn_watch watch = { 0 };
        enum drawn_verdict verdict = drawn_judged(&watch, false, 3840, 2160, wrote, &mine);
        CHECK(verdict == (mine == 7 ? DRAWN_FROM_THE_START : DRAWN_AS_DECODED),
              "buffer 7 refused, %ju decoded: %d", (uintmax_t)mine, verdict);
    }
    unlink(refused_path);

    /* a letter a tenth of a second: "." on no plane, "+" on one, "u" unseen, "d" refused as a
     * texture, " " 2 s without a picture; the verdict as it ends */
    const struct {
        const char *what;
        const char *looks;
        bool linear;
        enum drawn_verdict verdict;
    } videos[] = {
        { "long before its plane", ".............................", false, DRAWN_AS_DECODED },
        { "drawn from its start", "...d", false, DRAWN_FROM_THE_START },
        { "drawn after its plane", "...++d", false, DRAWN_AS_DECODED },
        { "on its plane", "...+++++++++++++++", false, DRAWN_AS_DECODED },
        { "off it for a moment", "+++.....", false, DRAWN_AS_DECODED },
        { "off it", "+++......", false, DRAWN_OTHERWISE },
        { "taken by no plane", "+++u", false, DRAWN_OTHERWISE },
        { "linear, on no plane", "....................", true, DRAWN_AS_DECODED },
        { "linear, just on a plane", "..++++++++++++++++++++++++++++++", true, DRAWN_AS_DECODED },
        { "linear, on a plane", "..+++++++++++++++++++++++++++++++", true, DRAWN_OTHERWISE },
    };
    for (unsigned i = 0; i < sizeof(videos) / sizeof(videos[0]); i++) {
        struct drawn_watch watch = { 0 };
        int64_t now_ms = 1000;
        enum drawn_verdict verdict = DRAWN_AS_DECODED;
        for (const char *look = videos[i].looks; *look; look++, now_ms += LOOKS_MS) {
            if (*look == ' ')
                now_ms += 2000;
            else
                verdict = drawn_judged_at(&watch, videos[i].linear,
                                          (struct drawn_look){ .on_plane = *look == '+',
                                                               .unseen = *look == 'u',
                                                               .refused = *look == 'd' },
                                          now_ms);
        }
        CHECK(verdict == videos[i].verdict, "%s: %d", videos[i].what, verdict);
    }

    CHECK(!drawn_held() && !drawn_take_over(), "held before any hand-over");
    drawn_hand_over();
    CHECK(drawn_held(), "not held between the two decoders");
    CHECK(drawn_take_over() && drawn_held(), "not taken over");
    CHECK(!drawn_take_over(), "taken over twice");
    drawn_release();
    CHECK(!drawn_held(), "held after the last decoder");
    rmdir(dir);
    return unit_report("drawn");
}
