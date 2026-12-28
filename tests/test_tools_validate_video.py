"""tools/validate/video.py: the clip corpus is made once, remade only when what made it changes."""

from __future__ import annotations

import re
import sys
import hashlib
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/validate"))
import video  # noqa: E402


class ClipsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.corpus = Path(tempfile.mkdtemp())
        self.calls: list[str] = []

    def ffmpeg(self, cmd: list[str], timeout: float | None = None) -> tuple[int, str, float]:
        if "-version" in cmd:
            return 0, "ffmpeg version test", 0.0
        if "lavfi" in cmd:
            self.calls.append("encode")
            Path(cmd[-1]).write_bytes(b" ".join(c.encode() for c in cmd))
            return 0, "", 0.0
        self.calls.append("decode")
        return 0, "0, 0, 0, 1, 10, abc\n", 0.0

    def clips(
        self, encoder: list[str], conformance: dict[str, tuple[str, str, str]] | None = None
    ) -> None:
        codecs = {"h264": ("mp4", encoder, ["16x16"], None)}
        with (
            mock.patch.object(video, "CORPUS", self.corpus),
            mock.patch.object(video, "CODECS", codecs),
            mock.patch.object(video, "CONFORMANCE", conformance or {}),
            mock.patch.object(video, "make_resize_clip", return_value=1),
            mock.patch.object(video, "sh", self.ffmpeg),
            mock.patch("builtins.print"),
        ):
            video.cmd_clips(Namespace())

    def test_a_conformance_stream_is_fetched_once_and_must_match_its_pin(self) -> None:
        served = b"stream"
        pinned = {"vc1-a.vc1": ("vc1", "vc1/a.vc1", hashlib.sha256(served).hexdigest())}
        fetched: list[str] = []

        def fetch(url: str, path: Path) -> None:
            fetched.append(url)
            Path(path).write_bytes(served)

        with mock.patch.object(video.urllib.request, "urlretrieve", fetch):
            self.clips(["-c:v", "libx264"], pinned)
            self.clips(["-c:v", "libx264"], pinned)
            self.assertEqual(fetched, [video.FATE + "vc1/a.vc1"])
            (self.corpus / "vc1-a.vc1").unlink()
            served = b"another"
            with self.assertRaises(SystemExit):
                self.clips(["-c:v", "libx264"], pinned)

    def test_made_once_then_kept_then_remade_when_its_recipe_changes(self) -> None:
        self.clips(["-c:v", "libx264"])
        self.assertEqual(self.calls, ["encode", "decode"])
        self.clips(["-c:v", "libx264"])
        self.assertEqual(self.calls, ["encode", "decode"])
        self.clips(["-c:v", "libx264", "-crf", "20"])
        self.assertEqual(self.calls, ["encode", "decode", "encode", "decode"])


class FieldDecodeTest(unittest.TestCase):
    def test_a_repeated_field_fails_even_with_the_expected_count(self) -> None:
        first = "0, 0, 0, 1, 10, " + "a" * 32
        second = "0, 1, 1, 1, 10, " + "b" * 32
        source = f"{first}\n{second}\n"
        duplicate = f"{first}\n{first}\n"
        engine = video.ENGINES["rkmpp"]
        for output, verdict in ((source, "pass"), (duplicate, "broken")):
            with (
                self.subTest(verdict=verdict),
                mock.patch.object(video, "sh", side_effect=[(0, source, 0), (0, output, 0)]),
                mock.patch.object(video, "kernel_errors", return_value=[]),
            ):
                result = video.field_decode_verdict(
                    "ffmpeg", engine, "clip.mp4", engine["decode"]("h264i"), 1, []
                )
                self.assertEqual(result["frames_hw"], 2)
                self.assertEqual(result["verdict"], verdict)


class SwitchTest(unittest.TestCase):
    def test_a_switch_decoded_whole_refused_or_damaged(self) -> None:
        sw = ["a", "b", "c", "d"]
        cases = [
            (["a", "b", "c", "d"], [], "pass"),
            (["a", "b", "b"], [], "refused"),
            (["a", "b", "x"], [], "broken"),
            ([], [], "broken"),
            (["a", "b"], ["rkvdec: fault"], "broken"),
        ]
        for hw, kernel, verdict in cases:
            with self.subTest(hw=hw, kernel=kernel):
                self.assertEqual(video.switch_verdict(hw, sw, kernel), verdict)


