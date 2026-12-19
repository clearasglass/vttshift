"""Move WebVTT cues and inline timestamps by a fixed number of milliseconds."""
import argparse
from pathlib import Path
import re


STAMP = r"(?:(?:[0-9]{2,}):)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}"
TIMING = re.compile(rf"^({STAMP})([ \t]+-->[ \t]+)({STAMP})(?=[ \t]|\r?$)")
INLINE = re.compile(rf"<({STAMP})>")


def shift_stamp(stamp, delta):
    parts = stamp.split(":")
    hours = int(parts[0]) if len(parts) == 3 else 0
    minutes = int(parts[-2])
    seconds, millis = map(int, parts[-1].split("."))
    value = ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis + delta
    if value < 0:
        raise ValueError(f"{stamp} would move before the start of the video")
    hours, value = divmod(value, 3_600_000)
    minutes, value = divmod(value, 60_000)
    seconds, millis = divmod(value, 1000)
    prefix = f"{hours:02}:" if hours or len(parts) == 3 else ""
    return f"{prefix}{minutes:02}:{seconds:02}.{millis:03}"


def shift(text, delta):
    # Only CR, LF and CRLF delimit WebVTT lines. Keep Unicode separators in cues.
    lines = re.findall(r"[^\r\n]*(?:\r\n?|\n|$)", text)
    if not lines or not re.match(r"^\ufeff?WEBVTT(?:[ \t]|\r?$)", lines[0]):
        raise ValueError("missing WEBVTT header")
    state = "header"
    for i, line in enumerate(lines):
        if not line.rstrip("\r\n"):
            state = "start"
            continue
        if state == "start" and re.match(r"^(?:NOTE(?:[ \t]|\r?$)|(?:STYLE|REGION)[ \t]*\r?$)", line):
            state = "metadata"
        if state in ("metadata", "header"):
            continue
        if state == "cue":
            lines[i] = INLINE.sub(lambda m: "<" + shift_stamp(m[1], delta) + ">", line)
            continue
        if state == "start" and "-->" not in line:
            state = "identifier"
            continue
        match = TIMING.match(line)
        if not match:
            raise ValueError(f"invalid timing on line {i + 1}")
        start, arrow, end = match.groups()
        lines[i] = (shift_stamp(start, delta) + arrow + shift_stamp(end, delta)
                    + line[match.end():])
        state = "cue"
    return "".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("offset_ms", type=int, help="positive delays captions")
    parser.add_argument("destination", type=Path, help="new .vtt file")
    args = parser.parse_args()
    try:
        original = args.source.read_bytes().decode("utf-8")
        updated = shift(original, args.offset_ms)
        with args.destination.open("xb") as output:
            output.write(updated.encode("utf-8"))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
