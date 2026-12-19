# vttshift

Move a WebVTT subtitle track when a cut changes the length of the intro.
The offset is in milliseconds. Positive numbers delay the captions.

## Trim 250 ms from the beginning

Run with Python 3.10 or newer. No packages are required.

~~~sh
python vttshift.py example.vtt -250 trimmed.vtt
~~~

The first cue moves from **00:01.250** to **00:01.000**.
Inline word timestamps move by the same amount. Cue identifiers, settings,
markup, notes and line endings stay in place.

The destination must be a new file. If any timestamp would fall before zero,
the command stops before opening the output file. For a cut that removes a
whole caption, edit that cue first.

Use this for a constant timing offset. It does not correct drift or validate
the full WebVTT grammar.

Run the tests with `python -m unittest discover`.