class ProfileTest(unittest.TestCase):
    def test_an_encode_passes_only_in_the_profile_asked(self) -> None:
        cb = "Constrained Baseline"
        cases = [
            ({"verdict": "pass", "profile": cb}, "pass"),
            ({"verdict": "pass", "profile": "Baseline", "profile_refused": True}, "unoffered"),
            ({"verdict": "pass", "profile": "High", "profile_refused": False}, "broken"),
            ({"verdict": "pass", "profile": None}, "broken"),
            ({"verdict": "software", "profile": "Main"}, "broken"),
            ({"verdict": "software", "profile": cb}, "software"),
            ({"verdict": "refused"}, "refused"),
            ({"verdict": "broken", "profile": cb}, "broken"),
        ]
        for r, verdict in cases:
            with self.subTest(r=r):
                self.assertEqual(video.profile_verdict(r, cb), verdict)

    def test_a_lower_profile_a_decoder_of_the_one_asked_plays_is_not_offered(self) -> None:
        for got, verdict in (
            ("Main", "unoffered"),
            ("Constrained Baseline", "unoffered"),
            ("Baseline", "broken"),
            ("High", "pass"),
        ):
            with self.subTest(got=got):
                r = {"verdict": "pass", "profile": got, "profile_refused": False}
                self.assertEqual(video.profile_verdict(r, "High"), verdict)


class HwaccelTest(unittest.TestCase):
    def test_a_build_without_the_engine_s_hwaccel_is_named(self) -> None:
        listing = "Hardware acceleration methods:\nvaapi\ndrm\n"
        with mock.patch.object(video, "sh", return_value=(0, listing, 0.0)):
            for opts, missing in (
                (["-hwaccel", "v4l2request"], "v4l2request"),
                (["-hwaccel", "vaapi"], None),
                (["-c:v", "h264_v4l2m2m"], None),
            ):
                with self.subTest(opts=opts):
                    self.assertEqual(video.missing_hwaccel("ffmpeg", opts), missing)


class ListedTest(unittest.TestCase):
    def test_only_the_engine_s_codecs_and_all_its_encoders(self) -> None:
        line = " V..... {}         a codec\n".format
        mpp = "".join(map(line, video.ENGINES["rkmpp"]["encoders"].values()))
        native = line("h264")
        for decoders, encoders, foreign, missing in (
            (native + line("h264_rkmpp"), mpp, [], []),
            (native + line("h264_v4l2m2m"), mpp, ["h264_v4l2m2m"], []),
            (native, "", [], ["h264_rkmpp", "hevc_rkmpp", "mjpeg_rkmpp"]),
        ):
            with self.subTest(foreign=foreign, missing=missing):
                r = video.listed_verdict("rkmpp", decoders, encoders)
                self.assertEqual((r["foreign"], r["missing"]), (foreign, missing))
                self.assertEqual(r["verdict"], "broken" if foreign or missing else "pass")


class ResumeTest(unittest.TestCase):
    def test_a_resumed_run_skips_every_codec_a_case_hung_in(self) -> None:
        after = ["decode:h264", "corrupt:h264i:dense", "encode:hevc"]
        self.assertEqual(video.hung_codecs(after), {"h264", "h264i", "hevc"})

    def test_a_fresh_run_skips_none(self) -> None:
        self.assertEqual(video.hung_codecs([]), set())


class RefusalTest(unittest.TestCase):
    REFUSED = "[ 9.1] meson-vdec c8820000.video-codec: H.264 at 8 bits, chroma format 0: past the decoder's 8-bit 4:2:0"
    TIMEOUT = "[ 9.1] meson-vdec c8820000.video-codec: H.264 firmware made no progress for 2000 ms"

    def test_no_picture_is_refused_only_with_the_driver_s_refusal(self) -> None:
        for kernel, verdict in (
            ([self.REFUSED], "refused"),
            ([self.TIMEOUT], "broken"),
            ([], "broken"),
        ):
            with self.subTest(kernel=kernel), mock.patch.multiple(
                video,
                framemd5=mock.Mock(return_value=([], "capture POLLERR")),
                dmesg_lines=mock.Mock(return_value=kernel),
            ):
                eng = video.ENGINES["meson"]
                rec = video.decode_verdict("ffmpeg", eng, "h264", "c.mp4", [], True, ["x"], [])
                self.assertEqual(rec["verdict"], verdict)


