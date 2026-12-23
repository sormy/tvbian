#include "memory.h"

#include <pthread.h>
#include <stdlib.h>
#include <unistd.h>

#include "settings.h"

#define MEGABYTE ((size_t)1 << 20)
/* linear 4K H.264 in Chromium, 42 buffers of it, its compositor's among them: 521 MB on the RK3528 */
#define LARGEST_PLAY (512 * MEGABYTE)
#define PLAYS 3

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static size_t bound, taken;

size_t memory_bound(size_t box_memory)
{
    size_t half = box_memory / 2;
    return half < PLAYS * LARGEST_PLAY ? half : PLAYS * LARGEST_PLAY;
}

static size_t chosen_bound(void)
{
    const char *megabytes = setting(MEMORY_ENV, MEMORY_KEY);
    size_t chosen = megabytes ? strtoul(megabytes, NULL, 10) : 0;
    if (chosen)
        return chosen * MEGABYTE;
    return memory_bound((size_t)sysconf(_SC_PHYS_PAGES) * (size_t)sysconf(_SC_PAGESIZE));
}

bool memory_take(size_t size)
{
    pthread_mutex_lock(&lock);
    if (!bound)
        bound = chosen_bound();
    bool fits = size <= bound && taken <= bound - size;
    if (fits)
        taken += size;
    pthread_mutex_unlock(&lock);
    return fits;
}

void memory_give(size_t size)
{
    pthread_mutex_lock(&lock);
    taken -= size;
    pthread_mutex_unlock(&lock);
}
