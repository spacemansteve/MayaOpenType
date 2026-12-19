"""Fixed regression geometry for the shared Witten backend."""

import pytest

from mot.assembly import templates


def test_layout_inventory():
    p = templates({})
    assert p["BS S hj S hj S ES vj S"] == [
        (0, 300, 200, 300),
        (200, 300, 200, 300),
        (400, 300, 200, 300),
        (0, 0, 600, 300),
    ]
    assert p["S hj S hj S vj S"][-1] == (400, 0, 200, 300)
    assert p["BS S hj S hj S ES C1 vj S"][0] == (0, 450, 200, 150)
    for boxes in p.values():
        assert sum(w * h for x, y, w, h in boxes) == 600**2
        for i, (x, y, w, h) in enumerate(boxes):
            assert 0 <= x < x + w <= 600 and 0 <= y < y + h <= 600
            for a, b, c, d in boxes[:i]:
                assert x >= a + c or a >= x + w or y >= b + d or b >= y + h


@pytest.mark.parametrize("n", range(1, 7))
def test_repetitions(n):
    p = templates({})
    assert p[" hj ".join(["S"] * n)] == [
        (600 * i // n, 0, 600 // n, 600) for i in range(n)
    ]
    assert p[" vj ".join(["S"] * n)] == [
        (0, 600 - 600 * (i + 1) // n, 600, 600 // n) for i in range(n)
    ]


def test_independent_weights():
    p = templates({})
    assert (
        p["S C1 hj BS S vj S ES"]
        == p["S C1 hj S vj S"]
        == [(0, 0, 150, 600), (150, 300, 450, 300), (150, 0, 450, 300)]
    )
    assert p["S C1 hj BS S vj S ES C2"] == [
        (0, 0, 200, 600),
        (200, 300, 400, 300),
        (200, 0, 400, 300),
    ]
    assert p["S C1 hj S vj S C2"] == [
        (0, 0, 150, 600),
        (150, 240, 450, 360),
        (150, 0, 450, 240),
    ]
    assert p["BS S hj S ES C2 vj BS S hj S hj S ES C1"] == [
        (0, 200, 300, 400),
        (300, 200, 300, 400),
        (0, 0, 200, 200),
        (200, 0, 200, 200),
        (400, 0, 200, 200),
    ]
    assert p["BS S hj S ES C1"] == p["S hj S"]
    assert p["BS S C1 hj S C2 ES C3"] == p["S C1 hj S C2"]
    assert "BS BS S hj S ES vj S ES C1 hj S" not in p
