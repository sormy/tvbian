"""The rebuilds, replayed from captures under the sanitizers, against the clips' own headers."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from pathlib import Path

import headers
from common import CLIP_RATE, Line, Setup, last_line, run
from clips import CLIPS, CLOSED_SEEK_CLIPS, Clip, SEEK_CLIPS, SEEK_GOP, ivf, ivf_frames
from elementary import ELEMENTARY, PARSED_OTHERWISE, TRACE_ELEMENT
from decode import decode_args

# units a rebuild has no reason to carry
UNCARRIED_UNITS = re.compile(
    r"Supplemental|SEI|Access Unit Delimiter|Group of Pictures|User Data|Picture Timing"
    r"|Buffering Period|Recovery Point|Application Data"
)
# elements a profile's syntax leaves out, read as their inferred values
INFERRED = {
    "chroma_format_idc": 1,
    "bit_depth_luma_minus8": 0,
    "bit_depth_chroma_minus8": 0,
    "qpprime_y_zero_transform_bypass_flag": 0,
    "seq_scaling_matrix_present_flag": 0,
    "transform_8x8_mode_flag": 0,
    "pic_scaling_matrix_present_flag": 0,
    "deblocking_filter_override_enabled_flag": 0,
    "pps_deblocking_filter_disabled_flag": 0,
    "pps_beta_offset_div2": 0,
    "pps_tc_offset_div2": 0,
}
# what a rebuild writes otherwise, and why; every other element must match the clip's
REBUILT_OTHERWISE = {
    # High or High 10, level 5.1, one SPS; no cropping: VA has none, the client crops
    "H264": r"profile_idc|constraint_set\d_flag|reserved_zero_2bits|level_idc"
    r"|rbsp_stop_one_bit|rbsp_alignment_zero_bit"
    # VA gives the effective matrices: written out in the PPS, where the clip may fall back
    r"|seq_scaling_\w+|pic_scaling_\w+|delta_scale|second_chroma_qp_index_offset"
    # learned from the first inter slice: the IDR's PPS carries 0 until one comes
    r"|num_ref_idx_l[01]_default_active_minus1"
    r"|seq_parameter_set_id|frame_cropping_flag|frame_crop_\w+_offset"
    # the VUI: a reorder depth of 0 alone
    r"|vui_\w+|aspect_ratio\w*|sar_\w+|overscan\w*|video_signal\w*|video_format|video_full_range_flag"
    r"|colour_\w+|color_\w+|transfer_characteristics|matrix_coefficients|chroma_loc\w+"
    r"|chroma_sample_loc\w+|timing_info_present_flag|num_units_in_tick|time_scale"
    r"|fixed_frame_rate_flag|\w+_hrd_parameters_present_flag|pic_struct_present_flag"
    r"|bitstream_restriction_flag|motion_vectors_over_pic_boundaries_flag|max_bytes_per_pic_denom"
    r"|max_bits_per_mb_denom|log2_max_mv_length_\w+|max_num_reorder_frames|max_dec_frame_buffering"
    # SEI the rebuild has no use for
    r"|last_payload_\w+|payload_\w+|uuid_iso_iec_11578|user_data_\w+|sei_\w+",
    # VA has no deblocking_filter_control_present_flag: always 1, with VA's override and disable
    "HEVC": r"rbsp_stop_one_bit|rbsp_alignment_zero_bit|deblocking_filter_control_present_flag"
    # VA gives the effective lists: written out, where the clip may use the defaults
    r"|\w+_scaling_list_data_present_flag|scaling_list_\w+"
    r"|general_\w+|sub_layer_\w+|vps_\w+|sps_video_parameter_set_id|conformance_window_flag"
    r"|conf_win_\w+_offset|vui_\w+|sps_max_num_reorder_pics\[\d+\]|sps_max_latency_increase_plus1\[\d+\]"
    r"|sps_max_dec_pic_buffering_minus1\[\d+\]|sps_sub_layer_ordering_info_present_flag"
    r"|sps_extension_\w+|pps_extension_\w+|aspect_ratio\w*|sar_\w+|overscan\w*|video_\w+"
    r"|colour_\w+|transfer_characteristics|matrix_coeffs|chroma_loc\w+|chroma_sample_loc\w+"
    r"|neutral_chroma_indication_flag|field_seq_flag|frame_field_info_present_flag"
    r"|default_display_window_flag|bitstream_restriction_flag|\w+_hrd_parameters_present_flag"
    r"|last_payload_\w+|payload_\w+|uuid_iso_iec_11578|user_data_\w+|sei_\w+"
    # short-term sets carried inline in each slice, as VA gives them
    r"|num_short_term_ref_pic_sets|short_term_ref_pic_set_sps_flag|short_term_ref_pic_set_idx"
    r"|inter_ref_pic_set_prediction_flag|delta_idx_minus1|delta_rps_sign|abs_delta_rps_minus1"
    r"|used_by_curr_pic_flag|use_delta_flag|num_negative_pics|num_positive_pics"
    r"|delta_poc_s\d_minus1|used_by_curr_pic_s\d_flag",
    "VP9": r"$^",
    "VP8": r"$^",
    # a 25 Hz Main@High sequence of unknown rate, interlace allowed, low delay; no GOPs
    "MPEG2": r"aspect_ratio_information|frame_rate_code|bit_rate_value|bit_rate_extension"
    r"|vbv_buffer_size_\w+|vbv_delay|constrained_parameters_flag|profile_and_level_indication"
    r"|progressive_sequence|low_delay|frame_rate_extension_\w+|temporal_reference"
    r"|time_code|closed_gop|broken_link|marker_bit|load_\w+_quantiser_matrix|extra_bit_picture"
    r"|full_pel_\w+|\w+_f_code|chroma_420_type|composite_display_flag|user_data\w*"
    r"|video_format|colour_\w+|transfer_characteristics|matrix_coefficients"
    r"|display_\w+_size|sequence_display_extension\w*"
    # VA always loads the luma matrices, the defaults included
    r"|intra_quantiser_matrix|non_intra_quantiser_matrix|extension_start_code_identifier",
    # a DQT and DHT a table: the segment lengths
    "JPEG": r"Lq|Lh|Lp|Ap|Lc|Cm",
}
PARAMETER_UNITS = re.compile(r"Parameter Set|Sequence|Extension|Huffman|Quantization|Frame Header")


def trace_units(
    stream: Path, demuxer: list[str]
) -> tuple[dict[str, list[int]], dict[str, set[int]]]:
    """FFmpeg's parse: per-picture elements in order, parameter-set elements as sets."""
    rc, log = run(
        ["ffmpeg", "-nostdin", "-v", "debug"]
        + demuxer
        + ["-i", str(stream), "-c", "copy", "-bsf:v", "trace_headers", "-f", "null", "-"]
    )
    pictures: dict[str, list[int]] = {}
    parameters: dict[str, set[int]] = {}
    in_parameters = skipped = False
    for line in log.splitlines():
        if "[trace_headers" not in line:
            continue
        found = TRACE_ELEMENT.search(line)
        if not found:
            in_parameters = bool(PARAMETER_UNITS.search(line))
            skipped = bool(UNCARRIED_UNITS.search(line))
            continue
        if skipped:
            continue
        _, name, _, value = found.groups()
        if in_parameters:
            parameters.setdefault(name, set()).add(int(value))
        else:
            pictures.setdefault(name, []).append(int(value))
    return pictures, parameters


