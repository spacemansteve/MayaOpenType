# MayaOpenType engineering report

2026-12-16 · local experiment on codex/maya-opentype · [build instructions](README.md)

**Result.** Ordinary OpenType was sufficient for the tested structures on unmodified HarfBuzz. A compiled sign is selected by scalar and context, with one 600-unit advance per supported block. No Maya-specific client parser runs during shaping. The prototype has bounded layout coverage and placeholder drawings. It does not implement the full proposed writing system.

## Real output

In order, horizontal pair, vertical pair, left stack, right stack, explicitly grouped top pair, two columns of three.

![hb-view joins](build/joins.png)

Identity, horizontal mirror, clockwise 90°, mirror then rotate with color, rotated with top-start damage, then a joined damaged pair.

![hb-view transforms and damage](build/modifiers.png)

Insertion, supplied ligature, ligature inside an insertion over a fourth sign, then C1, C2, C3.

![hb-view recipes and compression](build/recipes.png)

[All damage masks](build/damage.png) · [proposal examples](build/proposal.png) in [fixture order](tests/fixtures.json) starting at Table 17 and including both vertical revisions. The geometric test shapes carry no reading. [R4 verification and semantic changes](spec/README.md) include the corrected Table 19 example.

## Scope and measured behavior

| Inputs | Evidence | Boundary |
|---|---|---|
| HJ, VJ | 2–6 equal-share same-axis signs, two columns of 1–3 each, 200 seeded random column cases, both precedence directions | Specific structures only. Generic trees or arbitrary horizontal rows of stacks require further rules. |
| BS, ES | Simple group, grouped left pair joined on opposite axis, double wrapper, compressed group | Parser permits two simultaneously open groups. Font recognizes a subset, including redundant double wrappers. |
| IJ | A/B, A/ligBC and U+15674/U+15561, alone or above another sign | Host-specific normalized rectangle and scaled infix. Reference transforms host regions. Font lacks transformed-host insertion. |
| LJ | A/B, B/C and U+15671/U+155FF through supplied source glyphs | No invented overlap. Explicit grouping required in parser for repeated same-level IJ or LJ. |
| R90, R180, R270, MH, MR90, MR180, MR270 | All seven outlined and point-tested on an asymmetric nonsquare source, anchor checks, numeral rotation | Signed permutations, reflected contours reversed, composites flattened, hints dropped. No variation selectors. Paired decorated variants are optional per sign. |
| CM | COLR v0 and CPAL red observed in hb-view, monochrome base outline retained | No claim of color support across apps. |
| C1, C2, C3 | Explicit binary weights on either side, group height, standalone, natural J preference. Widths 150, 240, 300 against a default neighbor | Policy weights 1, 2, 3. Multi-sign templates generally use equal shares, ignoring natural weights. Decorated pairs use equal shares. Some modifier combinations fall back. |
| D1–D15 | All masks checked by contour quadrants, including after rotation and color, and scaled on vertical pairs | Standalone and simple pairs. No general overlay propagation in larger structures. |
| Signs and numerals | 48 mapped signs in demo including four distinct critical placeholders and 20 existing numerals. Stress font covers 481 + 20 | Synthetic shapes repeat. Actual signs, reduced artwork and calibrated typography remain future work. |
| Error paths | Indexed parser errors, 4,096-scalar cap, explicit unknown-pair diagnostics, 200 randomized noisy inputs and visible unmatched controls | Font can shape a supported substring while leaving triangular control glyphs. It is not a validator. Unsupported scalars can be .notdef. |

The compiler does not invoke the reference parser. DFLT rlig applies transform and supplied ligature substitutions, color selection, then contextual class rules ordered by structure and specificity. Each role selects a pre-scaled glyph. Subsequent signs have zero advance. GPOS mark single positioning offsets them relative to the first advance. GDEF identifies base signs. Handled joiners become empty zero-width skip glyphs. They remain in the glyph stream. A font client disabling required substitutions or positioning can break this scheme.

For 15500 156F1 15501 156F0 15502, visible origins are (0,300), (0,0), (300,0), sizes 300×300, 300×300, 300×600. Scalar clusters are 0, 1, 2, 3, 4 including the two skips. Geometry checks allow one font unit of rounding. Exact advances, names, numeric IDs, clusters and offsets are in [shapes.json](build/shapes.json). Unsupported B IJ A preserves the marker. Input stays as the original scalars, including in the reference JSON. No inverse mapping from glyph IDs is implied.

## Validation and scaling

macOS 26.5.2 arm64, Python 3.14.7, FontTools 4.69.1, OTS 9.2.0, pytest 9.2.0, uharfbuzz 0.57.0 linked to HarfBuzz 15.0.0. Eight pytest tests passed. CLI HarfBuzz 12.3.2 and a clean build of 15.2.0 produced identical JSON across 46 cases. Each default invocation matched --shapers=ot --script=Zzzz --direction=ltr without feature overrides. Commands use -u comma-separated hexadecimal scalars and -O json, also --no-glyph-names for IDs. Actual PNGs use hb-view --font-size=170. The installed wheel and source checkout produced identical demo TTF bytes.

| Scalars | Glyphs | FEA statements | GSUB bytes | GPOS bytes | GDEF bytes | TTF bytes | Build s | Blocks/s |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|48|8,118|1,180|29,754|2,298|322|602,240|0.498|574,604|
|148|17,418|2,680|60,960|2,298|922|1,283,332|1.223|529,784|
|501|50,247|7,975|172,548|2,298|3,040|3,689,016|5.582|456,693|

