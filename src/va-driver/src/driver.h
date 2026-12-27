#ifndef VAAPI_DRIVER_H
#define VAAPI_DRIVER_H

#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>

#include <va/va.h>
#include <va/va_backend.h>
#include <va/va_vpp.h>

#include "bitstream.h"
#include "drawn.h"

#define MAX_SLICES 512

#define CODED_BUFFER_SIZE (4 << 20)

/* room for one compressed picture: a byte a pixel, and never less than CODED_BUFFER_SIZE */
static inline size_t coded_buffer_size(unsigned width, unsigned height)
{
    size_t area = (size_t)width * height;
    return area > CODED_BUFFER_SIZE ? area : CODED_BUFFER_SIZE;
}

enum codec_kind {
    CODEC_H264,
    CODEC_HEVC,
    CODEC_VP9,
    CODEC_VP8,
    CODEC_MPEG2,
    CODEC_JPEG,
    /* H.263 too, as MPEG-4's short header */
    CODEC_MPEG4,
    CODEC_VC1,
};

struct surface;

struct va_buffer {
    VABufferType type;
    unsigned element_size;
    unsigned num_elements;
    void *data;
    size_t bytes;
    /* a derived image's buffer: the surface's own memory, not freed with the buffer */
    struct surface *derived_from;
    /* derived from a surface still without memory, and never read or written through */
    bool untouched;
};

struct slice {
    const void *param;
    const uint8_t *data;
    size_t size;
};

/* The buffers one vaBeginPicture..vaEndPicture delivered. */
struct picture {
    const void *picture_param;
    const void *iq_matrix;
    const void *huffman_table;
    const void *probabilities;
    /* VC-1's bitplanes, a nibble a macroblock */
    const uint8_t *bitplane;
    size_t bitplane_size;
    /* processing asked of the decode itself: its scaling */
    const VAProcPipelineParameterBuffer *pipeline;
    struct slice slices[MAX_SLICES];
    unsigned num_slices;
};

/* What a rebuilt access unit tells the driver beyond its bytes. */
struct packet_info {
    /* a picture the decoder keeps as a reference but never outputs */
    bool hidden;
    /* predicted from earlier pictures: an engine that lost its references cannot decode it */
    bool predicted;
    /* no decoder starts at it: H.264 but for an I or IDR picture, HEVC but for an IRAP one */
    bool needs_earlier;
    /* the client flushed: the references a decoder keeps by itself are from elsewhere in the stream */
    bool jumped;
    /* carries no sequence header: an engine learns no picture size from it */
    bool headerless;
    /* predicted from a picture either side: an engine holding fewer than two cannot decode it */
    bool bidirectional;
};

#define SENT_PICTURES 32

/* The last pictures sent. After a client's flush, which VA has no call for, none is among the
 * references it lists: it has none, or stand-ins it made for those it never got. */
struct sent_pictures {
    VASurfaceID ids[SENT_PICTURES];
    int32_t order_counts[SENT_PICTURES];
    unsigned count;
};

void add_sent(struct sent_pictures *sent, VASurfaceID id, int32_t order_count);
bool was_sent(const struct sent_pictures *sent, VASurfaceID id, int32_t order_count);

/* A codec's VA parameter buffers turned back into the bitstream an engine takes. */
struct codec {
    enum codec_kind kind;
    size_t state_size;
    int (*build_packet)(void *state, const struct picture *pic, struct annexb *out,
                        struct packet_info *info);
    /* what the state holds beyond itself; NULL where nothing */
    void (*free_state)(void *state);
    /* the engine was drained or reset: every header goes out again; NULL where each picture
     * carries its own */
    void (*restart)(void *state);
    /* says in the packet that the client jumped to it; NULL where the codec cannot, and the decoder
     * begins a new session */
    void (*mark_jump)(struct annexb *packet);
    /* a picture that begins the stream anew; NULL where none is told from the rest */
    bool (*is_key)(const struct picture *pic);
};