def length_prefixed(path: Path) -> list[bytes]:
    data = path.read_bytes()
    units, at = [], 0
    while at + 4 <= len(data):
        size = int.from_bytes(data[at : at + 4], "little")
        units.append(data[at + 4 : at + 4 + size])
        at += 4 + size
    return units


def start_code_units(data: bytes) -> list[bytes]:
    """Annex B NAL units, or MPEG-2's start-code units, without their start codes."""
    starts = [m.end() for m in re.finditer(b"\x00\x00\x01", data)]
    ends = [s - 3 for s in starts[1:]] + [len(data)]
    return [data[s:e].rstrip(b"\x00") for s, e in zip(starts, ends)]


def passed_through(
    codec: str, original: bytes, rebuilt: bytes
) -> tuple[list[bytes], list[bytes]] | None:
    """What a rebuild must carry byte for byte: the coded data VA hands over as it came."""
    if codec == "H264":
        return [u for u in start_code_units(original) if u[0] & 0x1F in (1, 5)], [
            u for u in start_code_units(rebuilt) if u[0] & 0x1F in (1, 5)
        ]
    if codec == "MPEG2":
        return [u for u in start_code_units(original) if 0x01 <= u[0] <= 0xAF], [
            u for u in start_code_units(rebuilt) if 0x01 <= u[0] <= 0xAF
        ]
    if codec == "JPEG":
        return [f[f.find(b"\xff\xda") :] for f in original.split(b"\xff\xd8")[1:]], [
            f[f.find(b"\xff\xda") :] for f in rebuilt.split(b"\xff\xd8")[1:]
        ]
    return None


