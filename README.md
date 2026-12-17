# MayaOpenType

An experimental Python library for turning a static TrueType outline source and versioned sign metadata into a new OpenType font for [Codical Maya R4](spec/README.md). The reference parser and SVG layout run independently of the font compiler. The synthetic test suite uses original geometric shapes. See [results and limits](REPORT.md) before using the font.

![Actual HarfBuzz joins, grouping and a six-sign block](build/joins.png)

## Reproduce

Run from MayaOpenType with Python 3.11+ and HarfBuzz utilities on PATH. On macOS the utilities came from Homebrew harfbuzz. On Debian the utilities package is libharfbuzz-bin. The test script optionally uses Swift on macOS. The pinned wheel set was tested on Apple Silicon with Python 3.14.7.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install --no-deps .
maya-opentype demo build
hb-shape build/maya.ttf -u 15500,156F1,15501,156F0,15502 -O json
hb-view build/maya.ttf -u 15500,156F1,15501,156F0,15502 --font-size=220 -o build/example.png
python -m mot reference --tokens 'A vj B hj C' --svg build/reference.svg
./test.sh
```

The existing local .venv is usable directly. With dependencies installed, python -m mot works from this directory without installing the package. The reference command accepts literal Unicode by default. The optional --tokens flag accepts space-separated hex scalars, control labels and synthetic aliases A through J. No private-use characters are required.

## Use another source

```sh
python -m mot build build/source.ttf build/sample.json build/custom.ttf
```

Replace the first two paths with a licensed static glyf font and matching [metadata](spec/metadata.md). Use fresh output paths. Demo and test commands regenerate files under build. The compiler also writes a sibling .fea file. It creates a new font, dropping unrelated tables and metadata.

```python
import json
from pathlib import Path
from mot import parse, layout, svg
from mot.font import compile_font

text = "".join(map(chr, [0x15500, 0x156F1, 0x15501, 0x156F0, 0x15502]))
data = json.loads(Path("build/sample.json").read_text())
assert parse(text)[0].tree() == "H(V(15500,15501),15502)"
print(layout(text, data))
Path("build/preview.svg").write_text(svg(text, data))
compile_font("build/source.ttf", "build/sample.json", "build/custom.ttf")
```

## Outputs

* [Test font](build/maya.ttf), [source](build/source.ttf), [metadata](build/sample.json), [rules](build/maya.fea) and [full stress font](build/full/maya.ttf).
* [Raw shaping JSON](build/shapes.json), [benchmark](build/stats.json), [CoreText output](build/native.txt) and [reference placements](build/placements.json).
* [Joins](build/joins.png), [modifiers](build/modifiers.png), [recipes](build/recipes.png), [all masks](build/damage.png) and [proposal examples](build/proposal.png). PNGs are hb-view renders. Matching SVGs are independent diagrams without inter-block spacers, with gray damage areas instead of hatching.
* Build products are local, ignored by Git and recreated by ./test.sh. No font installation or HarfBuzz replacement is required.

## Project boundary

This repository contains the compiler, reference implementation, synthetic examples and tests. Its optional `svg` extra supplies path operations for the Illustrator subset in `mot.outlines`. The separate MayaWriting checkout owns the Witten artwork, sign catalog, edition recipes and editor. No app checkout, custom HarfBuzz or submodule is required here. Run the tests to generate the examples under build/.

The Git history was extracted from the MayaOpenType directory in the local spacemansteve/font-tools fork through 18f9a25. Source commit trailers identify the corresponding original revisions. Earlier snapshots refer to the combined project. Microsoft EgyptianOpenType was a design reference. The original repository notice is retained in MICROSOFT-LICENSE.txt. Review release licensing before distribution.

## Continuous integration

GitHub Actions builds a wheel and runs the synthetic suite on pull requests and pushes to main. The initial private v0.1.0 release includes the wheel, synthetic font, rendered joins and SHA-256 checksums. The workflow skips publication when that release already exists.
