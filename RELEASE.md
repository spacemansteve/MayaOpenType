## MayaOpenType 0.1.1

An experimental compiler for Maya glyph blocks. This release adds independent sign and group weights and includes both MIT notices in the Python wheel.

### Try the compiler

Download `maya_opentype-0.1.1-py3-none-any.whl` and use Python 3.11 or newer.

```sh
python -m pip install ./maya_opentype-0.1.1-py3-none-any.whl
maya-opentype demo build
```

The included `maya.ttf` and `joins.png` use synthetic shapes to demonstrate layout. For Tommy Witten’s glyphs and the editor, see [MayaWriting](https://github.com/spacemansteve/MayaWriting/releases).

The compiler supports a limited set of layouts based on provisional R4 assignments. See the README and engineering report in the source archive for details.

Original code © 2026 Steve McDonald. Preserve LICENSE and MICROSOFT-LICENSE.txt when redistributing the software. SHA256SUMS covers the uploaded files, excluding GitHub’s automatically generated source archives.
