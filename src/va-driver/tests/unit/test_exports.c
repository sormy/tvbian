/* surface.c: what an export hands out: a client that keeps its first export finds each picture
 * there; one that exports each picture gets the engine's own buffer. */
#define _GNU_SOURCE
#include <drm_fourcc.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <va/va_drmcommon.h>

#include "../../src/driver.h"
#include "unit.h"

#define WIDTH 64
#define HEIGHT 32
#define PICTURE_SIZE (WIDTH * HEIGHT * 3 / 2)

static struct driver drv;
static struct VADriverContext ctx = { .pDriverData = &drv };
static struct VADriverVTable vt;
static const struct backend lending = { .lends_pictures = true };
static const struct backend keeping = { .lends_pictures = false };

static ino_t inode_of(int fd)
{
    struct stat st;
    return fstat(fd, &st) ? 0 : st.st_ino;
}

static void close_picture(struct engine_picture *p)
{
    close(p->fds[0]);
    free(p);
}

/* the surface decoded into again: a picture of one value, in a buffer of the engine's */
static ino_t decode(VASurfaceID id, uint8_t value)
{
    struct surface *s = handle_get(&drv, &drv.surfaces, id);
    struct engine_picture *p = calloc(1, sizeof(*p));
    *p = (struct engine_picture){ .drm_format = DRM_FORMAT_NV12, .width = WIDTH, .height = HEIGHT,
                                  .num_objects = 1, .fds = { memfd_create("picture", 0), -1 },
                                  .sizes = { PICTURE_SIZE }, .plane_offset = { 0, WIDTH * HEIGHT },
                                  .plane_pitch = { WIDTH, WIDTH }, .release = close_picture };
    uint8_t pixels[PICTURE_SIZE];
    memset(pixels, value, sizeof(pixels));
    CHECK(write(p->fds[0], pixels, sizeof(pixels)) == sizeof(pixels), "write");
    surface_bind_picture(s, NULL);
    s->begun++;
    s->delivered = false;
    surface_drop_replaced_backing(&drv, s);
    ino_t buffer = inode_of(p->fds[0]);
    surface_bind_picture(s, p);
    return buffer;
}

/* the memory the surface is exported in, holding the value */
static ino_t export(VASurfaceID id, uint8_t value)
{
    VADRMPRIMESurfaceDescriptor d;
    VAStatus status = vt.vaExportSurfaceHandle(&ctx, id, VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME_2,
                                               VA_EXPORT_SURFACE_COMPOSED_LAYERS, &d);
    CHECK(status == VA_STATUS_SUCCESS, "status %d", status);
    if (status != VA_STATUS_SUCCESS)
        return 0;
    ino_t memory = inode_of(d.objects[0].fd);
    uint8_t *map = mmap(NULL, d.objects[0].size, PROT_READ, MAP_SHARED, d.objects[0].fd, 0);
    CHECK(map != MAP_FAILED && map[0] == value, "holds %d, wanted %d",
          map == MAP_FAILED ? -1 : map[0], value);
    if (map != MAP_FAILED)
        munmap(map, d.objects[0].size);
    close(d.objects[0].fd);
    return memory;
}

static void new_client(const struct backend *engine, VASurfaceID *ids, unsigned count)
{
    drv.exports_each_picture = false;
    surface_set_engine(engine);
    vt.vaCreateSurfaces(&ctx, WIDTH, HEIGHT, VA_RT_FORMAT_YUV420, count, ids);
}

static void test_exported_once(void)
{
    VASurfaceID ids[2];
    new_client(&lending, ids, 2);
    decode(ids[0], 1);
    ino_t kept = export(ids[0], 1);
    decode(ids[1], 2);
    CHECK(export(ids[1], 2) != kept, "two surfaces in one memory");
    CHECK(export(ids[0], 1) == kept, "the same picture moved");
    CHECK(!drv.exports_each_picture, "switched by the same picture's export");
}

static void test_exported_each(void)
{
    VASurfaceID ids[2];
    new_client(&lending, ids, 2);
    decode(ids[0], 1);
    export(ids[0], 1);
    decode(ids[0], 2);
    export(ids[0], 2);
    CHECK(drv.exports_each_picture, "not switched by a later picture's export");
    for (uint8_t value = 3; value < 6; value++) {
        ino_t buffer = decode(ids[value % 2], value);
        CHECK(export(ids[value % 2], value) == buffer, "picture %d copied", value);
        CHECK(export(ids[value % 2], value) == buffer, "picture %d moved", value);
    }
}

static void test_exported_before_its_picture(void)
{
    VASurfaceID ids[2];
    new_client(&lending, ids, 2);
    ino_t kept = export(ids[1], 0);
    drv.exports_each_picture = true;
    decode(ids[1], 7);
    CHECK(export(ids[1], 7) == kept, "a pool's memory changed");
}

static void test_engine_that_lends_none(void)
{
    VASurfaceID id;
    new_client(&keeping, &id, 1);
    decode(id, 1);
    ino_t kept = export(id, 1);
    decode(id, 2);
    export(id, 2);
    decode(id, 3);
    CHECK(export(id, 3) == kept, "memory changed");
}

int main(void)
{
    pthread_mutexattr_t recursive;
    pthread_mutexattr_init(&recursive);
    pthread_mutexattr_settype(&recursive, PTHREAD_MUTEX_RECURSIVE);
    pthread_mutex_init(&drv.lock, &recursive);
    ctx.vtable = &vt;
    surface_vtable(&vt);
    test_exported_once();
    test_exported_each();
    test_exported_before_its_picture();
    test_engine_that_lends_none();
    return unit_report("exports");
}