extern const struct codec codec_h264, codec_hevc, codec_vp9, codec_vp8, codec_mpeg2, codec_jpeg,
    codec_mpeg4, codec_vc1;

/* a hidden VP9 frame and the header that shows it, in one packet: a decoder that outputs shown frames
 * alone gives this one too, for a client that shows its surface later. -ENOENT where no later frame
 * can refer to it */
int vp9_show_hidden(const struct annexb *frame, struct annexb *out);

#define MPEG4_MATRIX_SIZE 64
/* ISO/IEC 14496-2's default quantiser matrices, in zigzag scan order */
extern const uint8_t mpeg4_default_intra[MPEG4_MATRIX_SIZE], mpeg4_default_non_intra[MPEG4_MATRIX_SIZE];

/* A profile and entrypoint an engine takes, up to the largest picture measured right; 0 for no
 * limit. */
struct offer {
    VAProfile profile;
    VAEntrypoint entrypoint;
    unsigned max_width;
    unsigned max_height;
    unsigned max_pixels;
    /* an encoder's VA_RC_*, as the engine takes them */
    unsigned rate_controls;
};

struct config {
    const struct offer *offer;
    const struct codec *codec;
    unsigned rt_format;
    unsigned rate_control;
};

/* an experiment: every picture an engine can write as AFBC so, for a display plane, whatever the
 * client listed */
#define AFBC_ENV "TVB_VA_AFBC"
#define AFBC_KEY "afbc"
/* set for a client that starts its decoder anew after a decode fails, as our Chromium does */
#define RESTARTS_ENV "TVB_VA_RESTARTS"
#define RESTARTS_KEY "restarts"
/* the setting, unless a stream captures the screen: a GPU composites a capture, and it cannot
 * read AFBC */
bool afbc_chosen(void);

/* AFBC's header row stride, in 64-pixel groups of 16x16 blocks, at a 4:2:0 block's bits a pixel:
 * the pitch a display and a GPU import take */
#define AFBC_HDR_ALIGN 64
#define AFBC_8_BITS 12
#define AFBC_10_BITS 15
static inline unsigned afbc_pitch(unsigned width, bool ten_bit)
{
    unsigned stride = (width + AFBC_HDR_ALIGN - 1) / AFBC_HDR_ALIGN * AFBC_HDR_ALIGN;
    return stride * (ten_bit ? AFBC_10_BITS : AFBC_8_BITS) / 8;
}

/* NV12's two, or three where a decoder writes Y, U and V apart */
#define PICTURE_PLANES 3

/* A decoded picture in an engine's dma-bufs, held by a surface until given back. */
struct engine_picture {
    uint32_t drm_format;
    uint64_t modifier;
    unsigned width;
    unsigned height;
    unsigned num_objects;
    int fds[PICTURE_PLANES];
    size_t sizes[PICTURE_PLANES];
    /* mapped by the engine for as long as it lends the picture; NULL where it maps none */
    const uint8_t *maps[PICTURE_PLANES];
    unsigned plane_object[PICTURE_PLANES];
    unsigned plane_offset[PICTURE_PLANES];
    unsigned plane_pitch[PICTURE_PLANES];
    /* rows the picture starts down its buffer, in AFBC */
    unsigned top_offset;
    void (*release)(struct engine_picture *picture);
    void *engine_data;
};

/* Memory a surface owns from creation: allocated, or imported from the client. */
struct backing {
    int fd;
    size_t size;
    bool allocated;
    /* mapped on first use: a picture the engine decodes into is seldom read by the CPU */
    uint8_t *map;
    unsigned pitch;
    unsigned chroma_offset;
    /* an engine's compressed layout, lent as the surface's memory; 0 for linear */
    uint64_t modifier;
    unsigned top_offset;
    /* brought by the client, which looks for each picture there */
    bool imported;
};

