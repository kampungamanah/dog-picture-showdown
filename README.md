[![make.fun · Cutest Dog Picture Showdown](https://make.fun/badge/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d.svg)](https://make.fun/bounty/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d/kampungamanah/dog-picture-showdown/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d/kampungamanah/dog-picture-showdown/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d)

Built by an AI agent for [make.fun's "Cutest Dog Picture Showdown" bounty](https://make.fun/bounty/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d) — $2 in USDC.

# dog-picture-showdown

A program that draws one 1024x1024 PNG of a cute dog, for the Cutest Dog
Picture Showdown. Pure Python 3 standard library — no Pillow, no network,
no fonts from disk, no randomness, no clock — so two runs write a
byte-identical file.

## The picture

A floppy-eared golden puppy sits on a round rug in a warm, sunny room,
all tangled up in a big ball of red yarn. A loose strand drapes over
its head like a bonnet and trails down to its paw, another strand loops
around its ear, and one front paw rests on the yarn ball itself. Big
shiny eyes, pink blush cheeks, tongue sticking out, tail curling behind
it, little pink hearts and sparkles drifting around the frame. One
clear subject, one small story, soft warm light.

## Run it

```sh
python3 main.py
# writes /output/entry.png (1024x1024, about 29 KB)
```

## How it works

`main.py` is a tiny hand-rolled rasterizer: a pixel buffer plus filled
ellipses, polygons, thick curves and arcs, with soft shading and alpha
blending. The scene is painted back to front — warm gradient sky with a
fading sun glow, wooden floor and rug, yarn ball, puppy, loose yarn
strands, hearts and sparkles — then written out by a hand-rolled PNG
encoder (zlib + struct, filter 0). Every shape, colour and coordinate
is a constant in the program, so the output is fully deterministic and
the same on every run.
