import json
import random
import subprocess

import ots
import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from mot import CP, ROOT, TRANS, Invalid, layout, parse
from mot.font import compile_font, source, validate
from mot.sample import scalars


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp("font")
    source(d)
    out = d / "maya.ttf"
    compile_font(d / "source.ttf", d / "sample.json", out)
    return (
        out,
        TTFont(out),
        hb.Font(hb.Face(out.read_bytes())),
        json.loads((d / "sample.json").read_text()),
    )


def shape(built, text):
    _, tt, font, _ = built
    b = hb.Buffer()
    b.add_codepoints(list(map(ord, text)))
    b.guess_segment_properties()
    hb.shape(font, b)
    return [
        (tt.getGlyphName(i.codepoint), i.cluster, p.x_offset, p.y_offset, p.x_advance)
        for i, p in zip(b.glyph_infos or [], b.glyph_positions or [])
    ]


def check(built, seq):
    text = scalars(seq)
    _, tt, _, data = built
    ref = layout(text, data)
    rows = shape(built, text)
    assert [g[1] for g in rows] == sorted(g[1] for g in rows)
    x = 0
    actual = []
    for name, cl, dx, dy, adv in rows:
        assert not name.startswith(("ctrl", ".notdef")), seq
        if name != "skip" and not name.startswith("mask"):
            glyph = tt["glyf"][name]
            actual.append(
                (
                    name,
                    cl,
                    (
                        x + dx + glyph.xMin,
                        dy + glyph.yMin,
                        glyph.xMax - glyph.xMin,
                        glyph.yMax - glyph.yMin,
                    ),
                )
            )
        x += adv
    assert x == 600 * len(parse(text)), seq
    assert len(actual) == len(ref), seq
    for (name, cl, box), p in zip(actual, ref):
        assert name.split(".")[0] == p["id"] and cl == p["span"][0], seq
        assert box == pytest.approx(p["box"], abs=1), seq
        assert name.endswith(".red") == p["color"]
        if p["transform"]:
            assert p["transform"] in name.split(".")
    return rows


def test_fixture_shapes(built):
    f = json.loads((ROOT / "tests/fixtures.json").read_text())
    for seq in list(f["trees"]) + [
        "BS BS A hj B ES ES vj C",
        "A hj B C vj D",
        "A C1",
        "A ij B",
        "A lj B",
        "A mr90 cm",
        "A mr90 cm d1 C2",
        "J hj B",
        "J hj J",
        "A hj J",
        "A r90 d1 hj B cm d4",
        "156EC 156ED 156EE 156EF",
        "1D2E4 hj A",
    ]:
        check(built, seq)
    for axis in ("hj", "vj"):
        for c in ("C1", "C2", "C3"):
            for seq in [
                f"A {c} {axis} B",
                f"A {axis} B {c}",
                f"A {c} {axis} B C2",
                f"BS A hj B ES {c} vj C",
            ]:
                check(built, seq)
    assert [check(built, "A C%d hj B" % i)[-1][2] + 600 for i in (1, 2, 3)] == [
        150,
        240,
        300,
    ]
    assert [
        g[0].split(".")[0] for g in shape(built, "X" + scalars("A hj 1D2E4") + "X")
    ] == ["latinX", "A", "skip", "u1D2E4", "latinX"]


def test_orientation(built):
    tt = built[1]

    def coords(n):
        return set(tt["glyf"][n].getCoordinates(tt["glyf"])[0])

    # Independent corner map and anchor expectations for the asymmetric host.
    funcs = [
        lambda x, y: (y, 600 - x),
        lambda x, y: (600 - x, 600 - y),
        lambda x, y: (600 - y, x),
        lambda x, y: (600 - x, y),
        lambda x, y: (y, x),
        lambda x, y: (x, 600 - y),
        lambda x, y: (600 - y, 600 - x),
    ]
    for t, fn in zip(TRANS, funcs):
        assert coords(check(built, "A " + t)[0][0]) == {
            fn(x, y) for x, y in coords("A")
        }
        assert layout(scalars("A " + t), built[3])[0]["anchor"] == pytest.approx(
            fn(120, 180)
        )


