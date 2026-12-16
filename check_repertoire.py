"""Exhaust the single-sign transformation inventory of the stress font."""

from pathlib import Path
import json
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from mot import PROFILE, CP, TRANS

folder = Path("build/full")
tt = TTFont(folder / "maya.ttf")
font = hb.Font(hb.Face((folder / "maya.ttf").read_bytes()))
records = json.loads((folder / "sample.json").read_text())["signs"]
codes = {s["cp"] for s in records}
assert codes == {c for a, b in PROFILE["ranges"] for c in range(a, b + 1)}
assert set(tt.getBestCmap()) == codes | set(CP.values()) | {32, 88}
count = 0
for item in records:
    for t in [""] + TRANS:
        buf = hb.Buffer()
        buf.add_codepoints([item["cp"]] + ([CP[t]] if t else []))
        buf.guess_segment_properties()
        hb.shape(font, buf)
        assert len(buf.glyph_infos) == 1
        assert tt.getGlyphName(buf.glyph_infos[0].codepoint) == item["id"] + (
            "." + t if t else ""
        )
        assert buf.glyph_positions[0].x_advance == 600
        count += 1
print(f"Verified {count} single-sign shapes across {len(codes)} scalars")
