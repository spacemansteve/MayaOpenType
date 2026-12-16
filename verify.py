"""Recreate numerical evidence, reference drawings and real HarfBuzz renders."""

from pathlib import Path
import json, subprocess, hashlib, platform, time
import uharfbuzz as hb
import ots
from fontTools.ttLib import TTFont
from mot import svg
from mot.font import source, compile_font
from mot.sample import scalars

out = Path("build")
font = out / "maya.ttf"
cases = {
    "joins": [
        "A hj B",
        "A vj B",
        "A vj B hj C",
        "A hj B vj C",
        "BS A hj B ES vj C",
        "A vj B vj C hj D vj E vj F",
    ],
    "modifiers": ["A", "A mh", "A r90", "A mr90 cm", "A r90 d1", "A d5 hj B cm d8"],
    "recipes": [
        "A ij B",
        "A lj B",
        "A ij B lj C vj D",
        "A C1 hj B",
        "A C2 hj B",
        "A C3 hj B",
    ],
    "damage": ["A d" + str(i) for i in range(1, 16)],
    "proposal": list(json.loads(Path("tests/fixtures.json").read_text())["trees"])[9:],
}


def run(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def specimen():
    data = json.loads((out / "sample.json").read_text())
    flags = ["--shapers=ot", "--script=Zzzz", "--direction=ltr"]
    raw = {}
    for title, seqs in cases.items():
        text = " ".join(scalars(s) for s in seqs)
        (out / (title + ".svg")).write_text(svg(text.replace(" ", ""), data))
        run(
            "hb-view",
            font,
            "-u",
            ",".join(f"{ord(c):X}" for c in text),
            "--font-size=170",
            "-o",
            out / (title + ".png"),
        )
        raw.update({s: scalars(s) for s in seqs})
    raw.update(
        {
            "adjacent": scalars("A hj B C vj D"),
            "mixed": "X" + scalars("A hj 1D2E4") + "X",
            "fallback": scalars("B ij A"),
        }
    )
    records = {}
    for label, text in raw.items():
        codes = ",".join(f"{ord(c):X}" for c in text)
        args = ["hb-shape", font, "-u", codes, "-O", "json"]
        default = json.loads(run(*args))
        forced = json.loads(run(*args, *flags))
        assert default == forced, label
        assert not any(g["g"] == ".notdef" for g in default)
        if label != "fallback":
            assert not any(g["g"].startswith("ctrl") for g in default), label
        records[label] = dict(
            scalars=codes,
            default=default,
            forced=forced,
            numeric=json.loads(run(*args, "--no-glyph-names")),
        )
    (out / "shapes.json").write_text(json.dumps(records, indent=2))
    return len(records)


def benchmark(folder, extra):
    source(folder, extra)
    path = folder / "maya.ttf"
    start = time.perf_counter()
    compile_font(folder / "source.ttf", folder / "sample.json", path)
    elapsed = time.perf_counter() - start
    ots.sanitize(str(path), check=True)
    tt = TTFont(path, checkChecksums=2)
    tt.ensureDecompiled()
    binary = path.read_bytes()
    f = hb.Font(hb.Face(binary))
    text = scalars(cases["joins"][-1])

    def once(text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(f, buf)
        return buf

    buf = once(text)
    assert sum(p.x_advance for p in buf.glyph_positions) == 600
    assert all(i.codepoint for i in buf.glyph_infos)
    last = json.loads((folder / "sample.json").read_text())["signs"][-1]["cp"]
    assert (
        sum(p.x_advance for p in once(chr(last) + scalars(" hj A")).glyph_positions)
        == 600
    )
    start = time.perf_counter()
    for i in range(10000):
        once(text)
    rate = 10000 / (time.perf_counter() - start)
    return dict(
        signs=48 + extra,
        seconds=round(elapsed, 3),
        blocks_per_second=round(rate),
        glyphs=len(tt.getGlyphOrder()),
        bytes=len(binary),
        sha256=hashlib.sha256(binary).hexdigest(),
        tables={
            k: tt.reader.tables[k].length
            for k in ["GSUB", "GPOS", "GDEF", "COLR", "CPAL", "glyf", "cmap"]
        },
        lookups={k: tt[k].table.LookupList.LookupCount for k in ["GSUB", "GPOS"]},
        rules=sum(
            path.with_suffix(".fea").read_text().count(token)
            for token in ("sub ", "pos ")
        ),
        context_actions=path.with_suffix(".fea").read_text().count("' lookup"),
    )


if __name__ == "__main__":
    stats = dict(
        platform=platform.platform(),
        python=platform.python_version(),
        hb=run("hb-shape", "--version"),
        shapers=run("hb-shape", "--list-shapers").splitlines(),
        linked=hb.version_string(),
        builds=[
            benchmark(out, 0),
            benchmark(out / "medium", 100),
            benchmark(out / "full", 453),
        ],
    )
    stats["comparisons"] = specimen()
    print(json.dumps(stats, indent=2))
    (out / "stats.json").write_text(json.dumps(stats, indent=2))