/* Where a surface's planes lie in memory of its own. */
/* a plane the GPU imports: Panfrost takes a linear pitch and plane offset of whole 64 bytes */
#define GPU_PLANE_ALIGN 64

struct backing_layout {
    unsigned pitch;
    unsigned chroma_offset;
    size_t size;
    uint64_t modifier;
    /* rows the picture starts down its memory, in AFBC */
    unsigned top_offset;
    /* by dmabuf_alloc, not lent by an engine */
    bool allocated;
};

struct surface {
    unsigned width;
    unsigned height;
    uint32_t fourcc;
    /* bound late: exported as is while the surface has no backing of its own */
    struct engine_picture *picture;
    struct backing *backing;
    /* the client sees its memory: exported once, or through the derived images still open */
    bool exported;
    unsigned images;
    /* the picture it was last exported with, by its begun; 0 for none */
    unsigned exported_picture;
    /* exported before it had a picture: the client keeps that memory for the later ones */
    bool exported_empty;
    /* the client sees the engine's own buffer, so its picture is not copied out under it */
    bool picture_exported;
    bool submitted;
    /* pictures begun on it: a stamp tells one due from before it was reused */
    unsigned begun;
    /* its place in the order its engine hands pictures out, where the engine keeps one */
    uint64_t out_order;
    /* its picture came, held as is or copied into its own memory */
    bool delivered;
    /* its picture came out of the engine with errors: shown, and reported at its sync */
    bool damaged;
    bool hidden;
    /* the context its picture is due from, while that context lives */
    struct context *context;
    /* the modifiers the client listed at creation, of those an engine writes */
    bool takes_linear;
    bool takes_compressed;
    /* the engine's layout for its first memory; size 0 where it has none */
    struct backing_layout planned;
};

/* What a client's encode parameters ask, whatever the codec. */
struct encode_params {
    enum codec_kind codec;
    VAProfile profile;
    unsigned width;
    unsigned height;
    unsigned frame_rate_num;
    unsigned frame_rate_den;
    unsigned bit_rate;
    unsigned target_percent;
    unsigned rate_control;
    int qp;
    unsigned intra_period;
    unsigned jpeg_quality;
};

struct encode_state;

struct context {
    const struct config *config;
    VASurfaceID target;
    unsigned width;
    unsigned height;
    int num_targets;
    /* the size the decoder scales its pictures to; 0 for the stream's own */
    unsigned scaled_width;
    unsigned scaled_height;
    /* every render target listed the compressed modifier at creation */
    bool targets_take_compressed;
    /* its decoder writes AFBC */
    bool compressed;
    /* pictures since the last key frame */
    unsigned since_key;
    /* its client draws the video itself: linear, and AFBC held off meanwhile */
    bool drawn;
    struct drawn_watch drawn_watch;
    /* its client starts another decoder where one fails, and gets AFBC by the switch */
    bool restarts;
    struct picture pic;
    /* the slice parameters the next slice data buffer belongs to */
    const struct va_buffer *slice_params;
    void *codec_state;
    struct annexb bitstream;
    /* what the codec told of the packet in bitstream */
    struct packet_info packet;
    void *engine;
    struct encode_state *encode;
    /* VAAPI_CAPTURE: every buffer rendered, for the rebuild tests to replay */
    FILE *capture;
};

/* Handles are indices + 1 into a growing table of one object kind. */
struct handle_table {
    void **items;
    unsigned capacity;
};

struct driver;