def capture(setup: Setup, clip: Path, out: Path, part: Sequence[str] = ()) -> str:
    out.unlink(missing_ok=True)
    rc, log = run(
        ["ffmpeg", "-nostdin", "-v", "error"]
        + decode_args(setup)
        + [*part, "-i", str(clip), "-f", "null", "-"],
        env=dict(setup.env(), VAAPI_CAPTURE=str(out)),
    )
    return "" if out.exists() else f"no capture: {last_line(log)}"


def compare_fields(
    codec: str, kind: str, ours: list[headers.Fields], clips: list[headers.Fields]
) -> tuple[str, int]:
    """Each element's distinct values in our headers against the clip's: a failure, or a count."""
    otherwise = re.compile(PARSED_OTHERWISE[codec])
    names = {name for fields in ours + clips for name in fields}
    compared = 0
    for name in sorted(names):
        if otherwise.fullmatch(re.sub(r"\[\d+\]", "", name)):
            continue
        mine = sorted({f[name] for f in ours if name in f})
        theirs = sorted({f[name] for f in clips if name in f})
        if mine != theirs:
            return f"failed: {kind} {name}: {mine[:8]} against the clip's {theirs[:8]}", compared
        compared += 1
    return "", compared


# our VC-1 Simple and Main unit: STRUCT_C's 4 bytes, then the frame
RCV_STRUCT_C_BYTES = 4
# a codec's headers compared: the first failure, the elements compared, and the coded pictures,
# the clip's then ours, compared after
HeaderComparison = tuple[str, int, tuple[Sequence[object], Sequence[object]]]


def compare_mpeg4(original: bytes, units: list[bytes]) -> HeaderComparison:
    theirs = headers.start_code_units(original)
    ours = headers.start_code_units(b"".join(units))
    vol = range(headers.MPEG4_VOL_FIRST, headers.MPEG4_VOL_LAST + 1)
    failure, compared = compare_fields(
        "MPEG4", "VOL",
        [headers.mpeg4_vol(p) for c, p in ours if c in vol],
        [headers.mpeg4_vol(p) for c, p in theirs if c in vol],
    )  # fmt: skip
    vops = [[p for c, p in stream if c == headers.MPEG4_VOP] for stream in (theirs, ours)]
    return failure, compared, (vops[0], vops[1])


def compare_h263(original: bytes, units: list[bytes]) -> HeaderComparison:
    theirs = [headers.h263_picture(p) for p in headers.h263_pictures(original)]
    ours = [headers.h263_picture(u) for u in units]
    failure, compared = compare_fields(
        "H263", "picture", [f for f, *_ in ours], [f for f, *_ in theirs]
    )
    coded = [[tuple(data) for _, *data in pictures] for pictures in (theirs, ours)]
    return failure, compared, (coded[0], coded[1])


