/* The driver's share of the box's memory: its buffers are in no process's own, so nothing else
 * stops a client that never gives a surface back, and a box without memory does not even reset. */
#ifndef VAAPI_MEMORY_H
#define VAAPI_MEMORY_H

#include <stdbool.h>
#include <stddef.h>

/* in megabytes, in place of the bound worked out */
#define MEMORY_ENV "TVB_VA_MEMORY"
#define MEMORY_KEY "memory"

/* the smaller of half the box's memory and three of the largest plays */
size_t memory_bound(size_t box_memory);
/* false, and nothing taken, past the bound */
bool memory_take(size_t size);
void memory_give(size_t size);

#endif
