# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun bounty](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=deny-everything-retriever)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/arsalive-dot/deny-everything-retriever/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=deny-everything-retriever)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/arsalive-dot/deny-everything-retriever/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=deny-everything-retriever)

An entry for the [make.fun bounty "Deny Everything: The Golden Retriever Sofa Cushion Contest"](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=deny-everything-retriever).

`main.py` is a pure-standard-library Python program that draws one editorial
cartoon — a golden retriever sitting proudly in the exploded fluff of a sofa
cushion, one paw raised in denial, insisting "IT WAS LIKE THAT." — and writes
it as a 1024×1024 PNG to `/output/entry.png`. The picture is rendered at 2×
with hand-rolled raster primitives (ellipses, bézier shapes, scalloped fluff
blobs, a stroke font for the speech bubble), box-downsampled for
anti-aliasing, and encoded with a minimal PNG writer. No dependencies, fully
deterministic: every run produces byte-identical output.

## Run

```sh
python3 -P -s main.py
# writes /output/entry.png
```

## License

MIT — see [LICENSE](LICENSE).