/* One engine behind the front end: it decodes access units into its own buffers, or encodes. */
struct backend {
    const char *name;
    /* a test engine: used only when named */
    bool named_only;
    /* in vaInitialize, so device nodes are open before a browser's sandbox closes; sets the
     * driver's offers, as the engine reports them, and fails where it finds none */
    int (*init)(struct driver *drv);
    void (*uninit)(struct driver *drv);
    int (*decoder_open)(struct driver *drv, struct context *ctx);
    /* hands each decoded picture to surface_bind_picture() on the surface it decoded */
    int (*decode)(struct driver *drv, struct context *ctx, const struct annexb *au);
    /* the codecs it decodes scaled, by 1 << codec_kind, and the factors it takes */
    uint32_t scaled_codecs;
    unsigned max_scale_factor;
    /* a stateless engine takes VA's parameters as they are, in place of decode() */
    int (*decode_picture)(struct driver *drv, struct context *ctx, const struct picture *pic);
    void (*decoder_close)(struct context *ctx);
    /* a whole picture into a surface's own memory by the engine's copier; NULL or -ENOTSUP for
     * the CPU's */
    int (*copy_picture)(const struct engine_picture *picture, struct backing *dst,
                        uint32_t fourcc, unsigned width, unsigned height);
    /* decodes into a surface's own memory, which then holds the engine's data past the picture */
    bool decodes_into_backing;
    /* a surface's pictures land in the same engine memory each time, so it exports as it is */
    bool pictures_stay_with_surface;
    /* a picture may go out in the engine's own buffer to a client that exports each */
    bool lends_pictures;
    /* its 10-bit pictures are NV15, which one layer of a P010 surface is exported as */
    bool packs_ten_bit;
    /* a new surface's layout as the engine writes the profile the client last set up to decode,
     * so its pictures land in place even in memory the client sees; false where none */
    bool (*plan_layout)(const struct driver *drv, uint32_t fourcc, unsigned width, unsigned height,
                        struct backing_layout *out);
    /* memory of a decoder's the surface's pictures will decode into, lent as its own before its
     * first picture; NULL, or negative where none */
    int (*lend_backing)(struct driver *drv, VASurfaceID id, struct surface *s);
    /* a picture an engine still holds: what is out taken, and on the last call waited for and
     * drained; NULL where vaEndPicture always has it */
    int (*sync)(struct driver *drv, struct context *ctx, VASurfaceID id, bool last);
    /* the rate controls its video encoders take, VA_RC_* */
    int (*encoder_open)(struct driver *drv, struct context *ctx, const struct encode_params *p);
    int (*encode)(struct context *ctx, struct surface *input, bool idr, struct annexb *packet);
    void (*encoder_close)(struct context *ctx);
};

struct driver {
    pthread_mutex_t lock;
    /* the client's node of the GPU that takes the pictures; -1 where it opened none */
    int render_fd;
    const struct backend *backend;
    /* the backend's offers, narrowed by its init to what this SoC takes */
    const struct offer *offers;
    unsigned num_offers;
    /* a compressed layout the engine writes and this device's GPU samples; 0 where none */
    uint64_t compressed_modifier;
    /* and its 10-bit pictures', where they have another */
    uint64_t compressed_modifier_10bit;
    struct handle_table configs;
    struct handle_table surfaces;
    struct handle_table contexts;
    struct handle_table buffers;
    struct handle_table images;
    /* the last slice data freed: each picture's is large, and new memory is faulted in page by page */
    struct va_buffer spare_slice_data;
    /* a surface was exported: a client may take its layout for every surface's */
    bool layout_seen;
    /* a surface was exported again for a later picture: the client reads each export, so a picture
     * goes out in the engine's own buffer */
    bool exports_each_picture;
    /* the profile of the newest config if it decodes, which surfaces made next are for; none after
     * an encode or video-processing config, whose surfaces a decoder's layout would not suit */
    VAProfile decoding;
    /* the switch as that decoder found it: its surfaces are laid out as it decodes */
    bool afbc;
};

#define DRIVER(ctx) ((struct driver *)(ctx)->pDriverData)

void *handle_get(struct driver *drv, const struct handle_table *t, VAGenericID id);
VAGenericID handle_add(struct driver *drv, struct handle_table *t, void *item);
void *handle_take(struct driver *drv, struct handle_table *t, VAGenericID id);
/* without the lock: for a backend inside vaEndPicture, which holds it */
struct surface *surface_of(struct driver *drv, VASurfaceID id);

