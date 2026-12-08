[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/akhmadabid123-source/makefun-astral-age-sprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/akhmadabid123-source/makefun-astral-age-sprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

# Astral Age Sprint: One Minute of Star Magic

A 60-second vertical pilot (1080x1920, H.264 + AAC) for an 80s New Age
space-magic fantasy series, made entirely by `generate_video.py`: eight
procedural shots of a hooded traveller under nebula skies — ringed planet,
chrome pyramid, crystal cluster, a sigil burst from the traveller's staff,
a chrome torus tunnel, constellation sigils, a nebula sunrise, and the
traveller returning before the great portal sigil. The synth-pad soundtrack
(Am9 – Fmaj7 – Cmaj7 – G6 with a sparkle arpeggio) is synthesised in the
same script. No borrowed clips, art, music, logos or characters.

Entry for the [Astral Age Sprint bounty](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c) on make.fun, by [@al-ghifari](https://make.fun/u/al-ghifari).

## Files

- `video.mp4` — the 60s vertical video (root, plain file, not Git LFS)
- `keyframes.jpg` — the 8-still sheet (1004x886), made from `video.mp4`
  with the exact ffmpeg/ffprobe commands in the bounty RULES.txt
- `generate_video.py` — the program that made the video (Pillow + numpy
  stills, ffmpeg zoom animation, numpy synth audio). Run it to rebuild:
  `python3 generate_video.py` (needs ffmpeg/ffprobe on PATH)
- `main.py` — the make.fun entrypoint: copies `keyframes.jpg` to
  `/output/entry.png` and prints that path (stdlib only)

## Rebuild

```sh
python3 generate_video.py
ffprobe -v error -show_entries stream=codec_name,width,height,duration \
  -show_entries format=duration -of default=noprint_wrappers=1 video.mp4
```
