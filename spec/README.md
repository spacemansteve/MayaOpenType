# Revision gate, checked 2026-12-16

The [register](https://www.unicode.org/L2/L-curdoc.htm) links to
[L2/26-145R4](https://www.unicode.org/L2/L2026/26145r4-codical-maya.pdf),
v1.81, 2026-10-27. SHA-256
`3925c559629f0d9b2c6c2a23dd08f742698f3d261e84bcd89a702683d15fb66b`.
[UTC minutes](https://www.unicode.org/L2/L2026/26232.htm) 189-C51 records provisional assignment. This is experimental.
[R3](https://www.unicode.org/L2/L2026/26145r3-codical-maya.pdf)
v1.6, 2026-10-18, SHA-256
`cf4551939ca12713ce6cda6bd7de7051186aac49e40a20af893ea56cd19670e8`.
The supplied L2/26-145R v1.2 (2026-09-01) hashes to
`3d5fd567b1dbdd07b52ce9877ee27ed3925fa540c04474e7f397c478678b2775`.
Recheck with shasum -a 256 and pdftotext -layout. Compare printed pp. 20–32 and properties from p. 66, joining wrapped names.

## R3 → R4 implementation diff

* Same sign ranges, reserved gap, 32 control values, mask order, transformations, relative compression levels and LJ > IJ > VJ > HJ. Names now use COLOUR, spelled-out angles and hyphenated CONTROL-1 through -3. Use R4 NamesList spellings.
* Table 19 vertical changed from Dresden 58c A4 (15569 vj 15559) to 72c A3 (15569 vj 156BD). Both are tested. Table 17, remaining Table 19 joins, six-sign Table 20, numeral rotation, vertical reflection and Table 22 scalars in the handoff agree with R4.
* R4 explicitly puts compression last, including after damage. Parse each block as horizontal list of vertical lists of insertions of ligatures. Atom = sign transform? cm? damage? compression? or BS block ES compression?. Same-level repeated IJ/LJ are diagnosed pending associativity guidance. Two open segments is a prototype cap based on observed need. No variation selector support. Spans count scalars, end exclusive. Adjacent blocks remain separate.
* R4 adds an explicit no-break after a joiner before a sign (including numerals) or BS. BS is Prepend, all remaining controls Extend. Grapheme properties alone are insufficient. No soft break inside a block. Proposed LB is ID for signs including numerals (changed from AL for numerals), GL for joiners, OP/CL for delimiters and CM for postfix controls.
* R4 pp. 66–70 propose Mayan_Hieroglyphs including existing numerals, no ScriptExtensions entries. Signs Lo, joiners, delimiters and compression Cf (L), transforms, color and damage Mn (NSM, CCC 0). Display out-of-context controls. These are proposed properties, not installed Unicode data. The parser implements well-formed block boundaries only. It is not a general UAX #29 or line-breaking implementation.
* Layout uses normalized bounding boxes, bottom-left origin, 600 units per six-cell square. Weights 1/2/3 divide available space proportionally on the parent axis. Groups default to 3. Standalone fills the square. Orientation is about the center with dimensions swapped for odd quarter turns. Full stretch, synthetic anchors and damage appearance are design choices.

The [pipeline](https://www.unicode.org/alloc/Pipeline.html) also lists both blocks. R4 adds explicit numeral rows for sentence break OLetter, word break ALetter, East Asian width N, line break ID and script Mayan_Hieroglyphs. The Lo comments on numeral property rows are recorded as draft context. This experiment preserves the existing numeral scalars and does not change their platform category. No collation or script-property implementation ships here.
