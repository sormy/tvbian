"""Debian's arm64 Chromium on GLES 2, with video on Wayland overlays: patch.py CHROMIUM PATCHED.
Each site is found from anchors that survive a rebuild (strings, a feature's name, instruction shapes) and must be
found exactly once, or nothing is written.
1. The GPU probe asks for its ES context without the ES 2.0 fallback: load its attributes from a constant identical
   but for allow_es_version_fallback.
2. ANGLE's per-stage sampler limit: a vertex stage with none counts the fragment's; Mesa still checks its own.
3. WaylandOverlayManager::CanHandleCandidate refuses any candidate with a clip_rect: a code cave refuses it only when
   the clip, grown by 0.01 px of rounding, does not hold the display_rect (0001-viz-... is the upstream form).
4. No AV1 unless the hardware decodes it: IsDefaultDecoderSupportedVideoType, which RenderMediaClient asks once the
   GPU's decoders have declined, answers false for VideoCodec::kAV1, so sites serve a codec the hardware decodes.
5. Overlays with fractional scaling: WaylandConnection::ShouldUseOverlayDelegation, inlined, refuses delegation
   when wp_fractional_scale_manager_v1 is bound; without it the page renders at the output's scale.
6. CanHandleCandidate's last check refuses a display_rect off whole pixels, as at a fractional scale: accept it;
   the subsurface lands on whole logical pixels.
7. OverlayCandidateFactory::FromDrawQuadResource refuses a quad with rounded corners where the strategy cannot mask
   (kFailMaskFilterNotSupported), so a page's rounded video is composited: take it square instead, as a plane shows it.
8. Skia's GrGLOpsRenderPass::onBindPipeline bounds a draw by the whole render target, so an unscissored draw turns the
   scissor off and a tiler such as lima renders every tile for a 59x28 change: bound it by the pass's content bounds.
9. Viz's overlay prioritisation drops a candidate whose modelled power gain is below 0, as a video composited by a
   slow GPU after a stuttering start is, and it never climbs back: OverlayProcessorUsingStrategy's constructor
   leaves damage_rate_threshold off; changing_threshold still keeps a still quad off the planes.
10. A muted video renders its audio into a null sink, whose clock is a timer: a 60 fps video then shows a frame twice
   and skips the next. AudioRendererImpl's constructor starts render_muted_audio_ true, so a muted video keeps its
   real sink at volume 0 and the sink's clock.
11. V4L2StatefulVideoDecoder::Decode answers HEVC NOTIMPLEMENTED with kUnsupportedCodec: queue it in whole frames,
   as every codec but H.264 is, which a stateful decoder takes. Those get 2 input buffers, refilled only as a picture
   comes out, so a decoder holding two back for reordering waits for good: give them 8.
12. A video whose decode fails after its first frame is given up (DecoderStream<video>::OnDecodeDone): select a new
   decoder instead, as for a new stream; the VA driver fails a key frame to change layout. The new decoder starts from
   the last key frame, which DecoderStream now holds with up to 119 frames after it, or else from the next.
13. VP9Decoder::Decode takes a frame its parser refuses as fatal; before the first key frame, skip one that is none.
14. OverlayCandidateFactory::FromTextureQuad cuts a clipped candidate to its visible part, which a plane can show, only
   for protected video: cut every one, or CanHandleCandidate refuses a video a pixel out of view.
15. cc draws nothing that lies wholly behind an opaque layer, yet counts its damage: a page animating behind its
   full-screen video redraws the screen for nothing. DamageTracker::UpdateDamageTracking drops such damage.
16. PlatformVideoFramePool::OnFrameReleased reuses a frame only in the format the pool asked for, yet the VA driver may
   answer 10 bits in NV12: each frame then stays allocated. Reuse one whose lines are as long as the pool's, too.
17. DirectRenderer::DrawFrame draws every helper pass, then skips the root pass, their reader, if it has no damage, as
   beside a video on a plane: the passes pile up in the GPU driver's open job. Skip them with it; one that changed is
   drawn whole when it is next read.
18. A V4L2 decoder that gives its session up fails both queues, and poll() answers POLLERR alone, which
   V4L2StatefulVideoDecoder ignores: the video stands still. Look at the queues then too, and fail a decode still
   waiting, or the next, so that 12 selects a new decoder.
19. Blink has a scaled element's layers drawn into a picture of their own first, against seams between them. Where it and
   all their edges lie on whole pixels none can show: leave that picture out, a whole screen for each step of a glow.
20. FFmpegH264ToAnnexBBitstreamConverter sends a file's parameter sets once, with its first packet, so the decoder 12
   selects cannot start at a later key frame: send them with each, as with H.265.
"""

import mmap
import shutil
import struct
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from typing import NoReturn

import numpy as np
import numpy.typing as npt
from elftools.elf.elffile import ELFFile
from elftools.elf.sections import Section

Words = npt.NDArray[np.int64]
Instructions = npt.NDArray[np.uint32]
Patches = dict[int, tuple[int, int]]  # pc: (instruction, replacement)

NOP, RET, PACIASP, BR_X16 = 0xD503201F, 0xD65F03C0, 0xD503233F, 0xD61F0200
MOV_W0_1, MOV_W1_1 = 0x52800020, 0x52800021
MOV_W8_ONE_HUNDREDTH_LOW, MOVK_W8_ONE_HUNDREDTH_HIGH, FMOV_S0_W8 = (
    0x529AE148,
    0x72A78468,
    0x1E270100,
)
MOV_W0_WZR = 0x2A1F03E0
AUTIASP, MOV_X0_X19, MOV_W0_2 = 0xD50323BF, 0xAA1303E0, 0x52800040
MOV_W8_ERROR_STATE = 0x528000C8  # mov w8, #State::kStateError
MOV_W8_REINITIALIZING, MOV_W9_REINITIALIZING = 0x52800088, 0x52800089  # kStateReinitializingDecoder
ADD_X0_X19, ADD_X0_X0, ADD_X1 = 0x91000260, 0x91000000, 0x91000001
LDR_X8_X21_PRE, STR_WZR_X21, STRB_WZR_X21 = 0xF8400EA8, 0xB90002BF, 0x390002BF
STR_WZR_X19, STRB_WZR_X19 = 0xB900027F, 0x3900027F
STR_W8_STATE = 0xB9002268  # str w8, [x19, #0x20]
CMP_W0_1, CMP_W0_2 = 0x7100041F, 0x7100081F
LDR_W8_X19, LDR_W8_VP9_STATE = 0xB9400268, 0xB9400A68  # ldr w8, [x19, #8]
CBZ_W8_THREE_ON = 0x34000068  # cbz w8, three words on: a key frame's type is 0
CBNZ_W0 = 0x35000000
# OnBuffersReady's inlined Decode(): a frame saved for the next decoder until this one's first picture
SAVE_FRAME = [
    (0xFFC003FF, 0x39400268),  # ldrb w8, [x19, #decoder_produced_a_frame_]
    (0xFFC003E0, 0xF90003E0),  # str xBuffer, [sp, #]
    (0xFFFFFFFF, 0x37000088),  # tbnz w8, #0, .+16
    (0xFFC003FF, ADD_X0_X19),  # add x0, x19, #pending_buffers_
    (0xFFC003FF, 0x910003E1),  # add x1, sp, #
    (0xFC000000, 0x94000000),  # bl circular_deque::push_back
]
LDRB_W8_X19_MASK, LDRB_W8_X19, TBNZ_W8_BIT1 = 0xFFC003FF, 0x39400268, 0x37080008
LDR_X0_X19, LDR_X1_X19, LDR_X2_X19, LDR_X8_X19 = 0xF9400260, 0xF9400261, 0xF9400262, 0xF9400268
PUSH_FRAME, POP_FRAME = 0xA9BF7BFD, 0xA8C17BFD  # stp|ldp x29, x30 on the stack
STP_ZEROS_X0, STP_ZEROS_X0_16 = 0xA9007C1F, 0xA9017C1F  # stp xzr, xzr, [x0|x0, #16]
SUB_X8_1, CMP_X8 = 0xD1000508, 0xF100011F
# OnDecodeOutputReady: the frames saved are dropped at a decoder's first picture
FIRST_PICTURE = [
    (0xFFC003FF, 0x39400288),  # ldrb w8, [x20, #decoder_produced_a_frame_]
    (0xFFF8001F, 0x37000008),  # tbnz w8, #0, past them
    (0xFFFFFFFF, 0x52800028),  # mov w8, #1
    (0xFFC003FF, 0x91000280),  # add x0, x20, #decoder_selector_
    (0xFFC003FF, 0x39000288),  # strb w8, [x20, #decoder_produced_a_frame_]
    (0xFC000000, 0x94000000),  # bl DecoderSelector::FinalizeDecoderSelection
]
FALLBACK_TAKEN = [  # a frame of an earlier decoder goes to this one, and is counted
    (0xFFC003FF, 0xF9000268),  # str x8, [x19, #fallback_buffers_' begin]
    (0xFC000000, 0x94000000),
    (0xFFC003FF, 0xB9400268),  # ldr w8, [x19, #fallback_buffers_being_decoded_]
]
LDR_X1_X20, LDR_X8_X20, LDR_X9_X20, LDR_W10_X20 = 0xF9400281, 0xF9400288, 0xF9400289, 0xB940028A
STR_X8_X19 = 0xF9000268
CMP_X8_X9, CCMP_W10_0_EQ = 0xEB09011F, 0x7A400940  # ccmp w10, #0, #0, eq
MOV_X21_X19, MOV_X19_X20, MOV_X19_X21 = 0xAA1303F5, 0xAA1403F3, 0xAA1503F3
TBZ_W8_THREE_ON = 0x36000068  # tbz w8, #0, .+12
B_LO_TWO_ON = 0x54000043  # b.lo .+8
CBZ_X8_TWO_ON = 0xB4000048  # cbz x8, .+8
ADD_X1_X19 = 0x91000261
HS = 0x2
# a key frame and the 2 s after it, in which the VA driver may learn that Chromium draws the video
FRAMES_HELD = 120
CBZ_MASK, CBZ_W8 = 0xFF00001F, 0x34000008
TBNZ_BIT0_MASK, TBNZ_BIT0 = 0xFFF80000, 0x37000000  # tbnz wN, #0
MOV_W8_HARDWARE_PROTECTION = 0x52800068  # mov w8, #OverlayPriorityHint::kHardwareProtection
CLIP_TEST_REACH = 8  # words from the call of FromDrawQuadResource to the test of requires_overlay
B_GT = 0x5400000C
MOV_X0, MOV_W2 = 0xAA0003E0, 0x52800002
LABEL_REACH, PARSER_REACH = 40, 1200
MOV_W0_MASK_FILTER_NOT_SUPPORTED = (
    0x528001E0  # mov w0, #CandidateStatus::kFailMaskFilterNotSupported
)
CMP_W8_1 = 0x7100051F
LDR_X8_DIMENSIONS = 0xF9405908  # ldr x8, [x8, #0xb0]: the render target's width and height
STP_PIPELINE_BOUNDS = 0xA988A29F  # stp xzr, x8, [x20, #0x88]!: {0, 0, width, height}
STR_Q0_PIPELINE_BOUNDS = 0x3C888E80  # str q0, [x20, #0x88]!
MOV_X20_MASK, MOV_X20 = 0xFFE0FFFF, 0xAA0003F4  # mov x20, xN: the pass, as the bounds' base
LDR_X0_GPU, LDR_W4_ORIGIN, LDRB_W2_MSAA = 0xF9401E60, 0xB9400A64, 0x39410262  # from x19, the pass
ADD_X3_X19_MASK, ADD_X3_X19 = 0xFFC003FF, 0x91000263  # add x3, x19, #fContentBounds
PASS_REGISTER_SEARCH = 8
MOV_W8_BOTH_THRESHOLDS, MOV_W8_CHANGING_ONLY = 0x52802028, 0x52800028  # {changing, damage_rate}
STRH_W8_X0_MASK, STRH_W8_X0 = 0xFFC003FF, 0x79000008  # strh w8, [x0, #prioritization_config_]
TRACKER_RATE_LOW, TRACKER_RATE_HIGH = (
    0xD2933348,
    0xF2A7D328,
)  # x8 = 0.3f: the tracker config after it
LDRB_W9_X0_MASK, LDRB_W9_X0 = 0xFFC003FF, 0x39400009  # ldrb w9, [x0, #render_muted_audio_]
AND_W8_W1_1, CMP_W9_W8 = 0x12000028, 0x6B08013F
LDR_S0_X0_MASK, LDR_S0_X0 = 0xFFC003FF, 0xBD400000  # ldr s0, [x0, #volume_]
FCMP_S0_ZERO = 0x1E202008
STRB_W8_X0 = 0x39000008  # strb w8, [x0, #render_muted_audio_]
STRB_WZR_X19, STRB_W8_X19 = 0x3900027F, 0x39000268  # strb wzr|w8, [x19, #render_muted_audio_]
MOV_W8_1 = 0x52800028
MOVZ_MASK, MOVZ, ONE_F_HIGH = 0x7F800000, 0x52800000, 0x3F80  # volume_'s 1.0f, 0x3f800000
SETTER_SEARCH, CONSTRUCTOR_SEARCH = 8, 8
NE = 0x1
ATTRIBUTES_WITHOUT_FALLBACK = bytes.fromhex("0000000100010001")
ATTRIBUTES_WITH_FALLBACK = bytes.fromhex("0100000100010001")
VIDEO_CODEC_AV1 = 10
MOV_W1_UNSUPPORTED_CODEC = 0x52801921  # mov w1, #DecoderStatus::Codes::kUnsupportedCodec
# V4L2StatefulVideoDecoder::Initialize: is_h264 and the input buffers it asks for, H.264's at the branch's target
INPUT_BUFFERS = [
    (0xFFFFFFE0, 0x2A1F03E0),  # mov wIsH264, wzr
    (0xFFFFFFE0, 0x52800040),  # mov wCount, #kNumInputBuffersVPx
    (0xFC000000, 0x14000000),  # b past H.264's
]
MOV_W_1, MOV_W_16 = 0x52800020, 0x52800200
# one more than the most pictures a stream holds back in practice, and one being decoded
INPUT_BUFFERS_REORDERING = 8
LOG_FILE_REGISTER = 1  # a log line's source file, its second argument
BLOCK_REACH = 12  # words from a block's start to its log line, and from there to its status
R_AARCH64_RELATIVE = 1027
# V4L2StatefulVideoDecoder::TryAndEnqueueOUTPUTQueueBuffers, x21 its decoder: the oldest waiting packet
# taken, x20 its buffer and x28 its callback; and a callback run with a failure once QBUF fails
CMP_W8_2, POLLIN_OR_POLLPRI = 0x7100091F, 0x720006DF  # tst w22, #3
ANY_WAITING = [
    (0xFFC003FF, 0xF94002A8),  # ldr x8, [x21, #the deque's begin]
    (0xFFC003FF, 0xF94002A9),  # ldr x9, [x21, #its end]
    (0xFFFFFFFF, CMP_X8_X9),
    (0xFF00001F, 0x54000000),  # b.eq
]
NO_WRITABLE_BUFFER = (0xFFC07FFF, 0xA9007FFF)  # stp xzr, xzr, [sp, #]
KEEP_FLUSH_CALLBACK = (0xFFC003FF, 0xF90002BC)  # str x28, [x21, #flush_cb_]
MOV_W1_PLATFORM_DECODE_FAILURE = 0x52800CE1
MOV_W19_WZR, MOV_X20_XZR, ADD_X1_X20_8 = 0x2A1F03F3, 0xAA1F03F4, 0x91002281
CBZ_X20, CBZ_X28, LDR_X28_X21, STR_XZR_X21 = 0xB4000014, 0xB400001C, 0xF94002BC, 0xF90002BF
RELEASE_WRITABLE = [(LDRB_W8_X19_MASK, 0x394003E8), (0xFFFFFFFF, CMP_W8_1)]
# TryAndDequeueCAPTUREQueueBuffers' start, and its end
CAPTURE_READ = [
    (0xFFC003FF, 0xF9400009),  # ldr x9, [x0, #CAPTURE_queue_]
    (0xFFFFFFFF, 0x91001108),  # add x8, x8, #4
    (0xFFFFFFFF, 0xAA0003F3),  # mov x19, x0
    (0xFFFFFFFF, 0xB9400929),  # ldr w9, [x9, #memory_]
]
CAPTURE_LOG = [
    (0xFFC003FF, 0xB94002A8),  # ldr w8, [x21, #the log level]
    (0xFFFFFFFF, CMP_W8_2),
    (0xFF00001F, 0x5400000C),  # b.gt
    (0xFFF8001F, 0x3700001C),  # tbnz w28, #0: DequeueBuffer() succeeded
]
MOV_X20_X27, CBZ_X9 = 0xAA1B03F4, 0xB4000009
CAPTURE_END = [
    (0xFFFFFFFF, MOV_X0_X19),
    (0xFC000000, 0x94000000),  # bl TryAndEnqueueOUTPUTQueueBuffers
    (0xFFFFFFFF, MOV_X0_X19),
    (0xFC000000, 0x94000000),  # bl RearmCAPTUREQueueMonitoring
    (0xFFFFFFFF, MOV_X20_X27),
    (0xFF00001F, CBZ_X20),
]
# has_pending_OUTPUT_queue_work: V4L2Queue::QueuedBuffersCount(), then flush_cb_
QUEUED_COUNT = [
    (0xFFC003FF, 0xF9400269),  # ldr x9, [x19, #OUTPUT_queue_]
    (0xFFC003FF, 0xF9400128),  # ldr x8, [x9, #]
    (0xFFFFFFFF, 0xB100051F),  # cmn x8, #1
    (0xFFFFFFFF, 0x54000041),  # b.ne .+8
    (0xFFC003FF, 0xF9400128),
    (0xFF00001F, 0xB5000008),  # cbnz x8
]
LDR_X9_X19, LDR_W9_X9_MEMORY, ADD_X8_4 = 0xF9400269, 0xB9400929, 0x91001108
# WaitOnceForEvents: w22 the poll's answer for the device
POLL_ANSWERED = [
    (0xFFFFFFFF, POLLIN_OR_POLLPRI),
    (0xFF00001F, 0x54000000),
    (0xFFF8001F, 0x36000016),  # tbz w22, #0
]
TST_ANY_ANSWER = 0x7201EADF  # tst w22, #0xbb: POLLIN, POLLPRI, POLLERR, POLLHUP, POLLNVAL
TST_TO_READ = 0x7201E6DF  # tst w22, #0x99: POLLIN, POLLERR, POLLHUP
NOTHING_ANSWERED = [
    (0xFFFFFFFF, 0x721D091F),  # tst w8, #0x38
    (0xFF00001F, 0x54000000),
    (0xFFFFFFFF, 0xC8DFFEE0),  # ldar x0, [x23]: VLOG's module
]
EQ, MI, HI, LT, GT = 0x0, 0x4, 0x8, 0xB, 0xC
B_REACH, B_COND_REACH = 1 << 27, 1 << 20
FUNCTION_SEARCH_LIMIT = 4096
CLIP_CAVE_LENGTH, HIDDEN_CAVE_LENGTH, SEEK_CAVE_LENGTH = 33, 74, 5
STONE_LENGTH, JUNCTION_LENGTH = 3, 5
ADD_X17_X17, CMP_X30_X17 = 0x91000231, 0xEB1103DF
VP9_CAVE_LENGTH, HOLD_LENGTH = 9, 9
BTI_C, BLR_X16, ADD_X16_X16 = 0xD503245F, 0xD63F0200, 0x91000210
CBZ_W8_ANY, CBNZ_W0_ANY = 0x34000008, 0x35000000
# UpdateDamageTracking, a layer at a time: its target's tracker, unless it is the HUD's layer
LAYER_VISIT = [
    (0xFFE0FFFF, 0xAA0003E0),  # mov x0, xLayer
    (0xFC000000, 0x94000000),  # bl LayerImpl::render_target
    (0xFFC0001F, 0xF9400008),  # ldr x8, [xTree, #hud_layer_]
    (0xFFFFFC1F, 0xEB08001F),  # cmp xLayer, x8
    (0xFF00001F, 0x54000000),  # b.eq
    (0xFFFFFC00, 0xB9400800),  # ldr wId, [xLayer, #8]
    (0xFFC003E0, 0xF9400000),  # ldr xTracker, [x0, #damage_tracker_]
]
# LayerImpl::VisibleOpaqueRegion
VISIBLE_OPAQUE = [
    (0xFFFFFFFF, BTI_C),
    (0xFFC003FF, 0x39400009),  # ldrb w9, [x0, #contents_opaque_'s byte]
    (0xFF00001F, 0x37000009),  # tbnz w9, #contents_opaque_
    (0xFFFFFFFF, 0xA9007D1F),  # stp xzr, xzr, [x8]
    (0xFFFFFFFF, RET),
    (0xFFC003FF, 0x91000009),  # add x9, x0, #visible_layer_rect
]
# LayerImpl::GetSortingContextId, up to its transform tree's nodes, and its end so many words on
SORTING_CONTEXT = [
    (0xFFFFFFFF, BTI_C),
    (0xFFC003FF, 0xF9400008),  # ldr x8, [x0, #layer_tree_impl_]
    (0xFFE0001F, 0xD280000A),  # mov x10, #
]
SORTING_CONTEXT_LOAD = 18
LDR_W0_X8_MASK, LDR_W0_X8 = 0xFFC003FF, 0xB9400100
# RenderSurfaceImpl::CopyOfOutputRequired: its effect node's index, then two of the node's flags
COPY_REQUIRED = [
    (0xFFFFFFFF, BTI_C),
    (0xFFC003FF, 0xB9400008),  # ldr w8, [x0, #effect_tree_index_]
    (0xFFFFFFFF, 0x3100051F),  # cmn w8, #1
]
TST_TWO_FLAGS_MASK, TST_TWO_FLAGS = 0xFFFFFC1F, 0x7200041F  # tst wN, #3
FLAGS_SEARCH, VISIT_SEARCH, TRANSFORM_SEARCH, TRACKER_SEARCH = 28, 60, 24, 600
LDRB_W8_MASK, LDRB_W8 = 0xFFC003FF, 0x39400008
TBZ_W8_BIT6_MASK, TBZ_W8_BIT6 = 0xFFF8001F, 0x36300008
ADD_X8_MASK, ADD_X8 = 0xFFC0001F, 0x91000008
LDR_W9_X0_MASK, LDR_W9_X0 = 0xFFC003FF, 0xB9400009
LDRB_MASK, LDRB = 0xFFC00000, 0x39400000
# LayerImpl's flags in declaration order, from contents_opaque_: draws_content_, contributes_to_drawn_…
DRAWS_CONTENT_AFTER_OPAQUE, CONTRIBUTES_AFTER_OPAQUE = 3, 4
# OnFrameReleased's test of a returned frame against the pool's layout: its format, then its size
FRAME_TEST = [
    (0xFFC003FF, ADD_X0_X19),  # add x0, x19, #frame_layout_
    (0xFC000000, 0x94000000),  # bl Fourcc::ToVideoPixelFormat
    (0xFFFFFFFF, 0x6B16001F),  # cmp w0, w22
    (0xFF00001F, 0x54000001),  # b.ne to where the frame is dropped
    (0xFFC003FF, 0x39400268),  # ldrb w8, [x19, #whether there is a layout]
    (0xFFF8001F, 0x36000008),  # tbz w8, #0
    (0xFFC003FF, 0xB9400268),  # ldr w8, [x19, #the layout's width]
    (0xFFFFFFFF, 0xB94002A9),  # ldr w9, [x21]
    (0xFFFFFFFF, 0x6B09011F),  # cmp w8, w9
    (0xFF00001F, 0x54000001),
    (0xFFC003FF, 0xB9400268),  # ldr w8, [x19, #the layout's height]
    (0xFFFFFFFF, 0xB94006A9),  # ldr w9, [x21, #4]
    (0xFFFFFFFF, 0x6B09011F),
    (0xFF00001F, 0x54000001),
]
# in a GpuBufferLayout, and the latter in a VideoFrameLayout too
SIZE_IN_LAYOUT, PLANES_AFTER_SIZE = 4, 12
CMP_X8_X9 = 0xEB09011F
# DamageAccumulator: is_valid_rect_, x_, y_, right_, bottom_, reasons_; contributing_surfaces_ follows
ACCUMULATED_RECT, ACCUMULATED_REASONS, ACCUMULATOR_BYTES = 4, 20, 24