Single local run. Time covers compilation from source, excluding source synthesis and validation. Throughput uses 10,000 warm six-sign shapes including Python buffer creation, excluding drawing. All three builds passed OTS and FontTools decompilation. There are 105 GSUB lookups, one GPOS lookup and 684 contextual lookup actions. FEA statements count sub and pos statements, including class rules. FontTools handles offset packing. A table larger than 64 KiB worked in this configuration. The generator guards 65,535 glyphs, but different metadata can exhaust offsets or glyph IDs. Only the initial sample set and recipe outputs opt into decorated pair variants. The repertoire check verified identity and all seven transform selections and advances on every scalar (4,008 shapes). Joined combinations are sampled.

## Integration and regressions

Native Swift CoreText loaded the file directly without installation. The five-scalar precedence case measured 600, adjacent pairs 1,200, and Latin X surrounding a sign joined to a numeral 1,600. All three used one run in this environment. Swift String.count still returned five for the precedence block. That is inconsistent with R4's intended single grapheme. No browser, caret, wrapping, clipboard or cross-font fallback guarantee follows. hb-shape alone cannot test application itemization.

No HarfBuzz patch. The checkout selects Egyptian through hb-ot-shaper.hh and uses the G/J/SB/SE/HR/HM grammar in hb-ot-shaper-use-machine.rl. That grammar does not encode the full Maya postfix syntax. No generated property or USE tables were edited. Future work should test the actual assigned script, generated Unicode data, run boundaries, normalization and the additional grapheme rule separately. Never classify Maya globally as Egyptian.

The system 12.3.2 executable failed 100 of 812 USE and default-ignorable checks from the newer checkout. On the matching 15.2.0 build with CoreText enabled, the same 812 passed. The broader in-house runner reported 8,669 passes, zero failures and 134 skips. These are upstream shape tests, not the full Meson suite. Reproduce from MayaOpenType with the venv active and development dependencies for GLib, FreeType and Cairo present.

```sh
python -m pip install meson==1.12.1 ninja==1.13.2
HB=$(mktemp -d)
meson setup "$HB" ../../harfbuzz -Ddocs=disabled -Dintrospection=disabled -Dbuildtype=debug -Dcoretext=enabled
ninja -C "$HB" -j6 util/hb-shape util/hb-view
PATH="$HB/util:$PATH" python -m pytest -q
cp build/shapes.json "$HB/system.json"
PATH="$HB/util:$PATH" python -c 'from verify import specimen; print(specimen())'
cmp "$HB/system.json" build/shapes.json
cd ../../harfbuzz/test/shape
python3 run-tests.py "$HB/util/hb-shape" data/in-house/tests/use*.tests data/in-house/tests/default-ignorables.tests
python3 run-tests.py "$HB/util/hb-shape" data/in-house/tests/*.tests
```

Omit -Dcoretext=enabled outside macOS. The initial default build without CoreText passed 568 focused checks and the in-house runner reported 7,222 passes and 136 skips. Backend choice changes the number of tests.

## Prior work and decisions

Baseline font-tools d06068439ff23fff99bfd058a5ab44a43183ecd9 (Microsoft MIT, separate OFL 1.1 file under EgyptianOpenType/font). HarfBuzz 388729d3794c7dd83568f1a297349f5b9d6af48d (Old MIT with component-specific notices). No external font art or implementation code copied. The baseline command below returned QB5 with advance 1785 and stacked A1_33 and A2_33 at cluster zero on 12.3.2.

```sh
hb-shape ../EgyptianOpenType/font/eot.ttf -u 13000,13430,13001
```

| EgyptianOpenType audit | Decision |
|---|---|
| config.py, eotgen.py, eotHelper.py | Retain grid and bounded-pass ideas. Replace font-specific naming and VOLT project generation with JSON, FontBuilder and feaLib. |
| featuredata.py, pres.py | Replace Egyptian priority, mirroring and variation recipes with Maya precedence, postfix D4 and class templates. Omit enclosures, cartouches and RTL machinery. |
| mark.py, mkmk.py | Keep zero-advance components. Replace attachment chains with direct per-role offsets and an advancing first sign. |
| insertions.py | Replace directional location controls with host-child rectangles. |
| testgen.py and reference HTML | Replace visual-only inspection with executable geometry checks, CLI JSON, independent SVG and hb-view PNG. |

[eglyf](https://github.com/kbinani/eglyf) is an MIT C++ precedent for direct font editing. FontTools already provided the required portable table writers. The [HarfBuzz WASM hieroglyph example](https://github.com/harfbuzz/harfbuzz-wasm-examples/tree/main/hieroglyphs) uses a lexer, generated parser, recursive layout and a half-size glyph map. Its outline selection illustrates why a programmable shaper still needs variants. Neither tested CLI listed wasm. No WASM execution was attempted. The [checkout documentation](../../harfbuzz/docs/wasm-shaper.md) requires a Wasm bytecode table and a build with -Dwasm=enabled and metered WAMR 2.3.1 or newer. A separate experiment would need bounded stack, memory and instruction tests, hostile-input review, and checks that distribution sanitizers retain the table. Standard shaping positions cannot convey arbitrary affine outlines.

## Next decisions

1. Keep conventional OpenType for a measured corpus. Obtain licensed designs and author-reviewed examples of compression, nested insertion, repeated IJ/LJ, numeral variants and true ligatures. Ask proposal authors about existing fonts and implementations before expanding the inventory.
2. Measure unsupported structures and semantic disagreements against that corpus. Prioritize missing structures by frequency, reuse identical sizes across positions and replace repeated role glyphs with contextual positioning where practical. The full stress build has 15,288 glyph IDs left.
3. Exercise actual applications and selection boundaries as properties stabilize. If corpus coverage strains the glyph budget, benchmark a separate metered WASM prototype against the same fixtures. Keep the portable font and independent parser available throughout.
