import json
from xml.etree import ElementTree

import pytest

from mot import ROOT, Invalid, layout, parse, svg
from mot.sample import sample, scalars

fixtures = json.loads((ROOT / "tests/fixtures.json").read_text())


def test_trees():
    for seq, want in fixtures["trees"].items():
        s = scalars(seq)
        nodes = parse(s)
        assert " ".join(n.tree() for n in nodes) == want
        assert "".join(s[n.start : n.end] for n in nodes) == s
        ElementTree.fromstring(svg(s, sample()))


def test_invalid():
    for seq in fixtures["bad"]:
        with pytest.raises(Invalid):
            parse(scalars(seq))
    parse(scalars("BS BS A ES ES"))
    with pytest.raises(Invalid):
        parse(scalars("A") * 4097)


def test_geometry():
    def ref(seq):
        return layout(scalars(seq), sample())

    assert [p["box"] for p in ref("A vj B hj C")] == [
        (0, 300, 300, 300),
        (0, 0, 300, 300),
        (300, 0, 300, 600),
    ]
    assert ref("BS A hj B ES C1 vj C")[0]["box"] == (0, 450, 300, 150)
    assert ref("A mr90 cm d1 C2")[0]["anchor"] == pytest.approx((180, 120))
    assert ref("A mr90")[0]["natural"] == [4, 6]
    assert ref("J hj A")[0]["box"][2] == 150
    with pytest.raises(Invalid):
        ref("B ij A")
