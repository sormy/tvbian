"""The Cedrus mapping: its controls, written out on the host, against FFmpeg's own parse."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import headers
from common import Line, REFUSED, Setup, run
from clips import Clip
from elementary import ELEMENTARY, PARSED_OTHERWISE, TRACE_ELEMENT
from decode import decode_args

# per picture or per slice, in decode order; the rest once per sequence, compared as a set
MAPPED_SEQUENCES = {
    "first_mb_in_slice",
    "slice_type",
    "idr_pic_id",
    "pic_order_cnt_lsb",
    "slice_qp_delta",
    "disable_deblocking_filter_idc",
    "header_bit_size",
    "picture_coding_type",
    "intra_dc_precision",
    "picture_structure",
    "f_code[0][0]",
    "f_code[1][1]",
    "alternate_scan",
    "slice_segment_address",
    "slice_pic_order_cnt_lsb",
    "collocated_ref_idx",
    "num_entry_point_offsets",
    "entry_point_offset_minus1",
    "frame_type",
    "first_part_size",
    "show_frame",
    "base_q_idx",
    "loop_filter_level",
    "loop_filter_sharpness",
    "header_size_in_bytes",
    "frame_context_idx",
    "refresh_frame_context",
    "segmentation_enabled",
    "PTYPE",
    "PQINDEX",
    "vop_coding_type",
    "intra_dc_vlc_thr",
    "vop_fcode_forward",
    "macroblock_number",
    "quant_scale",
}
SLICE_DATA_ELEMENTS = {"cabac_alignment_one_bit"}
# what Cedrus decodes through the request API: VC-1's Main profile it refuses
MAPPED_PROFILES = (
    "H264", "HEVC", "VP8", "VP9", "MPEG2", "MPEG4", "H263", "VC1Advanced", "VC1Simple",
)  # fmt: skip
H264_SLICE_TYPES = 5


def trace(clip: Path) -> dict[str, list[int]]:
    """FFmpeg's parse of the clip's headers; a slice header's end as header_bit_size."""
    rc, log = run(
        ["ffmpeg", "-nostdin", "-v", "debug", "-i", str(clip), "-c", "copy"]
        + ["-bsf:v", "trace_headers", "-f", "null", "-"]
    )
    values: dict[str, list[int]] = {}
    slice_end = -1
    for line in log.splitlines():
        if "Slice Header" in line or "Packet:" in line:
            if slice_end >= 0:
                values.setdefault("header_bit_size", []).append(slice_end)
            slice_end = 0 if "Slice Header" in line else -1
            continue
        found = TRACE_ELEMENT.search(line)
        if not found:
            continue
        position, name, bits, value = found.groups()
        # one list for every slice's entry points, as the controls carry them
        name = re.sub(r"^(entry_point_offset_minus1)\[\d+\]$", r"\1", name)
        if slice_end >= 0 and name not in SLICE_DATA_ELEMENTS:
            slice_end = max(slice_end, int(position) + len(bits))
        number = int(value) % H264_SLICE_TYPES if name == "slice_type" else int(value)
        values.setdefault(name, []).append(number)
    if slice_end >= 0:
        values.setdefault("header_bit_size", []).append(slice_end)
    return values


def mapping_case(setup: Setup, name: str, clip: Clip) -> Iterator[Line]:
    key = f"mapping.{name}"
    path = setup.clips / f"{name}.{clip.container}"
    dump = setup.work / f"{name}.controls"
    env = dict(setup.env(), VAAPI_ENGINE="v4l2-request", VAAPI_REQUEST_DUMP=str(dump))
    run(
        ["ffmpeg", "-nostdin", "-v", "error"]
        + decode_args(setup)
        + ["-i", str(path), "-f", "null", "-"],
        env=env,
    )
    ours: dict[str, list[int]] = {}
    if dump.exists():
        for line in dump.read_text().splitlines():
            _, field, value = line.split()
            ours.setdefault(field, []).append(int(value))
    if not ours and name in REFUSED["sunxi-h616"]:
        yield key, "pass: refused"
        return
    if not ours:
        yield key, "failed: the request backend wrote no controls"
        return
    reference = (
        parsed_reference(setup, name, clip)
        if clip.profile.startswith(tuple(PARSED_OTHERWISE))
        else trace(path)
    )
    if reference is None:
        yield key, "not run: interlaced, pan-scan or postprocessed pictures, which headers.py does not read"
        return
    for field, values in sorted(ours.items()):
        if field not in reference:
            continue
        expected = reference[field]
        same = values == expected if field in MAPPED_SEQUENCES else set(values) == set(expected)
        if not same:
            yield key, f"failed: {field} {values[:8]} against FFmpeg's {expected[:8]}"
            return
    compared = sorted(field for field in ours if field in reference)
    yield key, f"pass: {len(compared)} fields: {' '.join(compared)}"


def parsed_reference(setup: Setup, name: str, clip: Clip) -> dict[str, list[int]] | None:
    """What headers.py reads from the clip's elementary stream for the codecs FFmpeg cannot trace."""
    path = setup.clips / f"{name}.{clip.container}"
    if clip.profile.startswith("VC1"):
        return headers.vc1_mapping(path.read_bytes())
    codec = "MPEG4" if clip.profile.startswith("MPEG4") else "H263"
    muxer, _, bsf = ELEMENTARY[codec]
    elementary = setup.work / f"{name}.elementary"
    run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(path), "-c:v", "copy"]
        + bsf
        + ["-f", muxer, str(elementary)]
    )
    data = elementary.read_bytes() if elementary.exists() else b""
    return headers.mpeg4_mapping(data) if codec == "MPEG4" else headers.h263_mapping(data)