def compare_vc1_advanced(original: bytes, units: list[bytes]) -> HeaderComparison:
    """Sequence headers, then entry points, read with their sequence's leaky buckets."""
    theirs = headers.start_code_units(original)
    ours = headers.start_code_units(b"".join(units))
    sequences, entry_points = [], []
    for stream in (ours, theirs):
        sequence = [headers.vc1_sequence(p) for c, p in stream if c == headers.VC1_SEQUENCE]
        buckets = sequence[0]["HRD_NUM_LEAKY_BUCKETS"] if sequence else 0
        sequences.append(sequence)
        entry_points.append(
            [headers.vc1_entry_point(p, buckets) for c, p in stream if c == headers.VC1_ENTRY_POINT]
        )
    failure, compared = compare_fields("VC1", "sequence", *sequences)
    if not failure:
        failure, more = compare_fields("VC1", "entry point", *entry_points)
        compared += more
    coded = [
        [(c, p) for c, p in stream if c in headers.VC1_PICTURE_UNITS] for stream in (theirs, ours)
    ]
    return failure, compared, (coded[0], coded[1])


def compare_vc1_simple_main(original: bytes, units: list[bytes]) -> HeaderComparison:
    """STRUCT_C, the RCV header's sequence; each of our units carries the frame after its own."""
    struct_c, frames = headers.rcv(original)
    failure, compared = compare_fields(
        "VC1", "STRUCT_C",
        [headers.vc1_struct_c(u) for u in units],
        [headers.vc1_struct_c(struct_c)],
    )  # fmt: skip
    return failure, compared, (frames, [u[RCV_STRUCT_C_BYTES:] for u in units])


def compare_parsed(codec: str, profile: str, original: bytes, units: list[bytes]) -> str:
    """The rebuilt headers element by element, the coded pictures byte for byte."""
    if codec == "MPEG4":
        failure, compared, (theirs, ours) = compare_mpeg4(original, units)
    elif codec == "H263":
        failure, compared, (theirs, ours) = compare_h263(original, units)
    elif profile == "VC1Advanced":
        failure, compared, (theirs, ours) = compare_vc1_advanced(original, units)
    else:
        failure, compared, (theirs, ours) = compare_vc1_simple_main(original, units)
    if failure:
        return failure
    if theirs != ours:
        differ = next(
            (i for i, (a, b) in enumerate(zip(theirs, ours)) if a != b), min(len(theirs), len(ours))
        )
        return f"failed: {len(ours)} coded pictures, the clip's {len(theirs)}, differ from {differ}"
    return f"pass: {len(units)} pictures, {compared} elements, every coded picture bit-exact"


def rebuild_case(setup: Setup, unit_dir: Path, name: str, clip: Clip) -> Iterator[Line]:
    yield f"unit.rebuild.{name}", rebuild_verdict(setup, unit_dir, name, clip)


def rebuild_verdict(setup: Setup, unit_dir: Path, name: str, clip: Clip) -> str:
    """The clip's captured VA buffers replayed into a stream, against the clip's own."""
    codec = next(c for c in ELEMENTARY if clip.profile.startswith(c))
    path = setup.clips / f"{name}.{clip.container}"
    captured, replayed = setup.work / f"{name}.capture", setup.work / f"{name}.replayed"
    original, rebuilt = setup.work / f"{name}.original", setup.work / f"{name}.rebuilt"
    if not path.exists():
        return "no clip"
    failure = capture(setup, path, captured)
    if failure:
        return f"failed: {failure}"
    rc, log = run([str(unit_dir / "replay"), str(captured), str(replayed)])
    if rc != 0:
        return f"failed: replay: {last_line(log)}"
    muxer, demuxer, bsf = ELEMENTARY[codec]
    run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(path), "-c:v", "copy"]
        + bsf
        + ["-f", muxer, str(original)]
    )
    units = length_prefixed(replayed)
    if codec in PARSED_OTHERWISE:
        # an RCV file is VC-1's Simple and Main elementary form already
        source = path if clip.container == "rcv" else original
        return compare_parsed(codec, clip.profile, source.read_bytes(), units)
    if muxer == "ivf":
        rebuilt.write_bytes(ivf(units, b"VP90" if codec == "VP9" else b"VP80", clip.size))
        if ivf_frames(original) != units:
            return f"failed: {len(units)} frames differ from the clip's"
    else:
        rebuilt.write_bytes(b"".join(units))
    carried = passed_through(codec, original.read_bytes(), rebuilt.read_bytes())
    if carried and carried[0] != carried[1]:
        return f"failed: {len(carried[1])} coded units, the clip's {len(carried[0])}, differ"
    return compare_traced(codec, rebuilt, original, demuxer, len(units))