class DmesgSinceTest(unittest.TestCase):
    def test_the_lines_after_the_snapshot_even_when_the_ring_dropped_older_ones(self) -> None:
        before = ["[1.0] a", "[2.0] b", "[3.0] c"]
        for now, new in (
            (["[1.0] a", "[2.0] b", "[3.0] c", "[4.0] d"], ["[4.0] d"]),
            (["[3.0] c", "[4.0] d", "[5.0] e"], ["[4.0] d", "[5.0] e"]),
            (["[6.0] f", "[7.0] g"], ["[6.0] f", "[7.0] g"]),
        ):
            with self.subTest(now=now), mock.patch.object(video, "dmesg_lines", return_value=now):
                self.assertEqual(video.dmesg_since(before), new)

    def test_with_no_snapshot_every_line_is_new(self) -> None:
        with mock.patch.object(video, "dmesg_lines", return_value=["[1.0] a"]):
            self.assertEqual(video.dmesg_since([]), ["[1.0] a"])


class CountedRefusalTest(unittest.TestCase):
    REFUSED = "[ 9.1] meson-vdec c8820000.video-codec: VP9 4096 wide: past the decoder's 3840"

    def test_a_counted_codec_with_no_picture_is_refused_only_with_the_driver_s_refusal(
        self,
    ) -> None:
        for kernel, verdict in (([self.REFUSED], "refused"), ([], "broken")):
            with self.subTest(kernel=kernel), mock.patch.multiple(
                video,
                sh=mock.Mock(return_value=(1, "capture POLLERR", "")),
                dmesg_lines=mock.Mock(return_value=kernel),
            ):
                eng = video.ENGINES["meson"]
                rec = video.decode_verdict("ffmpeg", eng, "vp9p2", "c.webm", [], False, ["x"], [])
                self.assertEqual(rec["verdict"], verdict)


class EarlyEndTest(unittest.TestCase):
    def test_a_run_ended_early_says_where_and_with_which_code(self) -> None:
        for finished, started, why in (
            (True, None, None),
            (True, ["corrupt", "mpeg1:dense", "1920x1080"], None),
            (False, None, "the box's run ended before any case with code 1"),
            (
                False,
                ["corrupt", "mpeg1:dense", "1920x1080"],
                "the box's run ended in corrupt:mpeg1:dense 1920x1080 with code -9",
            ),
        ):
            with self.subTest(finished=finished, started=started):
                code = -9 if started else 1
                self.assertEqual(video.early_end(finished, started, code), why)


class ConcealRefusalTest(unittest.TestCase):
    REFUSED = "[ 9.1] meson-vdec c8820000.video-codec: H.264 4:2:2: past the decoder's 4:2:0"

    def test_a_damaged_stream_the_driver_refuses_is_refused_not_broken(self) -> None:
        for kernel, verdict in (([self.REFUSED], "refused"), ([], "broken")):
            with self.subTest(kernel=kernel), mock.patch.multiple(
                video,
                damaged=mock.Mock(return_value="d.mkv"),
                framemd5=mock.Mock(side_effect=[([], "capture POLLERR"), (["f"] * 3, "")]),
                dmesg_lines=mock.Mock(side_effect=[[], kernel]),
                kernel_errors=mock.Mock(return_value=[]),
            ), mock.patch.object(video.os, "remove"):
                rec = video.conceal_case("ffmpeg", "meson", "h264422", "c.mkv")
                self.assertEqual(rec["verdict"], verdict)


class MemoryTest(unittest.TestCase):
    ALLOC = "[ 75.5] rkvdec ff740000.video-codec: dma alloc of size 134217728 failed"

    def verdict(self, kernel: list[str]) -> dict:
        with mock.patch.multiple(
            video,
            framemd5=mock.Mock(return_value=([], "Invalid data found when processing input")),
            dmesg_lines=mock.Mock(return_value=kernel),
            available_mb=mock.Mock(return_value=300),
        ):
            eng = video.ENGINES["rkvdec"]
            return video.decode_verdict("ffmpeg", eng, "hevc", "c.mkv", [], True, ["x"], [])

    def test_a_buffer_the_memory_cannot_hold_is_memory_with_the_driver_s_line(self) -> None:
        rec = self.verdict([self.ALLOC])
        self.assertEqual(rec["verdict"], "memory")
        self.assertEqual(rec["why"], f"{self.ALLOC}, 300 MB free after it")

    def test_the_driver_s_failed_allocation_wins_over_ffmpeg_s_failed_setup(self) -> None:
        refusal = "Failed setup for format drm_prime: hwaccel initialisation returned error."
        with mock.patch.multiple(
            video,
            framemd5=mock.Mock(return_value=([], refusal)),
            dmesg_lines=mock.Mock(return_value=[self.ALLOC]),
            available_mb=mock.Mock(return_value=300),
        ):
            eng = video.ENGINES["rkvdec"]
            rec = video.decode_verdict("ffmpeg", eng, "hevc", "c.mkv", [], True, ["x"], [])
        self.assertEqual(rec["verdict"], "memory")

    def test_a_decode_short_of_frames_for_another_reason_is_broken(self) -> None:
        self.assertEqual(self.verdict([])["verdict"], "broken")

    def test_what_the_kernel_logs_of_a_fault_is_an_error(self) -> None:
        faults = [
            "Out of memory: Killed process 4242 (ffmpeg)",
            "BUG: KASAN: slab-use-after-free in codec_hevc_release+0xa0/0xe0",
            "BUG: sleeping function called from invalid context at kernel/locking/mutex.c:591",
            "WARNING: possible circular locking dependency detected",
        ]
        lines = [*faults, "usb 1-1: debug: new device"]
        with mock.patch.object(video, "dmesg_lines", return_value=lines):
            self.assertEqual(video.kernel_errors([]), faults)


