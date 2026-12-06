"""A clip's elementary stream, and FFmpeg's trace of its headers, as the checks read them."""

from __future__ import annotations

import re

# the Cedrus mapping: its controls, written out on the host, against FFmpeg's own parse

TRACE_ELEMENT = re.compile(r"\]\s+(\d+)\s+(\S+)\s+([01]+) = (-?\d+)$")


# the rebuilds, replayed from captures under the sanitizers, against the clips' own headers

# the clip's elementary stream as the rebuild writes it: muxer, its demuxer, bitstream filter
ELEMENTARY = {
    "H264": ("h264", "h264", ["-bsf:v", "h264_mp4toannexb"]),
    "HEVC": ("hevc", "hevc", ["-bsf:v", "hevc_mp4toannexb"]),
    "VP9": ("ivf", "ivf", ["-bsf:v", "vp9_superframe_split"]),
    "VP8": ("ivf", "ivf", []),
    "MPEG2": ("mpeg2video", "mpegvideo", []),
    "JPEG": ("mjpeg", "mjpeg", []),
    # FFmpeg cannot trace these: headers.py parses the clip itself
    # the VOL from the MP4's extradata ahead of each I-VOP
    "MPEG4": ("m4v", "m4v", ["-bsf:v", "dump_extra=freq=keyframe"]),
    "H263": ("h263", "h263", []),
    "VC1": ("vc1", "vc1", []),
}


# what the rebuilds write otherwise, for the codecs headers.py parses, and why
PARSED_OTHERWISE = {
    # an Advanced Simple VOL of the version its tools need, low delay, no VBV or fixed rate
    "MPEG4": r"random_accessible_vol|video_object_type_indication|is_object_layer_identifier"
    r"|video_object_layer_verid|video_object_layer_priority|aspect_ratio_info|par_\w+"
    r"|vol_control_parameters|chroma_format|low_delay|vbv_parameters|fixed_vop_\w+"
    r"|newpred_enable|reduced_resolution_vop_enable|bits_per_pixel",
    # VA has no TR: pictures are counted
    "H263": r"temporal_reference",
    # level 4, unknown rates, no display extension or HRD; coded size as the maximum
    "VC1": r"LEVEL|FRMRTQ_POSTPROC|BITRTQ_POSTPROC|DISPLAY_EXT|DISP_\w+|ASPECT_RATIO_FLAG"
    r"|FRAMERATE_FLAG|COLOR_FORMAT_FLAG|HRD_\w+|CODED_SIZE_FLAG|CODED_WIDTH|CODED_HEIGHT"
    # STRUCT_C's reserved bits, as a current encoder sets them
    r"|RES_\w+",
}
