# Metadata schema v1

Use the generated build/sample.json as an editable example. The top-level JSON object has the following keys. The compiler validates it in mot.font.validate, including cross-references.

| Key | Value |
|---|---|
| version | integer 1 |
| profile | "L2/26-145R4" |
| provenance | nonempty source and rights statement supplied by designer |
| signs | nonempty list of sign records |
| ligatures | map from "upperID/lowerID" to a record without cp |
| insertions | map from "hostID/childID" to [left,bottom,width,height] in normalized final host coordinates before transformation |

Each sign record has a unique integer cp inside the profile, unique id (ASCII letter then up to 30 ASCII letters, digits or underscores), glyph (existing nonempty glyf outline name), size ([width,height] in integer cells 1–6), weights ([horizontal,vertical] in integers 1–3) and anchor ([x,y] in the unit square). The compiler reserves ctrl and mask prefixes, skip, space and latinX. Set optional boolean join_variants for the expensive transformed and colored binary join family. Reference SVG also needs paths, a list of polygons with normalized [x,y] vertices. These polygons describe synthetic specimens. The compiler reads actual TTF outlines and ignores paths. The reference uses the anchor and natural size for diagnostics. The font uses normalized ink bounds and weights for allocation. There are no exported attachment anchors.

At most 128 recipes per map. Insertion sizes must span at least one font unit and fit inside the host. Ligature pair keys must use base IDs. A ligature output ID may be an insertion child. These are explicit font-specific recipes. The compiler makes a reduced infix by fitting the child to the given rectangle. The source font supplies the complete ligature drawing. No relation to attested readings is implied.

Supply a static, trusted TrueType source with permission to extract, transform and redistribute outlines. The output is a fresh experimental font with test names, a fixed Latin X and space, and a new cmap. Existing names, licenses, hinting, features, axes and other glyphs are not copied. Preserve required notices separately and review licensing before any distribution. A source with a different license may require additional work.

## Syllabary assembly

Set `"compiler": "assembly"` on a version 2 Witten manifest to use position-independent glyphs. Omitting the key retains the original role compiler for the pilot and synthetic fixtures. This backend expects equal default weights, no ligature or insertion records, and ordinary horizontal and vertical joins. The optional quadrats map supplies special three-sign splits. The Study and R4 binaries have no mapped guide character. The editor maps its preview guide in memory only.

Assembly inserts a pending position before each sign, assigns a location and size in one length-preserving contextual pass, then expands the initial location into a 600-unit base and a mark. GPOS attaches each location to the base, each sign to its location, and optional damage to the sign. Use `mot.assembly.templates(data)` for the supported grammar and bottom-left rectangles. The independent reference parser accepts a wider range of expressions.