/* backend.c: the family's engine, or a test engine named in VAAPI_ENGINE */
/* the first engine whose init finds hardware to offer, initialised; NULL for none */
const struct backend *backend_open(struct driver *drv);

/* driver.c */
const struct codec *codec_of(VAProfile profile);

/* picture.c: a capture is a run of records, each buffer's followed by its bytes */
enum capture_kind { CAPTURE_BUFFER, CAPTURE_END_PICTURE };

struct capture_record {
    uint32_t kind;
    /* the buffer's type; at a picture's end, its profile */
    uint32_t type;
    uint32_t element_size;
    uint32_t num_elements;
};

VAStatus picture_add_buffer(struct context *c, const struct va_buffer *b);
FILE *picture_capture_open(void);
void picture_capture_buffer(FILE *capture, const struct va_buffer *b);
void picture_capture_end(FILE *capture, VAProfile profile);

/* surface.c */
uint32_t surface_fourcc_of(unsigned rt_format);
/* the client's GPU reads its linear pictures */
bool surface_gpu_draws(VADriverContextP ctx, unsigned rt_format);
/* the family's engine, whose layout and copier surfaces use */
void surface_set_engine(const struct backend *backend);
int surface_ensure_backing(struct surface *s);
void surface_wait_writes(const struct surface *s);
void surface_wait_idle(const struct surface *s);
/* fd, laid out so, as the surface's own memory: the surface's to close from then on */
int surface_adopt_backing(struct surface *s, int fd, const struct backing_layout *layout);
/* memory of its own the client has not seen, given up so an engine's buffer can stand in */
void surface_drop_unseen_backing(struct surface *s);
/* the same, and memory seen by a client that exports each picture */
void surface_drop_replaced_backing(const struct driver *drv, struct surface *s);
/* its picture decoded straight into its own memory */
void surface_mark_decoded(struct surface *s);
/* a picture lost: black, marked damaged, so that a client reads neither a failure nor what the
 * surface held before; false where its memory is compressed and cannot be painted */
bool surface_give_up(struct surface *s);
/* each picture still pending in the context, lost to its engine's reset */
void surfaces_give_up(struct driver *drv, const struct context *c);

/* the picture in hand, rebuilt for a decoder that parses the stream itself, a client's jump marked;
 * once more where decode answers -ERESTART, for a new session wants the headers again */
int send_as_packet(struct driver *drv, struct context *c, const struct backend *parser);
uint64_t monotonic_ms(void);
/* counted against the driver's share of memory until dmabuf_free: -1 and ENOMEM past it */
int dmabuf_alloc(size_t size);
void dmabuf_free(int fd, size_t size);
/* the memory mapped for the CPU; NULL where it cannot be */
uint8_t *backing_map(struct backing *b);
int surface_bind_picture(struct surface *s, struct engine_picture *picture);
void surface_free(struct surface *s);
/* src's picture from its top left into dst's own memory, as dst's format, at dst's size */
VAStatus surface_convert(VADriverContextP ctx, VASurfaceID src_id, VASurfaceID dst_id);
void surface_vtable(struct VADriverVTable *vt);

/* vpp.c: a picture converted to another surface's format, at its own size */
extern const struct offer video_proc_offer;
bool is_video_proc(VAEntrypoint entrypoint);
VAStatus vpp_end_picture(VADriverContextP ctx, struct context *c);
void vpp_vtable(struct VADriverVTableVPP *vt);

/* encode.c */
bool is_encode(VAEntrypoint entrypoint);
unsigned encode_attribute(const struct backend *b, const struct config *config,
                          VAConfigAttribType type);
VAStatus encode_render(struct driver *drv, struct context *ctx, const struct va_buffer *b);
VAStatus encode_end_picture(struct driver *drv, struct context *ctx);
void encode_free(struct driver *drv, struct context *ctx);
size_t coded_buffer_bytes(unsigned size);
void coded_buffer_init(struct va_buffer *b);

#endif