def compare_traced(codec: str, rebuilt: Path, original: Path, demuxer: str, pictures: int) -> str:
    """The rebuild's headers against the clip's, element by element, as FFmpeg traces them."""
    ours, theirs = trace_units(rebuilt, ["-f", demuxer]), trace_units(original, ["-f", demuxer])
    otherwise = re.compile(REBUILT_OTHERWISE[codec])
    # a parameter set's elements as their sorted distinct values: resent sets count once
    kinds = [
        (ours[0], theirs[0]),
        (
            {field: sorted(values) for field, values in ours[1].items()},
            {field: sorted(values) for field, values in theirs[1].items()},
        ),
    ]
    compared = 0
    for kind, (mine, clips) in enumerate(kinds):
        for field in sorted(set(mine) | set(clips)):
            if otherwise.fullmatch(re.sub(r"\[\d+\]", "", field)) or otherwise.fullmatch(field):
                continue
            if field in INFERRED:
                mine.setdefault(field, [INFERRED[field]])
                clips.setdefault(field, [INFERRED[field]])
            if mine.get(field) != clips.get(field):
                what = "parameter set" if kind else "picture"
                return (
                    f"failed: {what} {field}: {str(mine.get(field))[:60]}"
                    f" against the clip's {str(clips.get(field))[:60]}"
                )
            compared += 1
    if not compared:
        return "failed: FFmpeg parsed no headers from either stream"
    return f"pass: {pictures} pictures, {compared} elements bit-exact"


# groups far enough apart that an order count wrapping at 256 cannot run on from one to the next
JUMPS = (0, 7 * SEEK_GOP, SEEK_GOP)
JUMP_SECONDS = 0.5


def jump_verdict(setup: Setup, unit_dir: Path, name: str, clip: Clip, seen: int) -> str:
    """No jump seen where the clip plays through, and as many as are due where a client flushes and
    goes on from another place: its captures from each, joined."""
    path = setup.clips / f"{name}.{clip.container}"
    if not path.exists():
        return "no clip"
    played, joined = setup.work / f"{name}.played", setup.work / f"{name}.joined"
    failure = capture(setup, path, played)
    joined.unlink(missing_ok=True)
    for start in JUMPS:
        part = setup.work / f"{name}.part"
        sought = ["-ss", f"{start / CLIP_RATE:.6f}", "-t", str(JUMP_SECONDS)]
        failure = failure or capture(setup, path, part, sought)
        if failure:
            return f"failed: {failure}"
        with joined.open("ab") as file:
            file.write(part.read_bytes())
    replay = str(unit_dir / "replay")
    counts = [
        run([replay, str(file), str(setup.work / "replayed")])[1] for file in (played, joined)
    ]
    jumps = [int(found[1]) if (found := re.search(r"(\d+) jumps", log)) else -1 for log in counts]
    if jumps != [0, seen]:
        return f"failed: {jumps[0]} jumps played through, {jumps[1]} of {seen} sought"
    return f"pass: none played through, {seen} in {len(JUMPS) - 1} seeks"


def unit_suite(setup: Setup, unit_dir: Path) -> Iterator[Line]:
    for test in sorted(unit_dir.glob("test_*")):
        rc, log = run([str(test)])
        reported = [line for line in log.splitlines() if line.startswith("unit.")]
        for line in reported:
            key, _, value = line.partition(" ")
            yield key, value
        if rc != 0 and not any("failed" in line for line in reported):
            yield f"unit.{test.name[5:]}", f"failed: {last_line(log)}"
    for name, clip in CLIPS.items():
        if not clip.switch:
            yield from rebuild_case(setup, unit_dir, name, clip)
    for name, clip in SEEK_CLIPS.items():
        yield f"unit.jump.{name}", jump_verdict(setup, unit_dir, name, clip, len(JUMPS) - 1)
    for name, clip in CLOSED_SEEK_CLIPS.items():
        yield f"unit.jump.{name}", jump_verdict(setup, unit_dir, name, clip, 0)