class ClampedTest(unittest.TestCase):
    TRIED = "\tWidth/Height      : {}\n\tPixel Format      : '{}' (H.265)\n"

    def test_the_size_the_driver_gives_back(self) -> None:
        self.assertEqual(
            video.clamped(self.TRIED.format("8192/4320", "S265"), "S265"), (8192, 4320)
        )

    def test_a_swapped_format_says_nothing(self) -> None:
        self.assertIsNone(video.clamped(self.TRIED.format("1920/1080", "S264"), "S265"))


class DownloadTest(unittest.TestCase):
    def test_a_frame_downloads_in_the_format_its_codec_comes_in(self) -> None:
        rkmpp = video.ENGINES["rkmpp"]
        for codec, download in (
            ("h264", "hwdownload,format=nv12,"),
            ("h264422", "hwdownload,format=nv16,"),
            ("h264gray", "hwdownload,format=gray,"),
        ):
            with self.subTest(codec=codec):
                self.assertEqual(video.download_filter(rkmpp, codec), download)

    def test_an_engine_without_a_download_stays_without(self) -> None:
        self.assertEqual(video.download_filter(video.ENGINES["meson"], "h264422"), "")


class ConformanceTest(unittest.TestCase):
    def test_a_verdict_that_changes_between_runs_is_flaky(self) -> None:
        for runs, verdict in [
            (["pass", "pass"], "pass"),
            (["broken", "broken"], "broken"),
            (["pass", "broken"], "flaky"),
            (["unoffered"], "unoffered"),
        ]:
            with self.subTest(runs=runs):
                left = iter(runs)
                rec = video.conformance_case(lambda: {"verdict": next(left)})
                self.assertEqual(rec["verdict"], verdict)

    def test_every_stream_is_pinned(self) -> None:
        for name, (codec, fate, digest) in video.CONFORMANCE.items():
            with self.subTest(name=name):
                self.assertTrue(
                    name.startswith(f"{codec}-") and name.endswith(fate.rsplit("/")[-1])
                )
                self.assertRegex(digest, r"^[0-9a-f]{64}$")

    def test_a_pinned_reference_is_used_not_the_hosts_decode(self) -> None:
        with mock.patch.object(video, "reference_md5", side_effect=AssertionError("decoded")):
            frames = video.conformance_reference("vc1-SMM0005.rcv", Path("unused"))
        self.assertEqual(len(frames), 24)
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{32}", f) for f in frames))

    def test_a_stream_without_a_pin_is_decoded_on_the_host(self) -> None:
        with mock.patch.object(video, "reference_md5", return_value=["host"]) as host:
            self.assertEqual(video.conformance_reference("vc1-SA00040.vc1", Path("clip")), ["host"])
        host.assert_called_once_with(Path("clip"))

    def test_every_pinned_reference_is_a_conformance_streams(self) -> None:
        for pinned in video.PINNED_REFERENCE.glob("*.framemd5"):
            with self.subTest(pinned=pinned.name):
                self.assertIn(pinned.name.removesuffix(".framemd5"), video.CONFORMANCE)


class LadderTest(unittest.TestCase):
    def test_past_a_pass_too_slow_to_play_the_climb_goes_on_untimed(self) -> None:
        rates = {"1920x1080": 120.0, "3840x2160": 18.0, "7680x4320": 5.0, "8192x8192": 0.0}
        verdicts = {"8192x8192": "broken"}
        timed_sizes: list[str] = []

        def run(size: str, timed: bool) -> dict[str, object]:
            if timed:
                timed_sizes.append(size)
            return {"verdict": verdicts.get(size, "pass"), "fps": rates[size] if timed else None}

        out: list[dict[str, object]] = []
        video.ladder(list(rates), run, out.append, lambda size: None)
        self.assertEqual(timed_sizes, ["1920x1080", "3840x2160"])
        self.assertEqual(
            [(r["size"], r["verdict"]) for r in out],
            [
                ("1920x1080", "pass"),
                ("3840x2160", "pass"),
                ("7680x4320", "pass"),
                ("8192x8192", "broken"),
            ],
        )


