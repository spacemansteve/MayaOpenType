# MayaOpenType

MayaOpenType is an experimental **font compiler for Maya glyphs**. It builds OpenType fonts (`.ttf`) with rules that select, size and position glyphs to form blocks. Those rules travel with the font, so a standard shaping engine such as HarfBuzz can build the glyph blocks as you type.  These rules were defined in the Unicode Proposal to Encode Codical Maya Hieroglyphs.


## From SVG drawings to MayaWitten.ttf

The [MayaWriting](https://github.com/spacemansteve/MayaWriting) project uses this compiler to turn Tommy Witten’s original SVG drawings and glyph metadata into the Maya Witten font.

1. **Prepare the outlines.** MayaWriting’s [build script](https://github.com/spacemansteve/MayaWriting/blob/main/witten.py) uses [MayaOpenType’s SVG conversion tools](mot/outlines.py) to turn the drawings into TrueType outlines. It writes an intermediate font and a JSON file describing the signs, code points and available drawing variants.
2. **Compile the font.** The [compiler](mot/font.py) reads those two files. Its [assembly code](mot/assembly.py) generates the OpenType rules that select a drawing for each position in a block and place it alongside the other signs.
3. **Finish the Maya Witten edition.** The build script sets the font metrics, credits Tommy Witten and adds the version and license information to `MayaWitten.ttf`.

To build Maya Witten or try the editor and Unicode Explorer, follow the [MayaWriting instructions](https://github.com/spacemansteve/MayaWriting#run-the-editor-locally). To see how the compiler works, use the demo below. It uses simple geometric shapes so you can see exactly where each sign lands.

## Scope

The compiler implements a subset of the [R4 proposal for encoding codical Maya glyphs](spec/README.md). Character assignments are provisional. The compiler generates rules for a finite set of layouts, so a sequence the reference parser understands can still exceed the font’s capabilities. See the [engineering report](REPORT.md) for measured results and limitations.

## Compile a demo font and render your first block

Use Python 3.11 or later and install the HarfBuzz utilities `hb-shape` and `hb-view` (Homebrew `harfbuzz` or Ubuntu `libharfbuzz-bin`). The tested environment uses Python 3.14. From the repository root, run the following commands in a macOS or Linux shell.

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

Open `build/example.png` beside `build/reference.svg`. Both should show the three shapes in the arrangement described above. The PNG comes from the compiled font. The SVG comes from the independent layout engine. The JSON printed by `hb-shape` gives the glyphs, offsets and advances used to draw the block.

The reference command accepts Unicode text directly. With `--tokens` it accepts hexadecimal code points, control labels and the synthetic aliases A through J. You can run the demo without installing a font or modifying HarfBuzz.

## Compile a font from your own outlines and metadata

```sh
python -m mot build build/source.ttf build/sample.json build/custom.ttf
```

Replace the first two paths with a licensed static glyf font and matching [metadata](spec/metadata.md). Use fresh output paths. Demo and test commands regenerate files under build. The compiler also writes a sibling .fea file. It creates a new font, dropping unrelated tables and metadata.

You can also call the compiler from Python. This example uses the demo files and compares the parsed structure with the expected arrangement.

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

The optional `svg` extra provides path operations for the subset of SVG supported by `mot.outlines`. Check the rights to your source artwork and supply the appropriate credits, license and embedding permissions for each generated font.

## Tests and contributions

Run `./test.sh` after changing the parser, compiler or layout engine. It regenerates local files under `build/`, including the synthetic font, shaping results, comparison images and a full-repertoire stress test. On macOS it also checks CoreText if Swift is available. GitHub Actions builds the Python wheel and runs the synthetic tests on pushes to main and pull requests.

[Report an issue](https://github.com/spacemansteve/MayaOpenType/issues) with the smallest sequence that demonstrates the problem, the expected arrangement, the font version and your shaping engine. A synthetic example makes it easier for others to reproduce the problem without sharing restricted artwork.

## Acknowledgements and provenance

**Carlos Pallan, Andrew Glass, Céline Tamignaux and Nick Sahler** describe the joining and formatting controls in [Proposal to Encode Codical Maya Hieroglyphs, revision R4](https://www.unicode.org/L2/L2026/26145r4-codical-maya.pdf). The [revision notes](spec/README.md) record the proposal versions and implementation decisions.

Microsoft’s EgyptianOpenType project served as a design reference. This repository was extracted from the MayaOpenType directory of the spacemansteve/font-tools fork through `18f9a25`. Source commit trailers identify the corresponding original revisions. Earlier snapshots refer to the combined project.

## License

Original code © 2026 Steve McDonald, released under the [MIT License](LICENSE). Retain the [Microsoft notice](MICROSOFT-LICENSE.txt) with distributions. The [MayaWriting licenses](https://github.com/spacemansteve/MayaWriting#copyright-and-licenses) cover the companion project’s code, drawings and fonts separately.