# viz::DirectRenderer::DrawFrame: the pixels counted from nothing, each pass but the root drawn, then
# whether the root is
PASS_LOOP = [
    (0xFFC0001F, 0xF900001F),  # str xzr, [xRenderer, #total_pixels_rendered_this_frame_]
    (0xFFFF8000, 0xA9400000),  # ldp xNext, xEnd, [xPasses]
    (0xFFE0FC1F, 0xEB00001F),  # cmp xNext, xEnd
    (0xFF00001F, 0x54000000),  # b.eq
    (0xFFFFFC1F, 0xF8408401),  # ldr x1, [xNext], #8
    (0xFFC003FF, 0xF94003E8),  # ldr x8, [sp, #root_render_pass]
    (0xFFFFFFFF, 0xEB08003F),  # cmp x1, x8
    (0xFF00001F, 0x54000000),
    (0xFFC003FF, 0xF94003E2),  # ldr x2, [sp, #tracked_element_rects]
    (0xFFE0FFFF, 0xAA0003E0),  # mov x0, xRenderer
    (0xFC000000, 0x94000000),  # bl DrawRenderPassAndExecuteCopyRequests
    (0xFFE0FC1F, 0xEB00001F),
    (0xFF00001F, 0x54000001),  # b.ne
    (0xFFC0001F, 0xB9400008),  # ldr w8, [xRenderer, #root_damage_rect's width]
    (0xFF00001F, 0x34000008),
    (0xFFC0001F, 0xB9400008),  # and its height
    (0xFF00001F, 0x34000008),
    (0xFFC0001F, 0x39400009),  # ldrb w9, [xRenderer, #use_partial_swap_]
    (0xFFC003FF, 0xF94003E1),
    (0xFFFFFFFF, 0x2A1F03E8),  # mov w8, wzr
    (0xFFC003FF, 0xB94003EA),  # ldr w10, [sp, #!needs_full_frame_redraw]
]
# DrawRenderPass's CanSkipRenderPass
CAN_SKIP_PASS = [
    (0xFFC003FF, 0x39400109),  # ldrb w9, [x8, #cache_render_pass]
    (0xFFF8001F, 0x37000009),  # tbnz w9, #0
    (0xFFC0001F, 0x39400009),  # ldrb w9, [xRenderer, #allow_undamaged_nonroot_render_pass_to_skip_]
    (0xFFFFFFFF, 0x7100053F),  # cmp w9, #1
    (0xFF00001F, 0x54000001),
    (0xFFC003FF, 0x39400109),  # ldrb w9, [x8, #has_damage_from_contributing_content]
    (0xFFF8001F, 0x37000009),
    (0xFFC07FFF, 0xA9402909),  # ldp x9, x10, [x8, #copy_requests]
    (0xFFFFFFFF, 0xEB0A013F),  # cmp x9, x10
    (0xFF00001F, 0x54000001),
    (0xFFFFFC1F, 0xF9400009),  # ldr x9, [xRenderer]
    (0xFFC003FF, 0x91000101),  # add x1, x8, #id
    (0xFFE0FFFF, 0xAA0003E0),
    (0xFFC003FF, 0xF9400129),  # ldr x9, [x9, #IsRenderPassResourceAllocated]
    (0xFFFFFFFF, 0xD63F0120),  # blr x9
    (0xFFF8001F, 0x36000000),  # tbz w0, #0
]
SET_DRAWN_RECT = [
    (0xFFFFFC1F, 0xF9400008),  # ldr x8, [xRenderer]
    (0xFFC003FF, 0xF94003E2),  # ldr x2, [sp, #]: the pass, its output_rect first
    (0xFFE0FFFF, 0xAA0003E0),
    (0xFFC003FF, 0xF9400108),  # ldr x8, [x8, #SetRenderPassBackingDrawnRect]
    (0xFFC003FF, 0x91000041),  # add x1, x2, #id
    (0xFFFFFFFF, 0xD63F0100),  # blr x8
]
# ComputeScissorRectForRenderPass, once the pass's backing is whole
PACKET_CONVERTED = [
    (0xFFFFFFFF, 0xF9400C36),  # ldr x22, [x1, #data]
    (0xFFFFFFFF, 0xAA0103F4),  # mov x20, x1
    (0xFF00001F, 0xB4000016),  # cbz x22
    (0xFFC003FF, 0x39400008),  # ldrb w8, [x0, #configuration_processed_]
    (0xFFFFFFFF, 0xAA0003F5),  # mov x21, x0
    (0xFFF8001F, 0x36000008),  # tbz w8, #0
]
# AVPacket: size, stream_index, flags, a word each; the flags' bit 0 a key frame's
FLAGS_AFTER_SIZE = 2
LDR_W_X20, LDR_W8_X20, TBNZ_NOT_TBZ = 0xB9400280, 0xB9400288, 0x01000000
PASS_DAMAGE = [
    (0xFC000000, 0x94000000),  # bl FeatureList::IsEnabled
    (0xFFC0001F, 0x3DC00000),  # ldr q0, [xPass, #damage_rect]
    (0xFFC0001F, 0x3D800000),  # str q0
    (0xFFF8001F, 0x36000000),  # tbz w0, #0
]
# blink::PropertyTreeManager::UpdateConditionalRenderSurfaceReasons: an effect's reason for a surface
# is a scaled element of two layers or more
SCALED_REASON = [
    (0xFFFFFC1F, 0x5280000D),  # mov w13, #k2DScaleTransformWithCompositedDescendants
    (0xFFE00FFF, 0x3800018D),  # sturb w13, [x12, #render_surface_reason, from the node's end]
    (0xFFFFFFFF, 0xEB15011F),  # cmp x8, x21: the effect's id, their count
    (0xFF00001F, 0x54000003),  # b.lo
]
# its first loop, over the layers
COUNTED_LAYER = [
    (0xFFFFFFFF, 0xF940010A),  # ldr x10, [x8]
    (0xFFC003FF, 0x3940014B),  # ldrb w11, [x10, #bitflags_]
    (0xFFF8001F, 0x3600000B),  # tbz w11, #kDrawsContent
    (0xFFC003FF, 0xF940014B),  # ldr x11, [x10, #layer_tree_host_]
    (0xFF00001F, 0xB400000B),
    (0xFFC003FF, 0xB940016B),  # ldr w11, [x11, #property_trees' sequence number]
    (0xFFC003FF, 0xB940014C),  # ldr w12, [x10, #property_tree_sequence_number_]
    (0xFFFFFFFF, 0x6B0C017F),  # cmp w11, w12
    (0xFF00001F, 0x54000001),
    (0xFFC003FF, 0xB940014A),  # ldr w10, [x10, #effect_tree_index_]
]
LAYERS_OF_X27 = 0xA9402768  # ldp x8, x9, [x27]
# cc::Layer's fields in their order: transform_tree_index_, effect_tree_index_, clip_, scroll_ and
# property_tree_sequence_number_, a word each, offset_to_transform_parent_, two floats, two flags, bitflags_
TRANSFORM_BEFORE_EFFECT, SEQUENCE_AFTER_EFFECT = 4, 12
OFFSET_AFTER_SEQUENCE, FLAGS_AFTER_SEQUENCE = 4, 14
EFFECT_NODE_SIZE = [
    (0xFFE0001F, 0x52800009),  # mov w9, #sizeof(EffectNode)
    (0xFFFFFFFF, 0x5280002A),  # mov w10, #1
    (0xFFFFFFFF, 0x9BA97D09),  # umull x9, w8, w9
    (0xFFC003FF, 0x91000129),  # add x9, x9, #sizeof(EffectNode) - 1
]
PARENT_OF_EFFECT = [
    (0xFFFFFFFF, 0x8B09016C),  # add x12, x11, x9
    (0xFFC003FF, 0xD100018C),  # sub x12, x12, #parent_id, from the node's end
    (0xFFFFFFFF, 0xB940018D),  # ldr w13, [x12]
]
# EnsureCompositorTransformNode, once the parent's frame is known
PARENT_FRAME = [
    (0xFFE0001F, 0x52800009),  # mov w9, #sizeof(TransformNode)
    (0xFFFFFFFF, 0x9BA92148),  # umaddl x8, w10, w9, x8
    (0xFFC003FF, 0xB940010A),  # ldr w10, [x8, #parent_frame_id]
    (0xFC000000, 0x14000000),
    (0xFFFFFFFF, 0x1280000A),  # mov w10, #-1
    (0xFFC003FF, 0xB900038A),  # str w10, [x28, #parent_frame_id]
    (0xFFC003FF, 0xF9400268),  # ldr x8, [x19, #transform_tree_]
]
# cc::Layer::SetBounds, past its test for the same size
STORE_BOUNDS = [
    (0xFFFFFFFF, 0xF9400289),  # ldr x9, [x20]
    (0xFFC003FF, 0xF9400268),  # ldr x8, [x19, #layer_tree_host_]
    (0xFFC003FF, 0xF9000269),  # str x9, [x19, #inputs_.bounds]
    (0xFF00001F, 0xB4000008),
    (0xFFC003FF, 0x39400108),  # ldrb w8, [x8, #IsUsingLayerLists]
]
# cc::TransformNode: element_id; local, a flag for a whole matrix, then scale and translation, two floats
# each; origin, post_translation; to_parent; id, parent_id, parent_frame_id, two ids of what cc moves by
# itself, sorting_context_id, flags, scroll_offset_
LOCAL_IS_WHOLE, LOCAL_SCALE, ORIGIN, POST_TRANSLATION = 8, 16, 144, 156
PARENT_ID, PARENT_FRAME_ID, MOVED_BY_CC, SCROLL_OFFSET = 308, 312, 316, 332
WHOLE_CAVE_LENGTH, WHOLE_REACH, WHOLE_SPAN = 64, 16, 400
UMULL_X8_W8_W9, UMULL_X8_W8_W10 = 0x9BA97D08, 0x9BAA7D08
AND_W8_W8_W9, CMP_X8_X10, CMP_X12_X13 = 0x0A090108, 0xEB0A011F, 0xEB0D019F
LDR_X9_X8_POST, BLR_X8 = 0xF8408509, 0xD63F0100
B, B_EQ, B_NE, B_LT = 0x14000000, 0x54000000, 0x54000001, 0x5400000B
CBZ_W14, CBNZ_W14, TBNZ_W14_BIT0, TBZ_W5_BIT31 = 0x3400000E, 0x3500000E, 0x3700000E, 0x36F80005
CBZ_X8, CBNZ_X8 = 0xB4000008, 0xB5000008
TBZ_W0_BIT0, TBZ_W8_BIT0, TBNZ_W11_BIT0 = 0x36000000, 0x36000008, 0x3700000B