def test_masks(built):
    tt = built[1]
    for i in range(1, 16):
        for prefix in ["A", "A r90", "A mr90 cm"]:
            rows = check(built, prefix + " d" + str(i))
            name, cl, dx, dy, adv = rows[-1]
            assert (name, dx, dy, adv) == ("mask" + str(i), -600, 0, 0)
            g = tt["glyf"][name]
            points, ends, _ = g.getCoordinates(tt["glyf"])
            bits = set()
            for j in ends:
                x, y = points[j - 2]
                bits.add(2 * (x >= 300) + (y <= 300))
            assert sum(1 << b for b in bits) == i
        rows = check(built, f"A d{i} vj B d{i}")
        for idx, y in [(1, 300), (4, 0)]:
            g = tt["glyf"][rows[idx][0]]
            assert g.yMax <= 300 and rows[idx][2:] == (-600, y, 0)


def test_tables(built):
    path, tt, _, data = built
    ots.sanitize(str(path), check=True)
    assert {"GSUB", "GPOS", "GDEF", "cmap", "COLR", "CPAL"} <= set(tt.keys())
    assert set(CP.values()) <= set(tt.getBestCmap())
    assert tt["COLR"].ColorLayers["A.mr90.red"][0].name == "A.mr90"
    src = TTFont(path.parent / "source.ttf")
    for key, bad in [
        ("cp", 0x156DD),
        ("weights", [0, 4]),
        ("anchor", [-1, 0]),
        ("id", "a;"),
        ("glyph", "missing"),
    ]:
        changed = dict(
            data, signs=[dict(data["signs"][0], **{key: bad})] + data["signs"][1:]
        )
        with pytest.raises(ValueError):
            validate(changed, src)
    for seq in [
        "A hj B",
        "A vj B hj C",
        "A ij B lj C vj D",
        "1D2E4 r90",
        "A mr90 cm d1",
        "A hj B C vj D",
    ]:
        text = scalars(seq)
        args = [
            "hb-shape",
            str(path),
            "-u",
            ",".join(f"{ord(c):X}" for c in text),
            "-O",
            "json",
        ]
        for flags in [[], ["--script=Zzzz", "--direction=ltr", "--shapers=ot"]]:
            rows = json.loads(subprocess.check_output(args + flags, timeout=10))
            assert [
                (r["g"], r["cl"], r["dx"], r["dy"], r["ax"]) for r in rows
            ] == shape(built, text)


def test_random(built):
    rng = random.Random(189)
    for _ in range(200):
        signs = [rng.choice("ABCDEFGHI") for _ in range(6)]
        n, m = rng.randint(1, 3), rng.randint(1, 3)
        seq = " vj ".join(signs[:n]) + " hj " + " vj ".join(signs[n : n + m])
        check(built, seq)
        text = "".join(
            chr(rng.choice(list(CP.values()) + [0x15500, 0x15501, 0x156DD, 0x10FFFF]))
            for _ in range(rng.randint(1, 90))
        )
        try:
            parse(text)
        except Invalid:
            pass
        rows = shape(built, text)
        assert len(rows) <= len(text) and all(0 <= g[1] < len(text) for g in rows)
    for seq in [
        "hj A",
        "A vj",
        "BS A",
        "A ES",
        "A mh r90",
        "B ij A",
        "C lj D",
        "A hj B hj C hj D hj E hj F hj G",
    ]:
        assert any(
            r[0].startswith("ctrl") and r[-1] > 0 for r in shape(built, scalars(seq))
        )


@pytest.mark.parametrize("transform", [""] + TRANS)
def test_fill_cell(transform):
    from mot import art_matrix

    bounds = (20, 40, 420, 540)
    a, b, c, d, e, f = art_matrix({"fill_cell": True}, transform, 200, 600, bounds)
    corners = [
        (a * x + c * y + e, b * x + d * y + f)
        for x in (20, 420) for y in (40, 540)
    ]
    xs, ys = zip(*corners)
    assert (min(xs), min(ys), max(xs), max(ys)) == pytest.approx((4, 12, 196, 588))