class UsefulRateTest(unittest.TestCase):
    def test_a_case_is_useful_only_on_a_measured_rate(self) -> None:
        for case, useful in [
            ({"suite": "decode", "fps": 30.0}, True),
            ({"suite": "decode", "fps": 18.0}, False),
            ({"suite": "decode", "fps": None}, False),
            ({"suite": "encode", "fps": 40.0, "cpu_fps": 10.0}, True),
            ({"suite": "encode", "fps": 5.0, "cpu_fps": 10.0}, False),
            ({"suite": "encode", "fps": 40.0, "cpu_fps": None}, True),
            ({"suite": "encode", "fps": None, "cpu_fps": None}, False),
        ]:
            with self.subTest(case=case):
                self.assertEqual(video.useful_rate(case), useful)


class CodecTest(unittest.TestCase):
    def test_a_variant_decodes_as_its_base_codec(self) -> None:
        for codec, base in [
            ("h264", "h264"),
            ("h264422", "h264"),
            ("h264gray", "h264"),
            ("hevc10", "hevc"),
            ("mjpeg411", "mjpeg"),
            ("mpeg2", "mpeg2"),
        ]:
            with self.subTest(codec=codec):
                self.assertEqual(video.base_codec(codec), base)

    def test_every_jpeg_sampling_is_made_by_cjpeg(self) -> None:
        for sampling in video.JPEG_SAMPLINGS:
            with self.subTest(sampling=sampling):
                ext, enc, _, exact = video.CODECS[f"mjpeg{sampling}"]
                self.assertEqual((ext, enc[0], exact), ("jpg", video.CJPEG, False))


class LossyTest(unittest.TestCase):
    def test_a_lossy_decode_holds_luma_and_chroma(self) -> None:
        for y, uv, ok in [
            (77.9, 74.6, True),
            (77.9, 34.0, True),
            (77.9, 10.2, False),
            (45.0, 74.6, False),
            (77.9, None, True),
            (None, 74.6, False),
        ]:
            with self.subTest(y=y, uv=uv):
                self.assertEqual(video.lossy_ok(y, uv), ok)