def fail(message: str) -> NoReturn:
    sys.exit(f"patch.py: {message}; nothing written")


def only[T](found: list[T], what: str) -> T:
    if len(found) != 1:
        fail(f"{what}: found {len(found)} times, not once")
    return found[0]


def signed(value: int, bits: int) -> int:
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def b(pc: int, target: int) -> int:
    if not -B_REACH <= target - pc < B_REACH:
        fail(f"{pc:#x} cannot branch to {target:#x}")
    return 0x14000000 | ((target - pc) >> 2) & 0x3FFFFFF


def bl(pc: int, target: int) -> int:
    return b(pc, target) | 0x80000000


def b_cond(pc: int, target: int, condition: int) -> int:
    if not -B_COND_REACH <= target - pc < B_COND_REACH:
        fail(f"{pc:#x} cannot branch conditionally to {target:#x}")
    return 0x54000000 | (((target - pc) >> 2) & 0x7FFFF) << 5 | condition


def tbnz_w8_bit0(pc: int, target: int) -> int:
    offset = (target - pc) // 4
    if not -(1 << 13) <= offset < 1 << 13:
        fail(f"{target:#x} is out of a test's reach from {pc:#x}")
    return TBNZ_BIT0 | (offset & 0x3FFF) << 5 | 8


def ldur_x(register: int, base: int, offset: int) -> int:
    return 0xF8400000 | (offset & 0x1FF) << 12 | base << 5 | register


def adrp(pc: int, register: int, target: int) -> int:
    pages = (((target & ~0xFFF) - (pc & ~0xFFF)) >> 12) & 0x1FFFFF
    return 0x90000000 | (pages & 3) << 29 | (pages >> 2) << 5 | register


