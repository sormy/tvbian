/* memory.c: at the bound, a byte past it, given back; the bound of a small and a large box. */
#include <stdlib.h>

#include "../../src/memory.h"
#include "unit.h"

#define MEGABYTE ((size_t)1 << 20)
#define BOUND_MB 10

int main(void)
{
    setenv(MEMORY_ENV, "10", 1);
    CHECK(!memory_take(BOUND_MB * MEGABYTE + 1), "one buffer a byte past the bound");
    CHECK(memory_take(BOUND_MB * MEGABYTE), "one buffer at the bound");
    CHECK(!memory_take(1), "a byte past the bound");
    memory_give(MEGABYTE);
    CHECK(memory_take(MEGABYTE), "what was given back");
    CHECK(!memory_take(1), "a byte past it again");

    CHECK(memory_bound(2048 * MEGABYTE) == 1024 * MEGABYTE, "half of a 2 GB box");
    CHECK(memory_bound(8192 * MEGABYTE) == 1536 * MEGABYTE, "three plays of a larger one");
    return unit_report("memory");
}
