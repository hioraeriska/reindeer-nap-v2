# Caught Napping Before Takeoff

[![make.fun bounty](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![rank](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/hioraeriska/reindeer-nap-v2/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![reward](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/hioraeriska/reindeer-nap-v2/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)

A wordless Christmas Eve picture drawn by a pure-standard-library Python
program: a giant reindeer sprawled asleep in the snow, harness half on
with its bells on, one strap unbuckled and dangling, lights tangled in
its antlers, a Santa hat stolen onto one antler, tongue out and snore
bubbles drifting up — while Santa stands by the gift-loaded sleigh
holding a ringing alarm clock at midnight.

`main.py` uses only the Python standard library (`zlib`, `struct`,
`binascii`, `math`, `os`): it rasterises the scene with span fills on a
supersampled canvas, box-downsamples to 1024x1024, and writes the PNG
by hand to `entry.png` in the output directory. No third-party packages,
no network, fully deterministic.
