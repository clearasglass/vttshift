import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from vttshift import shift, shift_stamp


class CaptionTests(unittest.TestCase):
    def test_keep_non_cue_content(self):
        source = ("\ufeffWEBVTT clip\r\n\r\nNOTE <00:10.000>\r\n\r\n"
                  "intro\r\n00:59.990 --> 01:01.500 align:end\r\n"
                  "<i>Go</i> <01:00.200>now\r\n")
        expected = source.replace("00:59.990", "01:00.000").replace(
            "01:01.500", "01:01.510").replace("01:00.200", "01:00.210")
        self.assertEqual(shift(source, 10), expected)

    def test_identifiers_and_metadata(self):
        for keyword in ("STYLE", "REGION"):
            metadata = f"WEBVTT\n\n{keyword}\ntext <00:00.100>\n\n"
            cue = f"{keyword} subtitles\n00:00.500 --> 00:02.000\nHere"
            self.assertEqual(shift(metadata + cue, 500),
                             metadata + f"{keyword} subtitles\n00:01.000 --> 00:02.500\nHere")

    def test_whitespace_in_cue(self):
        source = "WEBVTT\r\r00:01.000 --> 00:03.000\rA\r  \rB\u2028<00:02.000>C"
        self.assertEqual(shift(source, -500),
                         "WEBVTT\r\r00:00.500 --> 00:02.500\rA\r  \rB\u2028<00:01.500>C")

    def test_hour_boundary(self):
        self.assertEqual(shift_stamp("59:59.990", 10), "01:00:00.000")
        self.assertEqual(shift_stamp("01:00:00.000", -10), "00:59:59.990")

    def test_overlap_and_negative_offset(self):
        cues = "WEBVTT\n\n00:00.010 --> 00:01.000\nA\n\n00:00.200 --> 00:02.000\nB"
        self.assertEqual(shift(shift(cues, -10), 10), cues)
        with self.assertRaisesRegex(ValueError, "before"):
            shift(cues, -11)

    def test_malformed_times(self):
        for source in ("", "WEBVTT\n\n00:61.100 --> 01:02.000"):
            with self.assertRaises(ValueError):
                shift(source, 500)

    def test_cli_never_overwrites(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "clip.vtt"
            source = b"WEBVTT\n\n00:00.010 --> 00:01.000\nA"
            path.write_bytes(source)
            cli = Path(__file__).with_name("vttshift.py")
            result = subprocess.run([sys.executable, cli, path, "500", path], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(path.read_bytes(), source)