def ldr_d(register: int, base: int, offset: int) -> int:
    return 0xFD400000 | (offset // 8) << 10 | base << 5 | register


def ldr_w(register: int, base: int, offset: int) -> int:
    return 0xB9400000 | (offset // 4) << 10 | base << 5 | register


def ldur_q0(base: int, offset: int) -> int:
    return 0x3CC00000 | (offset & 0x1FF) << 12 | base << 5


def ldp_s(first: int, second: int, base: int, offset: int) -> int:
    return 0x2D400000 | ((offset // 4) & 0x7F) << 15 | second << 10 | base << 5 | first


def is_adrp(word: int) -> bool:
    return word & 0x9F000000 == 0x90000000


def is_b(word: int) -> bool:
    return word & 0xFC000000 == 0x14000000


def is_bl(word: int) -> bool:
    return word & 0xFC000000 == 0x94000000


def ends_flow(word: int) -> bool:
    """ret, b, br, brk or hlt: nothing runs on into the next word."""
    return (
        word == RET
        or is_b(word)
        or word & 0xFFFFFC1F == 0xD61F0000
        or word & 0xFFE0001F in (0xD4200000, 0xD4400000)
    )


def branch_target(pc: int, word: int) -> int:
    if word & 0x7C000000 == 0x14000000:  # b, bl
        return pc + 4 * signed(word & 0x3FFFFFF, 26)
    if word & 0xFF000010 == 0x54000000 or word & 0x7E000000 == 0x34000000:  # b.cond, cbz, cbnz
        return pc + 4 * signed((word >> 5) & 0x7FFFF, 19)
    if word & 0x7E000000 == 0x36000000:  # tbz, tbnz
        return pc + 4 * signed((word >> 5) & 0x3FFF, 14)
    fail(f"{pc:#x}: {word:#010x} is no branch")


def page(pc: int, word: int) -> int:
    return (pc & ~0xFFF) + (signed(((word >> 5) & 0x7FFFF) << 2 | (word >> 29) & 3, 21) << 12)


def low_offset(word: int, base: int) -> int | None:
    """What an ADD (immediate) or an unsigned-offset load on base adds to the page in it."""
    if (word >> 5) & 0x1F != base:
        return None
    if word & 0xFFC00000 == 0x91000000:
        return (word >> 10) & 0xFFF
    if word & 0x3B400000 == 0x39400000:
        quad = 4 if word & 0x04800000 == 0x04800000 else 0
        return ((word >> 10) & 0xFFF) << (word >> 30 | quad)
    return None


def extend(values: Words, bits: int) -> Words:
    return np.where(values & (1 << (bits - 1)), values - (1 << bits), values)


def is_branch(word: int) -> bool:
    return (
        word & 0x7C000000 == 0x14000000
        or word & 0xFF000010 == 0x54000000
        or word & 0x7E000000 in (0x34000000, 0x36000000)
    )


# a branch's kind as a mask and value on its word, and its offset field's shift and width
BRANCH_KINDS = (
    (0x7C000000, 0x14000000, 0, 26),  # b, bl
    (0xFF000010, 0x54000000, 5, 19),  # b.cond
    (0x7E000000, 0x34000000, 5, 19),  # cbz, cbnz
    (0x7E000000, 0x36000000, 5, 14),  # tbz, tbnz
)


type Code = list[int | str | tuple[int, str]]  # a word, a label, or a branch to one


def branch_to(pc: int, target: int, word: int) -> int:
    """A branch, its offset in the field of its kind."""
    for mask, value, shift, bits in BRANCH_KINDS:
        if word & mask == value:
            offset = target - pc >> 2
            if not -(1 << bits - 1) <= offset < 1 << bits - 1:
                fail(f"{target:#x} is out of {pc:#x}'s reach")
            return word | (offset & (1 << bits) - 1) << shift
    fail(f"{word:#010x} is no branch")


def lay_out(code: Code, rooms: list[range], labels: dict[str, int]) -> dict[int, int]:
    """The code word by word into the rooms, the last word of each but the last a jump to the next."""
    free = [pc for room in rooms[:-1] for pc in room[:-1]] + list(rooms[-1])
    if sum(not isinstance(item, str) for item in code) > len(free):
        fail("the code does not fit")
    placed: list[tuple[int, int | tuple[int, str]]] = []
    labels = dict(labels)
    for item in code:
        if isinstance(item, str):
            labels[item] = free[len(placed)]
        else:
            placed.append((free[len(placed)], item))
    words = {room[-1]: b(room[-1], after[0]) for room, after in zip(rooms, rooms[1:])}
    for pc, item in placed:
        words[pc] = item if isinstance(item, int) else branch_to(pc, labels[item[1]], item[0])
    return words


def label_pcs(code: Code, room: range) -> dict[str, int]:
    """Where lay_out puts the code's labels in one room."""
    before = [i - sum(isinstance(c, str) for c in code[:i]) for i in range(len(code))]
    return {item: room[at] for item, at in zip(code, before) if isinstance(item, str)}


def section(elf: ELFFile, name: str) -> Section:
    found = elf.get_section_by_name(name)
    if found is None:
        fail(f"no {name}")
    return found


class Binary:
    def __init__(self, path: str) -> None:
        with open(path, "rb") as stream:
            # mapped, not read: the kernel may drop its pages under pressure and read them again
            self.data = mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ)
            elf = ELFFile(stream)
            self.segments = [
                (s["p_offset"], s["p_vaddr"], s["p_filesz"])
                for s in elf.iter_segments()
                if s["p_type"] == "PT_LOAD"
            ]
            text, rodata = section(elf, ".text"), section(elf, ".rodata")
            relocations = np.frombuffer(
                section(elf, ".rela.dyn").data(),
                dtype=np.dtype([("offset", "<u8"), ("info", "<u8"), ("addend", "<i8")]),
            )
        self.rodata = (rodata["sh_addr"], rodata["sh_addr"] + rodata["sh_size"])
        relative = relocations[relocations["info"] == R_AARCH64_RELATIVE]
        self.pointers: dict[int, list[int]] = {}
        for at, value in zip(relative["offset"].tolist(), relative["addend"].tolist()):
            self.pointers.setdefault(value, []).append(at)
        self.text = text["sh_addr"]
        # searched in place: every patch is written only once all are found
        self.words: Instructions = np.frombuffer(
            self.data, "<u4", text["sh_size"] // 4, self.offset(self.text)
        )
        scratch: Instructions = np.empty_like(self.words)
        branches = self.branches(scratch)
        adrps = self.indices_where(scratch, 0x9F000000, 0x90000000)
        del scratch
        self.branch_pcs = np.concatenate([pcs for pcs, _ in branches])
        self.branch_targets: Words = np.concatenate([targets for _, targets in branches])
        del branches
        self.branch_is_bl = (
            self.words[(self.branch_pcs - self.text) // 4] & 0xFC000000
        ) == 0x94000000
        self.adrp_pcs: Words = self.pc_of(adrps)
        w = self.words[adrps].astype(np.int64)
        self.adrp_pages: Words = (self.adrp_pcs & ~0xFFF) + (
            extend(((w >> 5) & 0x7FFFF) << 2 | (w >> 29) & 3, 21) << 12
        )

    def pc_of(self, indices: Words) -> Words:
        return self.text + 4 * indices.astype(np.int64)

    def pcs_where(self, mask: npt.NDArray[np.bool_]) -> list[int]:
        return self.pc_of(np.nonzero(mask)[0]).tolist()

    def indices_where(self, scratch: Instructions, mask: int, value: int) -> Words:
        """The words whose bits under mask are value, masked into scratch, not a new array."""
        np.bitwise_and(self.words, mask, out=scratch)
        return np.nonzero(scratch == value)[0]

    def branches(self, scratch: Instructions) -> list[tuple[Words, Words]]:
        """Each kind of branch's pcs and targets."""
        found = []
        for mask, value, shift, bits in BRANCH_KINDS:
            at = self.indices_where(scratch, mask, value)
            field = (self.words[at].astype(np.int64) >> shift) & ((1 << bits) - 1)
            pcs = self.pc_of(at)
            found.append((pcs, pcs + 4 * extend(field, bits)))
        return found

    def offset(self, vaddr: int) -> int:
        return next(o + vaddr - v for o, v, size in self.segments if v <= vaddr < v + size)

    def word(self, pc: int) -> int:
        return struct.unpack_from("<I", self.data, self.offset(pc))[0]

    def branches_to(self, target: int) -> list[int]:
        return self.branch_pcs[(self.branch_targets == target) & ~self.branch_is_bl].tolist()

    def calls_to(self, target: int) -> set[int]:
        return set(self.branch_pcs[(self.branch_targets == target) & self.branch_is_bl].tolist())

    def strings(self, text: str) -> list[int]:
        """Where text ends a string, alone or as the tail the linker merged into a longer one."""
        start, end = self.rodata
        needle, found = text.encode() + b"\0", []
        at = self.data.find(needle, self.offset(start), self.offset(end))
        while at >= 0:
            found.append(at - self.offset(start) + start)
            at = self.data.find(needle, at + 1, self.offset(end))
        return found

    def aligned_constant(self, value: bytes) -> int:
        start, end = self.rodata
        at = self.data.find(value, self.offset(start), self.offset(end))
        while at >= 0 and (at - self.offset(start) + start) % len(value):
            at = self.data.find(value, at + 1, self.offset(end))
        if at < 0:
            fail(f"no constant {value.hex()}")
        return at - self.offset(start) + start

    def matches(self, pattern: list[tuple[int, int]]) -> list[int]:
        """Where each of the pattern's (mask, value) holds, a word each."""
        length = len(self.words) - len(pattern)
        found = np.ones(length, np.bool_)
        for i, (mask, value) in enumerate(pattern):
            found &= self.words[i : i + length] & mask == value
        return [self.text + 4 * int(i) for i in np.nonzero(found)[0]]

    def references(self, *targets: int) -> list[int]:
        """ADRPs that, with an ADD or a load on their register, make one of targets."""
        return [
            pc
            for target in targets
            for pc in self.adrp_pcs[self.adrp_pages == target & ~0xFFF].tolist()
            if any(use == target for _, use in self.uses(pc))
        ]

    def uses(self, adrp_pc: int, reach: int = 8) -> Iterator[tuple[int, int]]:
        word = self.word(adrp_pc)
        for pc in range(adrp_pc + 4, adrp_pc + 4 * reach, 4):
            low = low_offset(self.word(pc), word & 0x1F)
            if low is not None:
                yield pc, page(adrp_pc, word) + low

    def function_start(self, pc: int) -> int:
        for start in range(pc, pc - 4 * FUNCTION_SEARCH_LIMIT, -4):
            if self.word(start) == PACIASP:
                return start
        fail(f"no function start before {pc:#x}")

    def callee(self, call: int) -> int:
        """A BL's target, through the linker's thunk (b; or adrp x16; add x16; br x16) when it lands on one."""
        target = branch_target(call, self.word(call))
        if is_b(self.word(target)):
            return branch_target(target, self.word(target))
        if is_adrp(self.word(target)) and self.word(target + 8) == BR_X16:
            return page(target, self.word(target)) + (low_offset(self.word(target + 4), 16) or 0)
        return target

    def padding(self, length: int) -> int:
        """The longest run of zero words in .text, after a function's end and with no branch into it."""
        zero = (self.words == 0).astype(np.int8)
        edge = np.zeros(1, np.int8)
        edges = np.diff(np.concatenate((edge, zero, edge)))
        starts, ends = np.nonzero(edges == 1)[0], np.nonzero(edges == -1)[0]
        longest = int(np.argmax(ends - starts))
        start, end = self.text + 4 * int(starts[longest]), self.text + 4 * int(ends[longest])
        if end - start < 4 * length or not ends_flow(self.word(start - 4)):
            fail(f"no padding for a {length}-word cave")
        if np.any((self.branch_targets >= start) & (self.branch_targets < end)):
            fail(f"a branch lands in the padding at {start:#x}")
        return start


def stepping_stone(binary: Binary, site: int) -> int:
    """Padding for a jump on, within a branch's reach of the site, which the caves are not: zero words
    after a function's end that nothing branches to or reads."""
    zeros = [(0xFFFFFFFF, 0)] * STONE_LENGTH
    for pc in sorted(binary.matches(zeros), key=lambda pc: abs(pc - site)):
        words = [pc + 4 * i for i in range(STONE_LENGTH)]
        if abs(pc - site) >= B_REACH:
            break
        if (
            ends_flow(binary.word(pc - 4))
            and not np.any(np.isin(binary.branch_targets, words))
            and not binary.references(*words)
        ):
            return pc
    fail(f"no padding within reach of {site:#x}")


def es_fallback(binary: Binary) -> Patches:
    trace = only(
        binary.references(*binary.strings("gpu_info_collector::InitializeGLContext")),
        "the GPU probe's trace event",
    )
    tracing = only(binary.branches_to(trace), "the GPU probe's tracing branch")
    attributes = [
        (adrp_pc, load_pc)
        for adrp_pc in range(tracing, tracing + 64, 4)
        if is_adrp(binary.word(adrp_pc))
        for load_pc, target in binary.uses(adrp_pc)
        if binary.word(load_pc) & 0xFFC00000 == 0xFD400000
        and binary.data[binary.offset(target) : binary.offset(target) + 8]
        == ATTRIBUTES_WITHOUT_FALLBACK
    ]
    adrp_pc, load_pc = only(attributes, "the GPU probe's context attributes")
    load = binary.word(load_pc)
    replacement = binary.aligned_constant(ATTRIBUTES_WITH_FALLBACK)
    base = (load >> 5) & 0x1F
    return {
        adrp_pc: (binary.word(adrp_pc), adrp(adrp_pc, base, replacement)),
        load_pc: (load, ldr_d(load & 0x1F, base, replacement & 0xFFF)),
    }


def sampler_limit(binary: Binary) -> Patches:
    message = only(binary.references(*binary.strings("s count exceeds ")), "ANGLE's limit message")
    reports = binary.calls_to(binary.function_start(message))
    blocks = [
        pc - 4
        for pc in binary.pcs_where(binary.words == MOV_W1_1)
        if is_b(binary.word(pc + 4))
        and any(branch_target(pc + 4, binary.word(pc + 4)) + 4 * i in reports for i in range(4))
    ]
    block = only(blocks, "ANGLE's texture image units report")
    check = only(binary.branches_to(block), "ANGLE's texture image units check")
    if binary.word(check) & 0xFF00001F != 0x54000000 | HI:
        fail(f"{check:#x} is not a b.hi")
    return {check: (binary.word(check), NOP)}


class OverlayCheck:
    """WaylandOverlayManager::CanHandleCandidate's last checks: clip_rect, background, whole pixels (0.01f)."""

    def __init__(self, binary: Binary) -> None:
        sites = [
            site
            for pc in binary.pcs_where(binary.words == MOV_W8_ONE_HUNDREDTH_LOW)
            for site in self.sites(binary, pc)
        ]
        self.clip_check, self.pixel_check, self.tail_call, start = only(
            sites, "CanHandleCandidate's last checks"
        )
        self.back = self.clip_check + 4
        self.reject = branch_target(self.clip_check, binary.word(self.clip_check))
        self.clip = (
            (binary.word(self.clip_check - 4) >> 10) & 0xFFF
        ) - 16  # optional<Rect>: rect, flag
        body = [binary.word(pc) for pc in range(start, self.pixel_check, 4)]
        rect_loads = {
            ((w >> 10) & 0xFFF) * 4 for w in body if w & 0xFFC003E0 == 0xBD400260
        }  # ldr s, [x19, #]
        self.display = max(rect_loads) - 12
        rect_address = {
            (w >> 10) & 0xFFF for w in body if w & 0xFFC003E0 == 0x91000260
        }  # add xN, x19, #
        rect_address |= {
            (w >> 12) & 0x1FF for w in body if w & 0xFFE00C00 == 0xBC400C00
        }  # ldr s, [xN, #]!
        if (
            not {self.display + 8, self.display + 12} <= rect_loads
            or self.display not in rect_address
        ):
            fail("CanHandleCandidate's display_rect")

    @staticmethod
    def sites(binary: Binary, pc: int) -> Iterator[tuple[int, int, int, int]]:
        """Its tail: s0 = 0.01f, then the tail call; its clip check: an ldrb on x19 and a tbnz to "return false",
        before the background's ldrb."""
        tail = [binary.word(pc + 4 * i) for i in range(12)]
        if MOVK_W8_ONE_HUNDREDTH_HIGH not in tail[:6] or FMOV_S0_W8 not in tail:
            return
        pixel_check = pc + 4 * tail.index(FMOV_S0_W8)
        calls = [p for p in range(pixel_check, pixel_check + 16, 4) if is_b(binary.word(p))]
        if not calls:
            return
        start = binary.function_start(pc)
        for check in range(start + 4, pc, 4):
            load, test, following = (binary.word(check + 4 * i) for i in (-1, 0, 1))
            if (
                load & 0xFFC003FF == 0x39400268  # ldrb w8, [x19, #]
                and test & 0xFFF8001F == 0x37000008  # tbnz w8, #0
                and following & 0xFFC003FF == 0x39400268
            ):
                reject = branch_target(check, test)
                if any(binary.word(reject + 4 * i) == MOV_W0_WZR for i in range(3)):
                    yield check, pixel_check, calls[0], start

    def cave(self, at: int) -> list[int]:
        code: list[int] = []
        reject = at + 4 * (CLIP_CAVE_LENGTH - 1)

        def refuse_unless(compare: int, condition: int) -> None:
            code.append(compare)
            code.append(b_cond(at + 4 * len(code), reject, condition))

        code += [0x37000048, b(at + 4, self.back)]  # tbnz w8, #0, .+8: a clip to check
        code += [ldr_w(9 + i, 19, self.clip + 4 * i) for i in range(4)]
        code += [0x0B0B012B, 0x0B0C014C]  # add w11, w9, w11; add w12, w10, w12
        code += [
            0x1E220124,
            0x1E220145,
            0x1E220166,
            0x1E220187,
        ]  # scvtf s4..s7, w9..w12
        code += [0x529AE149, 0x72A78469, 0x1E270130]  # s16 = 0.01f
        code += [
            0x1E303884,
            0x1E3038A5,
            0x1E3028C6,
            0x1E3028E7,
        ]  # s4, s5 -= s16; s6, s7 += s16
        code += [ldp_s(0, 1, 19, self.display), ldp_s(2, 3, 19, self.display + 8)]
        code += [0x1E222802, 0x1E232823]  # s2 = s0 + s2; s3 = s1 + s3
        refuse_unless(0x1E202080, GT)  # fcmp s4, s0
        refuse_unless(0x1E2120A0, GT)  # fcmp s5, s1
        refuse_unless(0x1E2220C0, MI)  # fcmp s6, s2
        refuse_unless(0x1E2320E0, MI)  # fcmp s7, s3
        code.append(b(at + 4 * len(code), self.back))
        code.append(b(reject, self.reject))
        assert len(code) == CLIP_CAVE_LENGTH
        return code

    def patches(self, binary: Binary, cave: int) -> Patches:
        return {
            self.clip_check: (binary.word(self.clip_check), b(self.clip_check, cave)),
            self.pixel_check: (FMOV_S0_W8, MOV_W0_1),
            self.tail_call: (binary.word(self.tail_call), RET),
        }


def no_av1(binary: Binary) -> Patches:
    source = set(
        binary.references(*binary.strings("../../content/renderer/media/render_media_client.cc"))
    )
    anchor = only(
        [
            pc
            for pc in binary.references(*binary.strings("IsDecoderSupportedVideoType"))
            if any(pc + 4 * i in source for i in range(1, 5))
        ],
        "RenderMediaClient::IsDecoderSupportedVideoType",
    )
    switches = []
    for call in range(anchor, anchor + 4 * 32, 4):
        if not is_bl(binary.word(call)):
            continue
        function = binary.callee(call)
        words = [binary.word(function + 4 * i) for i in range(64)]
        for load, word in enumerate(words):
            if word & 0xFFFFFC00 != 0xB9400000:  # ldr wN, [xM]: VideoType::codec
                continue
            codec = word & 0x1F
            unknown = [
                i for i in range(load + 1, 64) if words[i] & 0xFF00001F == 0x34000000 | codec
            ]
            av1 = [
                i + 1
                for i in range(load + 1, 63)
                if words[i] == 0x7100001F | VIDEO_CODEC_AV1 << 10 | codec << 5  # cmp wN, #kAV1
                and words[i + 1] & 0xFF00001F == 0x54000000 | EQ
            ]
            if unknown and av1:
                switches.append((function + 4 * av1[0], function + 4 * unknown[0]))
                break
    check, unknown = only(switches, "IsDefaultDecoderSupportedVideoType's codec switch")
    refuse = branch_target(unknown, binary.word(unknown))
    if binary.word(refuse) & 0xFFFFFFE0 != 0x2A1F03E0:  # mov wN, wzr
        fail(f"{refuse:#x} does not refuse")
    return {check: (binary.word(check), b_cond(check, refuse, EQ))}


def fractional_overlays(binary: Binary) -> Patches:
    feature = only(
        [
            at
            for name in binary.strings("WaylandOverlayDelegation")
            for at in binary.pointers.get(name, [])
            if binary.references(at)
        ],
        "the WaylandOverlayDelegation feature",
    )
    patches: Patches = {}
    fields = set()
    for reference in binary.references(feature):
        enabled = next(
            (pc for pc in range(reference, reference + 4 * 24, 4) if is_bl(binary.word(pc))),
            None,
        )
        if enabled is None or binary.word(enabled + 4) & 0xFFF8001F != 0x36000000:  # tbz w0, #0
            continue
        load, first, second = (binary.word(enabled + 8 + 4 * i) for i in range(3))
        if load & 0xFFC00000 != 0xF9400000:  # ldr xM, [xN, #fractional_scale_manager_v1_]
            continue
        manager = load & 0x1F
        if first == 0xF100001F | manager << 5 and second & 0xFFFFFFE0 == 0x1A9F17E0:
            patches[enabled + 16] = (
                second,
                0x52800020 | second & 0x1F,
            )  # cset wD, eq -> mov wD, #1
        elif first & 0xFFFFFFE0 == 0x2A1F03E0 and second & 0xFF00001F == 0xB5000000 | manager:
            patches[enabled + 16] = (second, NOP)  # mov wD, wzr; cbnz xM, false
        else:
            continue
        fields.add((load >> 10) & 0xFFF)
    if not patches or len(fields) != 1:
        fail(f"ShouldUseOverlayDelegation's checks: {len(patches)} sites on fields {fields}")
    return patches


def square_rounded_overlays(binary: Binary) -> Patches:
    sites = []
    for fail_pc in binary.pcs_where(binary.words[:-3] == MOV_W0_MASK_FILTER_NOT_SUPPORTED):
        exit_, success, rejoin = fail_pc + 4, fail_pc + 8, fail_pc + 12
        if not (
            is_b(binary.word(exit_))
            and binary.word(success) == MOV_W0_WZR
            and is_branch(binary.word(rejoin))
            and branch_target(rejoin, binary.word(rejoin))
            == branch_target(exit_, binary.word(exit_))
        ):
            continue
        for test in binary.branches_to(fail_pc):
            word = binary.word(test)
            ldrb = binary.word(test - 8)
            if (
                word & 0xFF00001F == 0x54000000 | NE
                and binary.word(test - 4) == CMP_W8_1
                and ldrb & 0xFFC0001F == 0x39400008  # ldrb w8, [xN, #supports_mask_filter]
                and binary.word(test - 12) & 0xFFF8001F == 0x36000000  # tbz w0, #0, success
                and branch_target(test - 12, binary.word(test - 12)) == success
            ):
                sites.append((test, word, success))
    test, word, success = only(sites, "FromDrawQuadResource's mask-filter refusal")
    return {test: (word, b_cond(test, success, NE))}


def cut_clipped_overlays(binary: Binary) -> Patches:
    """HandleClipAndSubsampling, inlined: cbz w8 (requires_overlay) jumps past it to where the priority hint is
    chosen, whose hardware-protection branch the code within assumes: that goes to the choice a video gets.
    """
    from_draw_quad = binary.function_start(next(iter(square_rounded_overlays(binary))))
    sites = []
    for call in binary.calls_to(from_draw_quad):
        for test in range(call + 4, call + 4 * CLIP_TEST_REACH, 4):
            word, delegated = binary.word(test), binary.word(test - 4)
            if word & CBZ_MASK != CBZ_W8 or delegated & TBNZ_BIT0_MASK != TBNZ_BIT0:
                continue
            hint = branch_target(test, word)
            again, protected = binary.word(hint), hint + 4
            if (
                branch_target(test - 4, delegated) == hint
                and again & CBZ_MASK == CBZ_W8
                and binary.word(protected) == MOV_W8_HARDWARE_PROTECTION
            ):
                sites.append((test, word, protected, branch_target(hint, again)))
    test, word, protected, unprotected = only(sites, "FromTextureQuad's clip of protected video")
    return {
        test: (word, NOP),
        protected: (MOV_W8_HARDWARE_PROTECTION, b(protected, unprotected)),
    }


def scissor_to_content_bounds(binary: Binary) -> Patches:
    bounds = only(
        [
            (binary.word(pc + 8) >> 10) & 0xFFF
            for pc in binary.pcs_where(binary.words == LDR_X0_GPU)
            if binary.word(pc + 4) == LDR_W4_ORIGIN
            and binary.word(pc + 8) & ADD_X3_X19_MASK == ADD_X3_X19
            and binary.word(pc + 12) == LDRB_W2_MSAA
        ],
        "GrGLOpsRenderPass::onBegin's content bounds",
    )
    sites = [
        (pc, (binary.word(pc - 4 * k) >> 16) & 0x1F)
        for pc in binary.pcs_where(binary.words == LDR_X8_DIMENSIONS)
        if binary.word(pc + 4) == STP_PIPELINE_BOUNDS
        for k in range(1, PASS_REGISTER_SEARCH + 1)
        if binary.word(pc - 4 * k) & MOV_X20_MASK == MOV_X20
    ]
    load, render_pass = only(sites, "GrGLOpsRenderPass::onBindPipeline's pipeline bounds")
    return {
        load: (LDR_X8_DIMENSIONS, ldur_q0(render_pass, bounds)),
        load + 4: (STP_PIPELINE_BOUNDS, STR_Q0_PIPELINE_BOUNDS),
    }


def keep_composited_videos(binary: Binary) -> Patches:
    sites = [
        pc
        for pc in binary.pcs_where(binary.words == MOV_W8_BOTH_THRESHOLDS)
        if binary.word(pc + 4) & STRH_W8_X0_MASK == STRH_W8_X0
        and binary.word(pc + 8) == TRACKER_RATE_LOW
        and binary.word(pc + 12) == TRACKER_RATE_HIGH
    ]
    pc = only(sites, "OverlayProcessorUsingStrategy's prioritization config")
    return {pc: (MOV_W8_BOTH_THRESHOLDS, MOV_W8_CHANGING_ONLY)}


def render_muted_audio_offset(binary: Binary) -> int:
    """render_muted_audio_'s offset in AudioRendererImpl, from SetRenderMutedAudio: the flag compared
    with its argument and stored, then the volume compared with 0."""
    offsets = [
        offset
        for pc in binary.pcs_where(binary.words & LDRB_W9_X0_MASK == LDRB_W9_X0)
        if binary.word(pc + 4) == AND_W8_W1_1
        for window in [[binary.word(pc + 4 * k) for k in range(2, SETTER_SEARCH + 2)]]
        if CMP_W9_W8 in window
        and FCMP_S0_ZERO in window
        and any(word & LDR_S0_X0_MASK == LDR_S0_X0 for word in window)
        for offset in [(binary.word(pc) >> 10) & 0xFFF]
        if STRB_W8_X0 | offset << 10 in window
    ]
    return only(offsets, "AudioRendererImpl::SetRenderMutedAudio")


def keeps_w8(word: int) -> bool:
    """A word that leaves w8 alone: no branch, and w8 only as a store's source."""
    is_store = word & 0x3B400000 == 0x39000000
    return not is_branch(word) and (is_store or word & 0x1F != 8)


def loads_one_f(binary: Binary, start: int, end: int) -> bool:
    return any(
        word & MOVZ_MASK == MOVZ and (word >> 5) & 0xFFFF == ONE_F_HIGH
        for word in (binary.word(pc) for pc in range(start, end, 4))
    )


def render_muted_audio(binary: Binary) -> Patches:
    """The constructor's clear: w8 holds 1 since a mov nothing after it overwrites, and the function
    before it sets volume_ to 1.0f."""
    offset = render_muted_audio_offset(binary)
    clear = STRB_WZR_X19 | offset << 10
    sites = [
        pc
        for pc in binary.pcs_where(binary.words == clear)
        for k in range(1, CONSTRUCTOR_SEARCH + 1)
        if binary.word(pc - 4 * k) == MOV_W8_1
        and all(keeps_w8(binary.word(pc - 4 * j)) for j in range(1, k))
        and loads_one_f(binary, binary.function_start(pc), pc)
    ]
    pc = only(sites, "AudioRendererImpl's constructor clearing render_muted_audio_")
    return {pc: (clear, STRB_W8_X19 | offset << 10)}


def stateful_hevc(binary: Binary) -> Patches:
    sites = []
    for log in binary.references(
        *binary.strings("../../media/gpu/v4l2/v4l2_stateful_video_decoder.cc")
    ):
        after = [binary.word(log + 4 * i) for i in range(1, BLOCK_REACH)]
        if binary.word(log) & 0x1F != LOG_FILE_REGISTER or MOV_W1_UNSUPPORTED_CODEC not in after:
            continue
        for start in range(log, log - 4 * BLOCK_REACH, -4):
            sites += [
                pc
                for pc in binary.branches_to(start)
                if binary.word(pc) & 0xFF00001F == 0x54000000 | EQ
            ]
    site = only(sites, "V4L2StatefulVideoDecoder::Decode's HEVC branch")
    return {site: (binary.word(site), NOP)} | reordering_inputs(binary)


def reordering_inputs(binary: Binary) -> Patches:
    sites = []
    for pc in binary.matches(INPUT_BUFFERS):
        flag, count = binary.word(pc) & 0x1F, binary.word(pc + 4) & 0x1F
        past = branch_target(pc + 8, binary.word(pc + 8))
        if binary.word(past - 8) == MOV_W_1 | flag and binary.word(past - 4) == MOV_W_16 | count:
            sites.append(pc + 4)
    site = only(sites, "V4L2StatefulVideoDecoder::Initialize's input buffers")
    word = binary.word(site)
    return {site: (word, word & ~(0xFFFF << 5) | INPUT_BUFFERS_REORDERING << 5)}


class LostDecoder:
    """V4L2StatefulVideoDecoder hears of a decoder that gave its session up. Its log lines on the way
    give their room."""

    def __init__(self, binary: Binary) -> None:
        self.binary = binary
        self.enqueue = self.function("Error while queuing input |media_buffer|!")
        self.dequeue = self.function("Failed dequeueing from |CAPTURE_queue_|")
        self.wait = self.function("Poll()ing for events failed")

    def function(self, log: str) -> int:
        binary = self.binary
        found = {binary.function_start(pc) for pc in binary.references(*binary.strings(log))}
        return only(sorted(found), f"the function of {log!r}")

    def within(self, function: int, pattern: list[tuple[int, int]]) -> list[int]:
        end = function + 4 * FUNCTION_SEARCH_LIMIT
        return [
            pc
            for pc in self.binary.matches(pattern)
            if function <= pc < end and self.binary.function_start(pc) == function
        ]

    def one(self, function: int, pattern: list[tuple[int, int]], what: str) -> int:
        return only(self.within(function, pattern), what)

    def target(self, pc: int) -> int:
        return branch_target(pc, self.binary.word(pc))

    def given_up(self, room: range) -> range:
        """A log line's block, entered at its start alone."""
        pcs, targets = self.binary.branch_pcs, self.binary.branch_targets
        into = (targets > room.start) & (targets < room.stop)
        if np.any(into & ~((pcs >= room.start) & (pcs < room.stop))):
            fail(f"a branch lands in the log line at {room.start:#x}")
        return room

    def failed_input(self) -> dict[int, int]:
        """A failed DQBUF of OUTPUT fails the flush, or else the oldest packet still waiting, by the
        way a failed QBUF takes."""
        binary, function = self.binary, self.enqueue
        word = binary.word
        drained = find(binary, function, LABEL_REACH, 0xFFF8001F, 0x36000000, "drained input")
        log = self.target(drained)
        given_up = find(binary, log, LABEL_REACH, 0xFFFFFFFF, MOV_W19_WZR, "end of the log")
        given_up = find(binary, given_up + 4, LABEL_REACH, 0xFFFFFFFF, MOV_W19_WZR, "log's end")
        room = self.given_up(range(log, given_up + 8, 4))
        writable = word(find(binary, drained, LABEL_REACH, *NO_WRITABLE_BUFFER, "writable buffer"))
        _, take = self.within(function, ANY_WAITING)[:2]
        taken = find(binary, take, 2 * LABEL_REACH, 0xFF00001F, CBZ_X20, "packet taken")
        flush = immediate(word(self.one(function, [KEEP_FLUSH_CALLBACK], "flush_cb_")))
        status = self.one(
            function, [(0xFFFFFFFF, MOV_W1_PLATFORM_DECODE_FAILURE)], "platform decode failure"
        )
        failing = only(
            sorted(
                {
                    self.target(pc)
                    for pc in self.within(function, [(0xFF00001F, 0x5400000C)])
                    if status - 4 * BLOCK_REACH <= self.target(pc) < status
                }
            ),
            "failed QBUF",
        )
        ended = self.one(
            function,
            [(0xFFFFFFFF, MOV_W19_WZR), (0xFFFFFFFF, ADD_X1_X20_8)],
            "packet's release",
        )
        release = find(binary, ended, LABEL_REACH, *RELEASE_WRITABLE[0], "writable's release")
        code: Code = [
            writable,
            LDR_X28_X21 | flush << 10,
            (CBZ_X28, "waiting"),
            STR_XZR_X21 | flush << 10,
            MOV_X20_XZR,
            (B, "failing"),
            "waiting",
            *(word(take + 4 * i) for i in range(3)),
            (0x54000001, "take"),  # b.ne
            MOV_W19_WZR,
            (B, "exit"),
            "taken",
            word(release),  # no writable buffer: from here
            (TBZ_W8_BIT0, "failing"),
            (CBZ_X20, "no packet"),
            (B, "queue"),
            "ended",
            MOV_W19_WZR,
            (CBZ_X20, "release"),
            (B, "packet's release"),
        ]
        labels = {
            "failing": failing,
            "take": take,
            "exit": self.target(given_up + 4),
            "no packet": self.target(taken),
            "queue": taken + 4,
            "release": release,
            "packet's release": ended + 4,
        }
        words = lay_out(code, [room], labels)
        at = label_pcs(code, room)
        return words | {taken: b(taken, at["taken"]), ended: b(ended, at["ended"])}

    def failed_poll(self) -> dict[int, int]:
        """Any answer for the device is acted on: an error as if there were a picture to read."""
        binary, function = self.binary, self.wait
        answered = self.one(function, POLL_ANSWERED, "poll's answer")
        nothing = self.one(function, NOTHING_ANSWERED, "poll's other answers") + 8
        done = find(binary, nothing, BLOCK_REACH, 0xFF00001F, 0x5400000B, "VLOG's level")
        code: Code = [
            (B, "done"),
            "read",
            TST_TO_READ,
            (0x54000000, "no picture"),  # b.eq
            (B, "picture"),
        ]
        labels = {
            "done": self.target(done),
            "no picture": self.target(answered + 8),
            "picture": answered + 12,
        }
        room = self.given_up(range(nothing, done, 4))
        read = label_pcs(code, room)["read"]
        return lay_out(code, [room], labels) | {
            answered: TST_ANY_ANSWER,
            answered + 8: b(answered + 8, read),
        }

    def failed_output(self) -> dict[int, int]:
        """The input first: once it failed there is nothing more to do. CAPTURE may not exist yet. A
        failed CAPTURE ends a flush. The poll goes on only while a buffer is queued: with none it
        answers POLLERR at once."""
        binary, function = self.binary, self.dequeue
        word = binary.word
        read = self.one(function, CAPTURE_READ, "CAPTURE's memory")
        log = self.one(function, CAPTURE_LOG, "CAPTURE's log")
        end = self.one(function, CAPTURE_END, "CAPTURE's end")
        count = self.one(function, QUEUED_COUNT, "OUTPUT's count")
        flush = find(binary, count + 24, 2, 0xFFC003FF, LDR_X8_X19, "flush_cb_")
        capture = immediate(word(read))
        client = immediate(word(find(binary, function, LABEL_REACH, 0xFFC003FF, 0xF9400008, "")))
        rearm = self.target(end + 12)
        if self.target(end + 4) != self.enqueue or self.target(log + 8) > end:
            fail("CAPTURE's end has another shape")
        code: Code = [
            (0x3700001C, "read"),  # tbnz w28, #0
            MOV_X0_X19,
            (0x94000000, "enqueue"),
            MOV_X20_X27,
            (B, "flush"),
            "start",
            (0x94000000, "enqueue"),
            (TBZ_W0_BIT0, "exit"),
            LDR_X9_X19 | capture << 10,
            (CBZ_X9, "no capture"),
            LDR_X8_X19 | client << 10,
            ADD_X8_4,
            LDR_W9_X9_MEMORY,
            (B, "started"),
            "no capture",
            word(count),
            *(word(count + 4 * i) for i in range(1, 5)),
            (CBZ_X8, "exit"),
            MOV_X0_X19,
            (0x94000000, "rearm"),
            (B, "exit"),
            "end",
            (TBZ_W0_BIT0, "ended"),
            word(count),
            *(word(count + 4 * i) for i in range(1, 5)),
            (CBNZ_X8, "go on"),
            LDR_X9_X19 | capture << 10,
            *(word(count + 4 * i) for i in range(1, 5)),
            (CBZ_X8, "ended"),
            "go on",
            MOV_X0_X19,
            (B, "poll"),
        ]
        labels = {
            "read": self.target(log + 8),
            "enqueue": self.enqueue,
            "flush": flush,
            "exit": self.target(end + 20),
            "started": read + 16,
            "rearm": rearm,
            "ended": end + 16,
            "poll": end + 12,
        }
        room = self.given_up(range(log, labels["read"], 4))
        at = label_pcs(code, room)
        return lay_out(code, [room], labels) | {
            read + 12: b(read + 12, at["start"]),
            end + 8: b(end + 8, at["end"]),
        }

    def patches(self) -> Patches:
        words = self.failed_input() | self.failed_poll() | self.failed_output()
        old = {pc: self.binary.word(pc) for pc in words}
        return {pc: (old[pc], word) for pc, word in words.items() if old[pc] != word}


def immediate(word: int) -> int:
    """The 12-bit immediate of an ADD, a load or a store, unscaled."""
    return word >> 10 & 0xFFF


def find(binary: Binary, start: int, reach: int, mask: int, value: int, what: str) -> int:
    """The first instruction from start, within reach, whose bits under mask are value."""
    for pc in range(start, start + 4 * reach, 4):
        if binary.word(pc) & mask == value:
            return pc
    fail(f"no {what} after {start:#x}")


def next_calls(binary: Binary, start: int, count: int) -> list[int]:
    calls = [pc for pc in range(start, start + 4 * LABEL_REACH, 4) if is_bl(binary.word(pc))]
    return [branch_target(pc, binary.word(pc)) for pc in calls[:count]]


def labels(binary: Binary, log: int, stream: str) -> bool:
    """A log line made just before log names the stream: "video" or "audio"."""
    at = {
        binary.offset(target)
        for pc in range(log - 4 * LABEL_REACH, log, 4)
        if is_adrp(binary.word(pc))
        for _, target in binary.uses(pc)
    }
    return any(binary.data[a : a + len(stream)] == stream.encode() for a in at)


@dataclass
class DecoderRestart:
    """DecoderStream<video>::OnDecodeDone's last branch, where a decode failed after the first frame:
    it logs the error and gives the video up. It now drops the failed decoder's work, as the branch
    above it does before the first frame, and selects a decoder from a new list, which is given the
    frames held since the last key frame."""

    site: int
    words: list[int]
    cleanup: int
    unused: int
    unused_end: int
    reset: int  # the callback of a seek's reset, beside the reader's

    @classmethod
    def found(cls, binary: Binary, held: "HeldFrames") -> "DecoderRestart":
        log = only(
            [
                pc
                for pc in binary.references(*binary.strings(" decode error!"))
                if labels(binary, pc, "video")
            ],
            "the video decode error's log",
        )
        start = binary.function_start(log)
        site = find(binary, log, LABEL_REACH, 0xFFFFFFFF, MOV_W8_ERROR_STATE, "error state")
        done = find(binary, site, LABEL_REACH, 0xFF00001F, 0xB4000008, "return without a reader")
        # the fallback before the first frame: weak pointers dropped, nothing pending, no end of stream
        state = only(
            [pc for pc in range(start, log, 4) if binary.word(pc) == MOV_W9_REINITIALIZING],
            "the fallback's state",
        )
        drop = state - 12
        if binary.word(drop) & 0xFFC003FF != ADD_X0_X19 or not is_bl(binary.word(drop + 4)):
            fail(f"no weak pointers dropped at {drop:#x}")
        fields = find(binary, state, 4, 0xFFE00FFF, LDR_X8_X21_PRE, "stream's fields")
        base = immediate(binary.word(fields)) >> 2
        pending = base + 4 * immediate(
            binary.word(find(binary, state, 5, 0xFFC003FF, STR_WZR_X21, "pending count"))
        )
        end_of_stream = base + immediate(
            binary.word(find(binary, state, 5, 0xFFC003FF, STRB_WZR_X21, "end of stream"))
        )
        # ReinitializeDecoder(), the tail call: it finalizes the selector, prepends the decoder, begins a selection
        tail = only(
            [
                branch_target(pc + 4, binary.word(pc + 4))
                for pc in range(start, log, 4)
                if binary.word(pc) == AUTIASP and is_b(binary.word(pc + 4))
            ],
            "ReinitializeDecoder()",
        )
        selector = find(binary, tail, LABEL_REACH, 0xFFC003FF, ADD_X0_X0, "decoder selector")
        finalize, _, begin = next_calls(binary, selector, 3)
        # the end of the error result's cleanup by its kind, given up too: room for the caves
        kinds = find(binary, done, LABEL_REACH, 0xFF00001F, B_GT, "the error result's cleanup")
        unused = branch_target(kinds, binary.word(kinds))
        words = held.offer(site, held.dropping(unused + 4 * VP9_CAVE_LENGTH))
        drop_site = site + 4 * len(words)
        words += [
            binary.word(drop),
            bl(drop_site + 4, branch_target(drop + 4, binary.word(drop + 4))),
            STR_WZR_X19 | pending // 4 << 10,
            STRB_WZR_X19 | end_of_stream << 10,
            MOV_W8_REINITIALIZING,
            STR_W8_STATE,
            ADD_X0_X19 | immediate(binary.word(selector)) << 10,
            bl(drop_site + 28, finalize),
            MOV_X0_X19,
            bl(drop_site + 36, begin),
        ]
        words.append(b(site + 4 * len(words), branch_target(done, binary.word(done))))
        end = 4 + next(
            pc for pc in range(kinds, kinds + 4 * LABEL_REACH, 4) if is_b(binary.word(pc))
        )
        unused_end = 4 + next(
            pc
            for pc in range(unused, unused + 4 * LABEL_REACH, 4)
            if is_b(binary.word(pc)) and branch_target(pc, binary.word(pc)) < site
        )
        reader = binary.word(done - 4)
        if reader & 0xFFC003FF != LDR_X8_X19:
            fail(f"no reader loaded at {done - 4:#x}")
        reset = 8 * immediate(reader) + 8
        return cls(site, words, end, unused, unused_end, reset)


@dataclass
class HeldFrames:
    """DecoderStream<video> saves each frame for the next decoder until the first picture, then none.
    From there on it now holds the last key frame and up to FRAMES_HELD - 1 after it. Cleared, the queue
    begins at 0 again, so its end is its length. The first picture drops them only of a decoder still
    taking an earlier one's: a frame no decoder takes would be offered for ever. A seek while the next
    decoder is chosen resets neither it nor the queue: the frames from before it are dropped as they
    would go to that decoder."""

    site: int  # the test that saves no more frames
    save: int
    skip: int
    buffer: int
    produced: int
    queue: int
    key_frame: int
    destroy: int
    free: int
    handed_on: int  # where they go to the next decoder: OnDecoderSelected's copy of the queue
    first_picture: int  # where a decoder's first picture drops them
    going_on: int  # past that
    being_decoded: int  # how many of an earlier decoder's frames this one has in work

    @classmethod
    def found(cls, binary: Binary) -> "HeldFrames":
        decode = only(
            [
                binary.function_start(pc)
                for pc in binary.references(*binary.strings("VideoDecoderStream::Decode"))
            ],
            "DecoderStream<video>::DecodeInternal",
        )
        callers = {binary.function_start(pc) for pc in binary.calls_to(decode)}
        start = only(
            [pc for pc in binary.matches(SAVE_FRAME) if binary.function_start(pc) in callers],
            "saved frame",
        )
        queue = immediate(binary.word(start + 12))
        # cleared where the stream's configuration changes: destroyed one by one, then their memory freed
        load = find(
            binary,
            binary.function_start(start),
            FUNCTION_SEARCH_LIMIT,
            0xFFFFFFFF,
            LDR_X1_X19 | (queue + 16) // 8 << 10,
            "cleared queue",
        )
        destroy = find(binary, load, LABEL_REACH, 0xFC000000, 0x94000000, "destroyed frames")
        free = find(binary, destroy + 4, LABEL_REACH, 0xFC000000, 0x94000000, "freed queue")
        # a buffer's flags: is_key_frame_, then is_end_of_stream_
        flags = only(
            [
                pc
                for pc in range(decode, decode + 4 * LABEL_REACH, 4)
                if binary.word(pc) & LDRB_W8_X19_MASK == LDRB_W8_X19
                and binary.word(pc + 4) & 0xFFF8001F == TBNZ_W8_BIT1
            ],
            "end of stream's flag",
        )
        fallback = queue + 32
        handed_on = only(
            [
                pc
                for pc in binary.matches(
                    [
                        (0xFFFFFFFF, ADD_X0_X19 | fallback << 10),
                        (0xFFFFFFFF, ADD_X1_X19 | queue << 10),
                        (0xFC000000, 0x94000000),
                    ]
                )
                if binary.function_start(pc)
                == binary.function_start(selected_video_decoder(binary))
            ],
            "saved frames handed on",
        )
        first_picture = only(
            [
                pc + 4 * len(FIRST_PICTURE)
                for pc in binary.matches(FIRST_PICTURE)
                if binary.word(pc + 4 * len(FIRST_PICTURE)) == LDR_X1_X20 | (queue + 16) // 8 << 10
            ],
            "first picture",
        )
        over = first_picture - 4 * len(FIRST_PICTURE) + 4
        taken = {
            4 * immediate(binary.word(pc + 8))
            for pc in binary.matches(FALLBACK_TAKEN)
            if binary.word(pc) == STR_X8_X19 | (fallback + 16) // 8 << 10
        }
        return cls(
            site=start + 8,
            save=start + 12,
            skip=start + 24,
            buffer=binary.word(start + 4) & 0x1F,
            produced=immediate(binary.word(start)),
            queue=queue,
            key_frame=immediate(binary.word(flags)),
            destroy=branch_target(destroy, binary.word(destroy)),
            free=branch_target(free, binary.word(free)),
            handed_on=handed_on,
            first_picture=first_picture,
            going_on=branch_target(over, binary.word(over)),
            being_decoded=only(sorted(taken), "count of an earlier decoder's frames"),
        )

    def keeping(self, drop: int) -> list[int]:
        """In place of the drop at the first picture."""
        fallback = self.queue + 32
        words = [
            LDR_X8_X20 | (fallback + 16) // 8 << 10,
            LDR_X9_X20 | (fallback + 24) // 8 << 10,
            LDR_W10_X20 | self.being_decoded // 4 << 10,
            CMP_X8_X9,
            CCMP_W10_0_EQ,
            b_cond(self.first_picture + 20, self.going_on, EQ),
            MOV_X21_X19,
            MOV_X19_X20,
            bl(self.first_picture + 32, drop),
            MOV_X19_X21,
            b(self.first_picture + 40, self.going_on),
        ]
        if self.first_picture + 4 * len(words) > self.going_on:
            fail(f"{len(words)} words do not fit at {self.first_picture:#x}")
        return words

    def seek_cave(self, cave: int, drop: int, reset: int) -> list[int]:
        return [
            LDR_X8_X19 | reset // 8 << 10,
            CBZ_X8_TWO_ON,
            bl(cave + 8, drop),
            ADD_X0_X19 | (self.queue + 32) << 10,
            b(cave + 16, self.handed_on + 4),
        ]

    def dropping(self, cave: int) -> int:
        """Where cave() has the call that drops the held frames."""
        return cave + 4 * HOLD_LENGTH

    def cave(self, cave: int) -> list[int]:
        drop = self.dropping(cave)
        end = self.queue + 24
        hold = [
            LDRB | self.key_frame << 10 | self.buffer << 5 | 8,
            TBZ_W8_THREE_ON,
            bl(cave + 8, drop),
            b(cave + 12, self.save),
            LDR_X8_X19 | end // 8 << 10,
            SUB_X8_1,
            CMP_X8 | (FRAMES_HELD - 1) << 10,
            b_cond(cave + 28, self.skip, HS),  # none held, or as many as may be
            b(cave + 32, self.save),
        ]
        return hold + [
            PUSH_FRAME,
            LDR_X1_X19 | (self.queue + 16) // 8 << 10,
            LDR_X2_X19 | end // 8 << 10,
            ADD_X0_X19 | self.queue << 10,
            bl(drop + 16, self.destroy),
            LDR_X0_X19 | self.queue // 8 << 10,
            bl(drop + 24, self.free),
            ADD_X0_X19 | self.queue << 10,
            STP_ZEROS_X0,
            STP_ZEROS_X0_16,
            POP_FRAME,
            RET,
        ]

    def offer(self, pc: int, drop: int) -> list[int]:
        """The held frames left for the next decoder, unless some after them were not held; a frame
        still being read then joins them, as before the first picture."""
        return [
            LDR_X8_X19 | (self.queue + 24) // 8 << 10,
            CMP_X8 | FRAMES_HELD << 10,
            B_LO_TWO_ON,
            bl(pc + 12, drop),
            STRB_WZR_X19 | self.produced << 10,
        ]


def selected_video_decoder(binary: Binary) -> int:
    return only(
        [
            pc
            for pc in binary.references(*binary.strings(" decoding, config: "))
            if labels(binary, pc, "video")
        ],
        "the selected video decoder's log",
    )


def parameter_sets_at_key_frames(binary: Binary) -> Patches:
    """FFmpegH264ToAnnexBBitstreamConverter::ConvertPacket sends a file's parameter sets with its first
    packet, by a flag of its own, so no decoder starts at a later key frame. It now asks the packet's
    flags in the place of its own, as the converter of H.265 sends them with each key frame."""
    data = only(binary.matches(PACKET_CONVERTED), "the H.264 converter's test of its flag")
    size = binary.word(data + 28)
    if size & 0xFFC003E0 != LDR_W_X20:
        fail(f"no packet's size loaded at {data + 28:#x}")
    asked, turned = data + 12, data + 20
    flags = LDR_W8_X20 | (immediate(size) + FLAGS_AFTER_SIZE) << 10
    return {
        asked: (binary.word(asked), flags),
        turned: (binary.word(turned), binary.word(turned) | TBNZ_NOT_TBZ),
    }


def skip_unparsed_vp9(binary: Binary, cave: int) -> tuple[int, list[int]]:
    """VP9Decoder::Decode takes a frame its parser refuses as fatal, though a decoder started between
    key frames has not seen its references and would skip it: before the first key frame, a frame that
    is no key frame now ends the buffer instead."""
    sites = []
    for log in binary.references(*binary.strings("Invalid profile: ")):
        start = binary.function_start(log)
        sites += [
            pc
            for pc in range(start, log, 4)
            if binary.word(pc) == CMP_W0_2
            and binary.word(pc + 8) == CMP_W0_1
            and is_bl(binary.word(pc - 4))
            and binary.word(pc + 16) & 0xFF00001F == CBNZ_W0
        ]
    result = only(sites, "VP9Decoder::Decode's parser result")
    skip, invalid = (branch_target(pc, binary.word(pc)) for pc in (result + 4, result + 12))
    if binary.word(invalid) != MOV_X0_X19:
        fail(f"no SetError() at {invalid:#x}")
    parse = binary.callee(result - 4)
    argument = max(
        pc
        for pc in range(result - 4 * LABEL_REACH, result, 4)
        if binary.word(pc) & 0xFFC003FF == ADD_X0_X19
    )
    parser = immediate(binary.word(argument))
    copies = [
        pc
        for pc in range(parse, parse + 4 * PARSER_REACH, 4)
        if binary.word(pc) & 0xFFC0001F == ADD_X1
        and binary.word(pc + 4) & 0xFFE0FFFF == MOV_X0
        and binary.word(pc + 8) & 0xFFE0001F == MOV_W2
        and is_bl(binary.word(pc + 12))
    ]
    header = immediate(binary.word(only(copies, "the parser's frame header")))
    frame_type = parser + header + 4
    return invalid, [
        LDR_W8_VP9_STATE,
        CMP_W8_1,
        b_cond(cave + 8, cave + 28, EQ),
        LDR_W8_X19 | frame_type // 4 << 10,
        CBZ_W8_THREE_ON,
        MOV_W0_2,
        b(cave + 24, skip),
        MOV_X0_X19,
        b(cave + 32, invalid + 4),
    ]


def restart_decoder(binary: Binary, cave: int) -> tuple[Patches, list[int]]:
    held = HeldFrames.found(binary)
    restart = DecoderRestart.found(binary, held)
    invalid, skip = skip_unparsed_vp9(binary, restart.unused)
    holding = restart.unused + 4 * VP9_CAVE_LENGTH
    caves = skip + held.cave(holding)
    if len(skip) != VP9_CAVE_LENGTH or restart.unused + 4 * len(caves) > restart.unused_end:
        fail(f"{len(caves)} words do not fit at {restart.unused:#x}")
    # the blocks are given up: entered at the site, else only from one another
    ends = [
        (restart.site, restart.cleanup),
        (restart.unused, restart.unused_end),
        (held.first_picture, held.going_on),
    ]
    if restart.site + 4 * len(restart.words) > restart.cleanup:
        fail(f"{len(restart.words)} words do not fit at {restart.site:#x}")
    pcs, targets = binary.branch_pcs, binary.branch_targets
    inside = np.any([(pcs >= start) & (pcs < end) for start, end in ends], axis=0)
    entered = np.any([(targets >= start) & (targets < end) for start, end in ends], axis=0)
    if np.any(entered & (targets != restart.site) & ~inside):
        fail(f"a branch lands in the given-up block at {restart.site:#x}")
    blocks = (
        (restart.site, restart.words),
        (restart.unused, caves),
        (held.first_picture, held.keeping(held.dropping(holding))),
    )
    patches = {
        start + 4 * i: (binary.word(start + 4 * i), word)
        for start, words in blocks
        for i, word in enumerate(words)
    }
    patches[invalid] = (MOV_X0_X19, b(invalid, restart.unused))
    patches[held.site] = (binary.word(held.site), tbnz_w8_bit0(held.site, holding))
    patches[held.handed_on] = (binary.word(held.handed_on), b(held.handed_on, cave))
    seek = held.seek_cave(cave, held.dropping(holding), restart.reset)
    return {pc: (old, new) for pc, (old, new) in patches.items() if old != new}, seek


def reuse_frames_as_allocated(binary: Binary) -> Patches:
    """The test's own words, its width and height compared as one, take the lengths of the first lines."""
    helper = only(
        [
            binary.function_start(trace)
            for trace in binary.references(
                *binary.strings("PlatformVideoFramePool::OnFrameReleased")
            )
        ],
        "OnFrameReleased's trace event",
    )
    start = binary.function_start(only(sorted(binary.calls_to(helper)), "OnFrameReleased"))
    tests = [pc for pc in binary.matches(FRAME_TEST) if start <= pc < helper]
    test = only(tests, "OnFrameReleased's test of a frame")
    pcs = [test + 4 * i for i in range(len(FRAME_TEST))]
    if np.any(np.isin(binary.branch_targets, pcs[1:])):
        fail(f"a branch lands in the test at {test:#x}")
    size = immediate(binary.word(test)) + SIZE_IN_LAYOUT
    differs = branch_target(pcs[3], binary.word(pcs[3]))
    words = [
        *(binary.word(pc) for pc in pcs[:3]),
        b_cond(pcs[3], pcs[10], EQ),
        ldur_x(8, 19, size + PLANES_AFTER_SIZE),
        ldur_x(9, 21, PLANES_AFTER_SIZE),
        ldur_x(8, 8, 0),
        ldur_x(9, 9, 0),
        CMP_X8_X9,
        b_cond(pcs[9], differs, NE),
        ldur_x(8, 19, size),
        ldur_x(9, 21, 0),
        CMP_X8_X9,
        b_cond(pcs[13], differs, NE),
    ]
    return {pc: (binary.word(pc), word) for pc, word in zip(pcs, words) if binary.word(pc) != word}


class HiddenDamage:
    """cc::DamageTracker::UpdateDamageTracking adds up what each layer changes in its target, back to
    front. What an opaque layer wholly hides is not drawn, as OcclusionTracker has it, so its damage is
    dropped as that layer is reached: the call for the layer's target, before the layer's own damage is
    added, goes through a cave."""

    def __init__(self, binary: Binary) -> None:
        visit = only(binary.matches(LAYER_VISIT), "UpdateDamageTracking's visit to a layer")
        self.site = visit + 4
        self.render_target = binary.callee(self.site)
        self.layer = binary.word(visit) >> 16 & 0x1F
        self.tracker = (binary.word(visit + 24) >> 10 & 0xFFF) * 8
        self.find_flags(binary, visit)
        self.find_accumulator(binary, visit)
        self.effect_index = self.w_offset(
            binary, self.render_target, LDR_W9_X0_MASK, LDR_W9_X0, "effect_tree_index_"
        )
        self.find_occlusion_test(binary)
        self.sorting_context = only(
            [
                pc
                for pc in binary.matches(SORTING_CONTEXT)
                if binary.word(pc + 4 * SORTING_CONTEXT_LOAD) & LDR_W0_X8_MASK == LDR_W0_X8
                and binary.word(pc + 4 * SORTING_CONTEXT_LOAD + 4) == RET
            ],
            "LayerImpl::GetSortingContextId",
        )
        self.copy_required = only(
            [
                pc
                for pc in binary.matches(COPY_REQUIRED)
                if any(
                    binary.word(pc + 4 * i) & TST_TWO_FLAGS_MASK == TST_TWO_FLAGS
                    for i in range(FLAGS_SEARCH)
                )
            ],
            "RenderSurfaceImpl::CopyOfOutputRequired",
        )

    @staticmethod
    def w_offset(binary: Binary, start: int, mask: int, value: int, what: str) -> int:
        return (binary.word(find(binary, start, VISIT_SEARCH, mask, value, what)) >> 10 & 0xFFF) * 4

    def find_flags(self, binary: Binary, visit: int) -> None:
        """The loop skips a layer that contributes to nothing drawn, then asks for its target's index."""
        opaque = only(binary.matches(VISIBLE_OPAQUE), "LayerImpl::VisibleOpaqueRegion")
        bit = binary.word(opaque + 8) >> 19 & 0x1F
        self.flags = binary.word(opaque + 4) >> 10 & 0xFFF
        self.opaque_and_drawn = 1 << bit | 1 << bit + DRAWS_CONTENT_AFTER_OPAQUE
        self.visible_rect = binary.word(opaque + 20) >> 10 & 0xFFF
        skips = [
            pc
            for pc in range(visit - 4 * VISIT_SEARCH, visit, 4)
            if binary.word(pc) & LDRB_W8_MASK == LDRB_W8 | self.layer << 5
            and binary.word(pc) >> 10 & 0xFFF == self.flags
            and binary.word(pc + 4) & TBZ_W8_BIT6_MASK == TBZ_W8_BIT6
        ]
        skip = only(skips, "a layer that contributes to nothing")
        if bit + CONTRIBUTES_AFTER_OPAQUE != 6:
            fail("LayerImpl's flags moved")
        self.target_effect_index = next_calls(binary, skip, 1)[0]

    def find_accumulator(self, binary: Binary, visit: int) -> None:
        """damage_for_this_update_, whose reasons_ and is_valid_rect_ are read as a layer's are added."""
        register = binary.word(visit + 24) & 0x1F
        loads = [
            pc
            for pc in range(visit, visit + 4 * TRACKER_SEARCH, 4)
            if all(binary.word(pc + i) & LDRB_MASK == LDRB for i in (0, 4))
            and all(binary.word(pc + i) >> 5 & 0x1F == register for i in (0, 4))
        ]
        found = {
            valid
            for reasons, valid in (
                (binary.word(pc) >> 10 & 0xFFF, binary.word(pc + 4) >> 10 & 0xFFF) for pc in loads
            )
            if reasons - valid == ACCUMULATED_REASONS
        }
        self.accumulator = only(sorted(found), "damage_for_this_update_")

    def find_occlusion_test(self, binary: Binary) -> None:
        """OcclusionTracker::MarkOccludedBehindLayer copies the layer's transform, asks whether it keeps
        rects upright, then for the target, and later maps the opaque rect inward."""
        tests = [
            (call, copy)
            for call in sorted(binary.calls_to(self.render_target))
            if is_bl(binary.word(call - 12)) and binary.word(call - 8) & 0xFFF8001F == 0x36000000
            for copy in range(call - 4 * TRANSFORM_SEARCH, call, 4)
            if binary.word(copy) & ADD_X8_MASK == ADD_X8
            and binary.word(copy) >> 5 & 0x1F == binary.word(call - 4) >> 16 & 0x1F  # the layer
        ]
        target, copy = only(tests, "OcclusionTracker's transform test")
        self.upright = binary.callee(target - 12)
        self.transform = binary.word(copy) >> 10 & 0xFFF
        last = max(call for call in binary.calls_to(self.render_target) if 0 <= call - target < 200)
        self.map_enclosed = next_calls(binary, last + 4, 2)[1]

    def cave(self, at: int) -> list[int]:
        code: list[int] = []
        leave = at + 4 * (HIDDEN_CAVE_LENGTH - 5)
        rect = self.accumulator + ACCUMULATED_RECT

        def pc() -> int:
            return at + 4 * len(code)

        def call(function: int) -> None:
            code.extend([adrp(pc(), 16, function), ADD_X16_X16 | (function & 0xFFF) << 10, BLR_X16])

        def leave_on(condition: int) -> None:
            code.append(b_cond(pc(), leave, condition))

        code += [BTI_C, 0xA9BD7BFD, 0x910003FD]  # stp x29, x30, [sp, #-0x30]!; mov x29, sp
        code += [0xA90153F3, 0xA9025BF5, 0xAA0003F3]  # x19..x22 saved; x19 = the layer
        call(self.render_target)
        code += [0xAA0003F4]  # x20 = its target, the result
        code += [0x39400268 | self.flags << 10, 0x52800009 | self.opaque_and_drawn << 5]
        code += [0x6A28013F]  # bics wzr, w9, w8
        leave_on(NE)
        code += [0xF9400295 | self.tracker // 8 << 10]  # ldr x21, [x20, #damage_tracker_]
        code += [0x394002A8 | self.accumulator << 10]  # ldrb w8, [x21, #is_valid_rect_]
        code.append(b_cond(pc(), leave, 0) & 0x00FFFFE0 | CBZ_W8_ANY)
        # w8..w11 = the damage's x, y, right, bottom
        code += [0x294026A8 | rect // 4 << 15, 0x29402EAA | (rect + 8) // 4 << 15]
        code += [0x6B0A011F, 0x7A4B1124]  # cmp w8, w10; ccmp w9, w11, #Z, ne: empty
        leave_on(EQ)
        code += [MOV_X0_X19]
        call(self.target_effect_index)
        # cmp w0, w8: the target's effect and the layer's
        code += [0xB9400268 | self.effect_index // 4 << 10, 0x6B08001F]
        leave_on(NE)
        code += [MOV_X0_X19]
        call(self.sorting_context)
        code.append(b_cond(pc(), leave, 0) & 0x00FFFFE0 | CBNZ_W0_ANY)
        code += [0x91000276 | self.transform << 10, 0xAA1603E0]  # x22 = x0 = the draw transform
        call(self.upright)
        code += [0x7200001F]  # tst w0, #1
        leave_on(EQ)
        code += [0xAA1603E0, 0x91000261 | self.visible_rect << 10]  # x0; x1 = visible_layer_rect
        call(self.map_enclosed)
        code += [0xD360FC08, 0x0B010009]  # w8 = y; w9 = x + width
        code += [0xD360FC2A, 0x0B0A010A]  # w10 = height; w10 = y + height
        # w11..w14 = the damage's x, y, right, bottom
        code += [0x294032AB | rect // 4 << 15, 0x29403AAD | (rect + 8) // 4 << 15]
        code += [0x6B00017F, 0x7A48A188]  # cmp w11, w0; ccmp w12, w8, #N, ge
        code += [0x7A4DA128, 0x7A4EA148]  # ccmp w9, w13, #N, ge; ccmp w10, w14, #N, ge
        leave_on(LT)
        surfaces = self.accumulator + ACCUMULATOR_BYTES
        code += [0xA9405AB3 | surfaces // 8 << 15]  # x19, x22 = contributing_surfaces_
        loop = pc()
        code += [0xEB16027F, b_cond(pc() + 4, pc() + 36, EQ), 0xF8418660]  # x0 = *x19, 24 bytes on
        call(self.copy_required)
        code += [0x7200001F, b_cond(pc() + 4, loop, EQ), b(pc() + 8, leave)]
        code += [0xF80002BF | rect << 12, 0xF80002BF | rect + 8 << 12]  # stur xzr: no damage
        code += [0xAA1403E0, 0xA94153F3, 0xA9425BF5, 0xA8C37BFD, RET]
        assert len(code) == HIDDEN_CAVE_LENGTH
        return code


class UnreadPasses:
    """viz::DirectRenderer::DrawFrame draws every helper pass before it asks whether the root pass, which
    reads them, is drawn. In a frame that skips the root it now skips them too, and marks each that changed
    as never drawn: ComputeScissorRectForRenderPass has such a pass drawn whole when it is next read. A frame
    with a copy request or a cached pass is drawn as before. The code goes where two histograms of the
    pixels drawn were, and their first use's set-up."""

    def __init__(self, binary: Binary) -> None:
        start = only(
            sorted(
                {
                    binary.function_start(pc)
                    for pc in binary.references(*binary.strings("DirectRenderer::DrawFrame"))
                }
            ),
            "DirectRenderer::DrawFrame",
        )
        loop = only(
            [pc for pc in binary.matches(PASS_LOOP) if 0 < pc - start < 4 * FUNCTION_SEARCH_LIMIT],
            "DrawFrame's loop over the passes",
        )
        word = [binary.word(loop + 4 * i) for i in range(len(PASS_LOOP))]
        self.site = loop + 8
        self.renderer = word[0] >> 5 & 0x1F
        self.next, self.end = word[1] & 0x1F, word[1] >> 10 & 0x1F
        self.root_damage_size = immediate(word[13]) * 4
        if immediate(word[15]) * 4 != self.root_damage_size + 4:
            fail("the root's damage moved")
        self.partial_swap = immediate(word[17])
        self.no_full_redraw = immediate(word[20]) * 4
        # the vector DrawFrame has just freed: room for an empty rect
        freed = [
            pc
            for pc in binary.branches_to(loop)
            if binary.word(pc) & 0xFF00001F == 0xB4000000
            and binary.word(pc - 4) & 0xFFC003FF == 0xF94003E0
        ]
        self.empty_rect = immediate(binary.word(only(freed, "a freed vector") - 4)) * 8
        self.find_rooms(binary, loop)
        self.find_pass(binary, branch_target(loop + 40, word[10]))

    def find_rooms(self, binary: Binary, loop: int) -> None:
        after = loop + 4 * len(PASS_LOOP)
        root_drawn = find(binary, after, LABEL_REACH, 0xFC000000, 0x94000000, "the root's own draw")
        self.histograms = root_drawn + 4
        virtual_call = [
            (0xFFFFFFFF, 0xF9400008 | self.renderer << 5),  # ldr x8, [xRenderer]
            (0xFFFFFFFF, MOV_X0 | self.renderer << 16),
            (0xFFC003FF, 0xF9400108),  # ldr x8, [x8, #FinishDrawingFrame]
            (0xFFFFFFFF, 0xD63F0100),  # blr x8
        ]
        self.go_on = next(
            (
                pc
                for pc in range(self.histograms, self.histograms + 4 * LABEL_REACH, 4)
                if all(binary.word(pc + 4 * i) & m == v for i, (m, v) in enumerate(virtual_call))
            ),
            0,
        )
        inside = range(self.histograms, self.go_on, 4)
        set_up = [
            branch_target(pc, binary.word(pc))
            for pc in inside
            if binary.word(pc) & 0xFFF8001F == 0x36000008  # tbz w8, #0: the second one's first use
        ]
        self.set_up = only(set_up, "a histogram's set-up")
        self.set_up_end = 4 + next(
            (
                pc
                for pc in range(self.set_up, self.set_up + 4 * LABEL_REACH, 4)
                if is_b(binary.word(pc)) and branch_target(pc, binary.word(pc)) in inside
            ),
            self.set_up,
        )
        rooms = [inside, range(self.set_up, self.set_up_end, 4)]
        for room, name in zip(rooms, ("TotalPixelsRendered", "TotalPixelsRenderedNarrow")):
            at = binary.references(*binary.strings(f"Compositing.DirectRenderer.{name}"))
            if not at or not any(pc in room for pc in at):
                fail(f"{name} is not drawn where it was")
        entered = {
            target
            for pc, target in zip(binary.branch_pcs.tolist(), binary.branch_targets.tolist())
            if any(target in room for room in rooms) and not any(pc in room for room in rooms)
        }
        if entered != {self.histograms}:
            fail("the histograms are entered elsewhere")

    def find_pass(self, binary: Binary, draw_pass: int) -> None:
        def within(pattern: list[tuple[int, int]], what: str) -> list[int]:
            found = [
                pc
                for pc in binary.matches(pattern)
                if 0 < pc - draw_pass < 4 * FUNCTION_SEARCH_LIMIT
            ]
            at = only(found, what)
            return [binary.word(at + 4 * i) for i in range(len(pattern))]

        skip = within(CAN_SKIP_PASS, "CanSkipRenderPass")
        self.cached = immediate(skip[0])
        self.copy_requests = (skip[7] >> 15 & 0x7F) * 8
        self.id = immediate(skip[11])
        self.is_allocated = immediate(skip[13]) * 8
        drawn = within(SET_DRAWN_RECT, "SetRenderPassBackingDrawnRect")
        self.set_drawn_rect = immediate(drawn[3]) * 8
        if immediate(drawn[4]) != self.id:
            fail("a pass's id moved")
        self.damage_size = immediate(within(PASS_DAMAGE, "a pass's damage")[1]) * 16 + 8

    def code(self) -> Code:
        this, at, end = self.renderer, self.next, self.end
        load_table = 0xF9400008 | this << 5  # ldr x8, [xRenderer]
        renderer_first = MOV_X0 | this << 16
        cmp_ends = 0xEB00001F | end << 16 | at << 5
        root = 0xD100200A | end << 5  # sub x10, xEnd, #8: the root is the last pass
        return [
            0x29400008 | self.root_damage_size // 4 << 15 | 9 << 10 | this << 5,  # ldp w8, w9
            UMULL_X8_W8_W9,
            (CBNZ_X8, "draw"),  # damaged: the root is drawn
            0x39400008 | self.partial_swap << 10 | this << 5,
            0xB94003E9 | self.no_full_redraw // 4 << 10,  # ldr w9, [sp, #]
            AND_W8_W8_W9,
            (TBZ_W8_BIT0, "draw"),
            0xAA0003E8 | at << 16,  # mov x8, xNext
            "look",
            root,
            CMP_X8_X10,
            (B_EQ, "skip"),
            LDR_X9_X8_POST,
            0x3940012B | self.cached << 10,  # ldrb w11, [x9, #cache_render_pass]
            (TBNZ_W11_BIT0, "draw"),
            0xA940352C | self.copy_requests // 8 << 15,  # ldp x12, x13, [x9, #copy_requests]
            CMP_X12_X13,
            (B_EQ, "look"),
            "draw",
            cmp_ends,
            (B, "back"),
            "skip",
            root,
            0xEB0A001F | at << 5,  # cmp xNext, x10
            (B_EQ, "done"),
            0xF8408409 | at << 5,  # ldr x9, [xNext], #8
            0x29402928 | self.damage_size // 4 << 15,  # ldp w8, w10, [x9, #damage_rect's size]
            UMULL_X8_W8_W10,
            (CBZ_X8, "skip"),  # nothing changed: its picture stays good
            load_table,
            0x91000121 | self.id << 10,  # add x1, x9, #id
            renderer_first,
            0xF9400108 | self.is_allocated // 8 << 10,
            BLR_X8,
            (TBZ_W0_BIT0, "skip"),
            0xF85F8009 | at << 5,  # ldur x9, [xNext, #-8]
            load_table,
            0xA9007FFF | self.empty_rect // 8 << 15,  # stp xzr, xzr, [sp, #]
            0x91000121 | self.id << 10,
            0x910003E2 | self.empty_rect << 10,  # add x2, sp, #
            renderer_first,
            0xF9400108 | self.set_drawn_rect // 8 << 10,
            BLR_X8,
            (B, "skip"),
            "done",
            MOV_X0 | end << 16 | at,  # mov xNext, xEnd
            (B, "draw"),
        ]

    def patches(self, binary: Binary) -> Patches:
        rooms = [
            range(self.histograms + 4, self.go_on, 4),
            range(self.set_up, self.set_up_end, 4),
        ]
        words = lay_out(self.code(), rooms, {"back": self.site + 4})
        words[self.histograms] = b(self.histograms, self.go_on)
        words[self.site] = b(self.site, self.histograms + 4)
        return {pc: (binary.word(pc), word) for pc, word in words.items()}


class WholePixels:
    """blink::PropertyTreeManager::UpdateConditionalRenderSurfaceReasons asks for a surface for each element
    scaled in 2D with two layers or more: the edges of two that meet could let the background through. Where
    the element's origin and all its layers' edges lie on whole pixels none are blended, and the surface
    changes no pixel. The constant the function stores is now asked of a cave: 0 there. The layers' quads
    then lie in the page's own pass, where viz leaves out what an opaque layer hides."""

    def __init__(self, binary: Binary) -> None:
        self.site = only(binary.matches(SCALED_REASON), "a scaled element's reason for a surface")
        start = binary.function_start(self.site)
        self.reason = binary.word(self.site) >> 5 & 0xFFFF

        def within(pattern: list[tuple[int, int]], what: str) -> int:
            found = [pc for pc in binary.matches(pattern) if 0 < pc - start < 4 * WHOLE_SPAN]
            return found[0] if found else fail(f"no {what}")

        counted = within(COUNTED_LAYER, "layer counted for its effect")
        if not any(
            binary.word(pc) == LAYERS_OF_X27 for pc in range(counted - 4 * WHOLE_REACH, counted, 4)
        ):
            fail("the layers moved")
        self.flags = immediate(binary.word(counted + 4))
        self.drawn_bit = binary.word(counted + 8) >> 19 & 0x1F
        sequence = immediate(binary.word(counted + 24)) * 4
        self.effect = immediate(binary.word(counted + 36)) * 4
        if (sequence - self.effect, self.flags - sequence) != (
            SEQUENCE_AFTER_EFFECT,
            FLAGS_AFTER_SEQUENCE,
        ):
            fail("cc::Layer's fields moved")
        self.transform = self.effect - TRANSFORM_BEFORE_EFFECT
        self.offset = sequence + OFFSET_AFTER_SEQUENCE
        stored = only(binary.matches(STORE_BOUNDS), "cc::Layer::SetBounds")
        self.bounds = immediate(binary.word(stored + 8)) * 8
        size = within(EFFECT_NODE_SIZE, "size of an EffectNode")
        self.node_size = binary.word(size) >> 5 & 0xFFFF
        parent = within(PARENT_OF_EFFECT, "effect's parent")
        self.parent = immediate(binary.word(size + 12)) - immediate(binary.word(parent + 4))
        self.find_transforms(binary)

    def find_transforms(self, binary: Binary) -> None:
        frame = only(binary.matches(PARENT_FRAME), "a transform's parent frame")
        self.transform_tree = immediate(binary.word(frame + 24)) * 8
        offsets = {immediate(binary.word(frame + at)) * 4 for at in (8, 20)}
        if offsets != {PARENT_FRAME_ID} or binary.word(frame) >> 5 & 0xFFFF != self.node_size:
            fail("cc::TransformNode's fields moved")
        # EnsureCompositorTransformNode's answer, stored in each effect made
        stores = [
            immediate(binary.word(call + 4)) * 4
            for call in binary.calls_to(binary.function_start(frame))
            if binary.word(call + 4) & 0xFFC0001F == 0xB9000000
        ]
        self.effect_transform = only(
            sorted({offset for offset in stores if stores.count(offset) > 1}),
            "an effect's transform",
        )

    def cave(self, at: int) -> list[int]:
        def load_w(register: int, base: int, offset: int) -> int:
            return 0xB9400000 | offset // 4 << 10 | base << 5 | register

        def field(offset: int) -> int:
            return 0x910000CE | offset << 10  # add x14, x6, #

        # x8 = the effect's id, x11 = the effects, x19 = this, x24 = has_child_surface, x27 = the layers;
        # w17 = a node's size, x7 = the transforms, v0 = two points on their way to the screen
        code: Code = [
            BTI_C,
            0x38686B0E,  # ldrb w14, [x24, x8]: blended or filtered by itself
            (CBNZ_W14, "apart"),
            0xF9400267 | self.transform_tree // 8 << 10,  # ldr x7, [x19, #]
            0xF94000E7,  # ldr x7, [x7]
            0xA9400760,  # ldp x0, x1, [x27]
            0x52800011 | self.node_size << 5,  # mov w17, #
            0x9BB12D05,  # umaddl x5, w8, w17, x11
            load_w(5, 5, self.effect_transform),
            0x6F00E400,  # movi v0.2d, #0: the element's origin
            "up",
            0x9BB11CA6,  # umaddl x6, w5, w17, x7
            field(MOVED_BY_CC),
            0xF94001CE,  # ldr x14, [x14]
            0xB10005DF,  # cmn x14, #1: both none
            (B_NE, "apart"),
            0x394000CE | LOCAL_IS_WHOLE << 10,  # ldrb w14, [x6, #]
            (TBNZ_W14_BIT0, "apart"),
            field(ORIGIN),
            0x4D40CDC2,  # ld1r {v2.2d}, [x14]
            field(LOCAL_SCALE),
            0x4DDFCDC3,  # ld1r {v3.2d}, [x14], #8
            0x4D40CDC4,  # ld1r {v4.2d}, [x14]: translation
            field(POST_TRANSLATION),
            0x4D40CDC5,  # ld1r {v5.2d}, [x14]
            field(SCROLL_OFFSET),
            0x4D40CDC6,  # ld1r {v6.2d}, [x14]
            0x4EA2D400,  # fsub v0.4s, v0.4s, v2.4s
            0x6E23DC00,  # fmul v0.4s, v0.4s, v3.4s
            0x4E24D400,  # fadd v0.4s, v0.4s, v4.4s
            0x4E22D400,  # fadd v0.4s, v0.4s, v2.4s
            0x4E25D400,  # fadd v0.4s, v0.4s, v5.4s
            0x4EA6D400,  # fsub v0.4s, v0.4s, v6.4s
            load_w(5, 6, PARENT_ID),
            (TBZ_W5_BIT31, "up"),
            0x6E218801,  # frinta v1.4s, v0.4s
            0x6EA0D421,  # fabd v1.4s, v1.4s, v0.4s
            0x4F016762,  # movi v2.4s, #0x3b, lsl #24: 1/512 of a pixel
            0x6E21E441,  # fcmge v1.4s, v2.4s, v1.4s
            0x6EB1A821,  # uminv s1, v1.4s
            0x1E26002E,  # fmov w14, s1
            (CBZ_W14, "apart"),
            "next",
            0xEB01001F,  # cmp x0, x1
            (B_EQ, "whole"),
            0xF8408403,  # ldr x3, [x0], #8
            0x39400064 | self.flags << 10,  # ldrb w4, [x3, #]
            (0x36000004 | self.drawn_bit << 19, "next"),  # tbz w4
            load_w(4, 3, self.effect),
            "climb",
            0x6B08009F,  # cmp w4, w8
            (B_EQ, "mine"),
            (B_LT, "next"),  # a parent's id is below its children's
            0x9BB12C85,  # umaddl x5, w4, w17, x11
            load_w(4, 5, self.parent),
            (B, "climb"),
            "mine",
            0xFC400060 | self.offset << 12,  # ldur d0, [x3, #]
            0xFD400061 | self.bounds // 8 << 10,  # ldr d1, [x3, #]
            0x0E21D821,  # scvtf v1.2s, v1.2s
            0x0E20D421,  # fadd v1.2s, v1.2s, v0.2s
            0x6E180420,  # mov v0.d[1], v1.d[0]: two opposite corners
            load_w(5, 3, self.transform),
            (B, "up"),
            "apart",
            0x5280000D | self.reason << 5,
            RET,
            "whole",
            0x2A1F03ED,  # mov w13, wzr
            RET,
        ]
        room = range(at, at + 4 * WHOLE_CAVE_LENGTH, 4)
        words = lay_out(code, [room], {})
        assert len(words) == WHOLE_CAVE_LENGTH
        return [words[pc] for pc in room]


def way_to_caves(
    binary: Binary, hidden: HiddenDamage, whole: WholePixels, junction: int
) -> Patches:
    """Both sites call the one stepping stone within their reach, which jumps on to the junction."""
    stone = stepping_stone(binary, hidden.site)
    jump = [adrp(stone, 16, junction), ADD_X16_X16 | (junction & 0xFFF) << 10, BR_X16]
    return {site: (binary.word(site), bl(site, stone)) for site in (hidden.site, whole.site)} | {
        stone + 4 * i: (0, word) for i, word in enumerate(jump)
    }


def junction_cave(at: int, site: int, cave: int) -> list[int]:
    """The cave for the call that came from the site; any other goes on to the words that follow."""
    back = site + 4
    code = [BTI_C, adrp(at + 4, 17, back), ADD_X17_X17 | (back & 0xFFF) << 10, CMP_X30_X17]
    return [*code, b_cond(at + 4 * len(code), cave, EQ)]


def main(source: str, destination: str) -> None:
    binary = Binary(source)
    overlay = OverlayCheck(binary)
    hidden = HiddenDamage(binary)
    unread = UnreadPasses(binary)
    whole = WholePixels(binary)
    cave = binary.padding(
        CLIP_CAVE_LENGTH
        + JUNCTION_LENGTH
        + HIDDEN_CAVE_LENGTH
        + WHOLE_CAVE_LENGTH
        + SEEK_CAVE_LENGTH
    )
    junction = cave + 4 * CLIP_CAVE_LENGTH
    hidden_cave = junction + 4 * JUNCTION_LENGTH
    whole_cave = hidden_cave + 4 * HIDDEN_CAVE_LENGTH
    restart, seek_cave = restart_decoder(binary, whole_cave + 4 * WHOLE_CAVE_LENGTH)
    patches = (
        es_fallback(binary)
        | sampler_limit(binary)
        | overlay.patches(binary, cave)
        | no_av1(binary)
        | fractional_overlays(binary)
        | square_rounded_overlays(binary)
        | cut_clipped_overlays(binary)
        | scissor_to_content_bounds(binary)
        | keep_composited_videos(binary)
        | render_muted_audio(binary)
        | stateful_hevc(binary)
        | LostDecoder(binary).patches()
        | restart
        | parameter_sets_at_key_frames(binary)
        | reuse_frames_as_allocated(binary)
        | way_to_caves(binary, hidden, whole, junction)
        | unread.patches(binary)
    )
    for pc, (instruction, _) in patches.items():
        if binary.word(pc) != instruction:
            fail(f"{pc:#x} changed under the patch")
    words = {pc: replacement for pc, (_, replacement) in patches.items()}
    caves = (
        overlay.cave(cave)
        + junction_cave(junction, whole.site, whole_cave)
        + hidden.cave(hidden_cave)
        + whole.cave(whole_cave)
        + seek_cave
    )
    words |= {cave + 4 * i: instruction for i, instruction in enumerate(caves)}
    shutil.copy(source, destination)
    with open(destination, "r+b") as out:
        for pc, word in words.items():
            out.seek(binary.offset(pc))
            out.write(struct.pack("<I", word))
    for pc, (instruction, replacement) in patches.items():
        print(f"{pc:#x}: {instruction:#010x} -> {replacement:#010x}")
    print(f"cave at {cave:#x}, {len(caves)} words")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