class DamagedTest(unittest.TestCase):
    def test_the_middle_span_is_zeroed_and_the_rest_kept(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            clip = Path(root) / "clip.mp4"
            clip.write_bytes(bytes(range(256)) * 64)
            with (
                mock.patch.object(video, "BOX_DIR", root),
                mock.patch.object(video, "CONCEAL_SPAN", 16),
            ):
                out = Path(video.damaged(str(clip))).read_bytes()
            middle = len(out) // 2
            self.assertEqual(out[middle : middle + 16], bytes(16))
            self.assertEqual(out[:middle], clip.read_bytes()[:middle])
            self.assertEqual(out[middle + 16 :], clip.read_bytes()[middle + 16 :])


if __name__ == "__main__":
    unittest.main()


class RecoveryTest(unittest.TestCase):
    """A job made to fail by its driver's test parameter, then the next one right."""

    def setUp(self) -> None:
        self.param = Path(tempfile.mkdtemp()) / "fail_next_job"
        self.param.write_text("0")

    def recovery(self, takes: bool, kernel: list[str], log: str, after: str) -> dict:
        def job() -> str:
            if takes:  # the driver clears the parameter as it takes the job
                self.param.write_text("0")
            return log

        with (
            mock.patch.object(video, "dmesg_lines", return_value=0),
            mock.patch.object(video, "kernel_errors", return_value=kernel),
        ):
            return video.recovery(self.param, "fault", job, lambda: after)

    def test_a_deinterlace_is_judged_on_luma_and_chroma(self) -> None:
        def stats(u: float) -> str:
            return "\n".join(
                f"n:{n} mse_avg:1 psnr_avg:40 psnr_y:42.30 psnr_u:{u} psnr_v:40.00"
                for n in range(1, 2 * video.FRAMES + 1)
            )

        for codec, u, verdict in (
            ("h264i422frame", 38.9, "pass"),
            ("h264i422frame", 9.5, "broken"),
            ("h264i", 41.3, "pass"),
        ):
            sh = mock.Mock(return_value=(0, stats(u), ""))
            with self.subTest(codec=codec, u=u), mock.patch.multiple(
                video,
                sh=sh,
                dmesg_lines=mock.Mock(return_value=0),
                kernel_errors=mock.Mock(return_value=[]),
            ):
                r = video.deinterlace_case("ffmpeg", "rkvdec", codec, "clip.mp4")
                self.assertEqual(r["verdict"], verdict)
                self.assertEqual(r["psnr_uv"], min(u, 40.0))
                command = sh.call_args.args[0]
                self.assertEqual(
                    "setfield=tff," in " ".join(command), codec in video.INTERLACED_FRAMES
                )

    def test_a_deinterlace_rate(self) -> None:
        def stats(frames: int) -> str:
            return "\n".join(
                f"n:{n} mse_avg:1 psnr_avg:40 psnr_y:42.30 psnr_u:40.0 psnr_v:40.00"
                for n in range(1, frames + 1)
            )

        for rate, frames, out, verdict in (
            ("frame", video.FRAMES, stats(video.FRAMES), "pass"),
            ("frame", 0, "the deinterlacer gives no frame per frame", "unoffered"),
            ("field", 2 * video.FRAMES, stats(2 * video.FRAMES), "pass"),
            ("field", video.FRAMES - 1, stats(video.FRAMES - 1), "broken"),
        ):
            sh = mock.Mock(return_value=(0, out, ""))
            with self.subTest(rate=rate, frames=frames), mock.patch.multiple(
                video,
                sh=sh,
                dmesg_lines=mock.Mock(return_value=0),
                kernel_errors=mock.Mock(return_value=[]),
            ):
                r = video.deinterlace_case("ffmpeg", "rkvdec", "h264i", "clip.mp4", rate)
                self.assertEqual(r["verdict"], verdict)
                command = " ".join(sh.call_args.args[0])
                self.assertIn(f"bwdif=mode=send_{rate}", command)
                self.assertEqual("deinterlace_v4l2m2m=rate=frame" in command, rate == "frame")

    def test_a_scale_records_what_was_asked_and_given(self) -> None:
        stream = "Stream #0:0: Video: rawvideo, nv12, {}"
        stats = "n:1 mse_avg:1 psnr_avg:40 psnr_y:41.00 psnr_u:40.0 psnr_v:40.00"
        for out, logs, verdict in (
            ("960x540", [stream.format("960x540"), stats], "pass"),
            ("3840x2160", [stream.format("3840x2160")], "full"),
            ("960x540", [stream.format("960x540"), stats.replace("41.00", "12.00")], "broken"),
        ):
            sh = mock.Mock(side_effect=[(0, log, 0.0) for log in logs])
            with self.subTest(out=out, verdict=verdict), mock.patch.object(video, "sh", sh):
                r = video.scale_case("ffmpeg", "rkvdec", "h264", "h264-3840x2160.mp4", 540)
                self.assertEqual(r["verdict"], verdict)
                self.assertIn("capture_max_height=540", " ".join(sh.call_args_list[0].args[0]))

    def test_a_frame_s_hdr_signalling_from_showinfo(self) -> None:
        log = "\n".join(
            [
                "[Parsed_showinfo_0 @ 0xaa] n:   0 pts:      0 fmt:p010le s:3840x2160 iskey:1",
                "[Parsed_showinfo_0 @ 0xaa]   side data - Mastering display metadata: has_primaries:1 "
                "has_luminance:1 r(0.6800,0.3200) g(0.2650,0.6900) b(0.1500 0.0600)",
                "[Parsed_showinfo_0 @ 0xaa]   side data - Content light level metadata: "
                "MaxCLL=1000, MaxFALL=400",
                "[Parsed_showinfo_0 @ 0xaa]   color_range:tv color_space:bt2020nc "
                "color_primaries:bt2020 color_trc:smpte2084",
                "frame=    1 fps=0.0 q=-0.0 Lsize=N/A",
            ]
        )
        got = video.frame_signalling(log)
        self.assertEqual(len(got), 3)
        self.assertTrue(any("smpte2084" in line for line in got))
        self.assertFalse(any("fmt:" in line for line in got))

    def test_a_copy_s_rate_is_the_time_over_a_kept_frame(self) -> None:
        for kept, copied, mbs in ((100.0, 50.0, 1244), (50.0, 50.0, None), (0.0, 50.0, None)):
            with self.subTest(kept=kept, copied=copied):
                self.assertEqual(video.copy_mbs("3840x2160", kept, copied), mbs)

    def test_a_release_build_without_the_parameter_is_untested(self) -> None:
        self.param.unlink()
        rec = self.recovery(True, [], "", "pass")
        self.assertEqual(rec["verdict"], "untested")
        self.assertIn(self.param.name, rec["why"])

    def test_an_untested_case_is_never_worse(self) -> None:
        old = [{"suite": "failure", "codec": "h264", "size": "1920x1080", "verdict": "pass"}]
        new = [dict(old[0], verdict="untested")]
        self.assertEqual(video.worse(old, new), [])

    def test_the_parameter_is_written_as_the_failure_s_number(self) -> None:
        self.recovery(False, [], "", "pass")
        self.assertEqual(self.param.read_text(), str(video.FAILURES["fault"]))

    def test_the_verdict(self) -> None:
        fault = ["rk_iommu: Page fault at 0x1000"]
        for takes, kernel, log, after, verdict in (
            (True, fault, "", "pass", "pass"),
            (True, [], "corrupt decoded frame", "pass", "pass"),
            (True, fault, "", "broken", "broken"),
            (True, [], "", "pass", "broken"),
            (False, fault, "", "pass", "broken"),
        ):
            with self.subTest(takes=takes, kernel=kernel, log=log, after=after):
                self.assertEqual(self.recovery(takes, kernel, log, after)["verdict"], verdict)


class CorruptTest(unittest.TestCase):
    """A clip damaged and decoded CORRUPT_REPEATS times, then the clean clip."""

    def corrupt(
        self, rc: int, line: str, made: int, before: str, after: str, clean_s: float = 0.0
    ) -> dict:
        log: list[str] = []
        verdicts = iter([before, after])

        def sh(cmd: list[str], timeout: float | None = None) -> tuple[int, str, float]:
            if "-bsf:v" in cmd:
                Path(cmd[-1]).touch()
                return made, "", 0.0
            if "c.mp4" in cmd:
                return 0, "", clean_s
            log.append(line)
            return rc, "", 0.0

        with tempfile.TemporaryDirectory() as root, mock.patch.multiple(
            video,
            BOX_DIR=root,
            CORRUPT_REPEATS=2,
            sh=mock.Mock(side_effect=sh),
            dmesg_lines=mock.Mock(side_effect=lambda: list(log)),
            decode_case=mock.Mock(side_effect=lambda *_, **__: {"verdict": next(verdicts)}),
        ):
            return video.corrupt_case("ffmpeg", "sunxi", "hevc", "1920x1080", "c.mp4", [], "dense")

    def test_the_verdict(self) -> None:
        fault = "sun50i-iommu 30f0000.iommu: Page fault for 0xf8f01000 (master 3, dir rd)"
        refusal = "cedrus 1c0e000.video-codec: failed to configure engine job: -61"
        timeout = "cedrus 1c0e000.video-codec: frame processing timed out!"
        for rc, line, made, before, after, verdict in (
            (0, "", 0, "pass", "pass", "pass"),
            (0, refusal, 0, "pass", "pass", "pass"),
            (124, "", 0, "pass", "pass", "broken"),
            (-11, "", 0, "pass", "pass", "broken"),
            (255, "", 0, "pass", "pass", "pass"),
            (0, fault, 0, "pass", "pass", "broken"),
            (0, timeout, 0, "pass", "pass", "broken"),
            (0, "", 0, "pass", "broken", "broken"),
            (0, "", 0, "broken", "broken", "pass"),
            (0, "", 1, "pass", "pass", "skipped"),
            (0, "", 0, "refused", "refused", "refused"),
        ):
            with self.subTest(rc=rc, line=line, made=made, before=before, after=after):
                rec = self.corrupt(rc, line, made, before, after)
                self.assertEqual(rec["verdict"], verdict)

    def test_every_decode_and_kernel_line_is_counted(self) -> None:
        fault = "sun50i-iommu 30f0000.iommu: Page fault for 0xf8f01000 (master 3, dir rd)"
        rec = self.corrupt(0, fault, 0, "pass", "pass")
        self.assertEqual((rec["decodes"], rec["hangs"], rec["fault"]), (2, 0, 2))
        self.assertEqual(rec["kernel"][0], fault)

    def test_a_hang_ends_the_case(self) -> None:
        rec = self.corrupt(124, "", 0, "pass", "pass")
        self.assertEqual((rec["decodes"], rec["hangs"], rec["verdict"]), (1, 1, "broken"))

    def test_the_limit_is_the_clean_decode_s_scaled_never_below_the_floor(self) -> None:
        for clean_s, limit_s in ((0.5, 5.0), (0.01, video.LIMIT_FLOOR_S)):
            with self.subTest(clean_s=clean_s):
                rec = self.corrupt(0, "", 0, "pass", "pass", clean_s)
                self.assertEqual(rec["limit_s"], limit_s)


class FrameRateTest(unittest.TestCase):
    def test_the_longer_runs_limits_scale_from_the_short_run(self) -> None:
        limits: list[float] = []

        def run(n: int, limit: float) -> float:
            limits.append(limit)
            return 0.3 * n / video.FRAMES

        video.frame_rate(run)
        shares = [n / video.FRAMES for n in video.FPS_FRAMES]
        self.assertEqual(limits[0], video.CASE_TIMEOUT)
        self.assertEqual(limits[1:], [video.scaled(0.3, s) for s in shares][: len(limits) - 1])

    def test_a_limit_never_falls_below_the_floor(self) -> None:
        self.assertEqual(video.scaled(0.01), video.LIMIT_FLOOR_S)


class HardwareOnlyTest(unittest.TestCase):
    def test_every_hwaccel_refuses_the_cpu_and_says_so_as_a_fallback(self) -> None:
        for engine, eng in video.ENGINES.items():
            decoded = [c for c in video.CODECS if "decode" in eng and eng["decode"](c)]
            for path in ("decode", "scale", "afbc"):
                for codec in decoded if path in eng else []:
                    args = (codec, video.SCALE_LINES[0]) if path == "scale" else (codec,)
                    opts = eng[path](*args) or []
                    if "-hwaccel" not in opts:
                        continue
                    with self.subTest(engine=engine, path=path, codec=codec):
                        self.assertIn("-nosw_fallback", opts)
                        self.assertTrue(re.search(eng["fallback"], "-sw_fallback is off"))


class Pack10BitTest(unittest.TestCase):
    def test_four_samples_fill_five_bytes_the_first_lowest(self) -> None:
        samples = b"".join((v << video.P010_SHIFT).to_bytes(2, "little") for v in (1, 2, 3, 0x3FF))
        word = 1 | 2 << 10 | 3 << 20 | 0x3FF << 30
        self.assertEqual(video.pack_10bit(samples), word.to_bytes(5, "little"))


class FramePerFrameTest(unittest.TestCase):
    """The one-frame-a-frame control: one frame a job, its first field's, judged against the
    two-frame run."""

    SIZE = (4, 2)
    FRAME = 4 * 2 * 3 // 2
    FIRST, SECOND = bytes([10] * FRAME), bytes([200] * FRAME)

    def run_case(self, on_frames: list[bytes], off_jobs: int = 9, drift: bool = False) -> dict:
        root = Path(tempfile.mkdtemp())
        offs = 0

        def sh(cmd: list[str], timeout: float | None = None) -> tuple[int, str, float]:
            out = next((c.split("=", 1)[1] for c in cmd if c.startswith("--stream-to=")), None)
            nonlocal offs
            if out:
                on = any(c.endswith("frame_per_frame=1") for c in cmd)
                frames = on_frames if on else [self.FIRST, self.SECOND] * off_jobs
                if not on:
                    offs += 1
                    if drift and offs == 2:
                        frames = [self.FIRST, bytes([201] * self.FRAME)] * off_jobs
                Path(out).write_bytes(b"".join(frames))
            return 0, "", 0.0

        with (
            mock.patch.object(video, "BOX_DIR", str(root)),
            mock.patch.object(video, "FRAME_PER_FRAME_SIZE", self.SIZE),
            mock.patch.object(video, "sh", sh),
            mock.patch.object(video, "dmesg_lines", return_value=0),
            mock.patch.object(video, "kernel_errors", return_value=[]),
        ):
            return video.frame_per_frame_case("ffmpeg", "/dev/video0")

    def test_first_fields_pass(self) -> None:
        r = self.run_case([self.FIRST] * 9)
        self.assertEqual((r["verdict"], r["frames_off"], r["frames_on"]), ("pass", 18, 9))

    def test_cases_broken(self) -> None:
        for name, frames in (
            ("second field", [self.SECOND] * 9),
            ("two a job", [self.FIRST] * 18),
            ("none", []),
        ):
            with self.subTest(name):
                self.assertEqual(self.run_case(frames)["verdict"], "broken")

    def test_unrepeatable_broken(self) -> None:
        r = self.run_case([self.FIRST] * 9, drift=True)
        self.assertEqual((r["verdict"], r["repeatable"]), ("broken", False))

    def test_psnr(self) -> None:
        self.assertEqual(video.nv12_psnr(b"\x01\x02", b"\x01\x02"), float("inf"))
        self.assertAlmostEqual(video.nv12_psnr(b"\x00", b"\xff"), 0.0)
