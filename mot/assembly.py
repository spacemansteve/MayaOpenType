"""Position-independent assembly for version 2 Witten syllabaries."""

from itertools import pairwise, product

from . import COMP, CP, DAMAGE, TRANS
from .font import damage, latin_x, polygon, save, sized

FULL = (0, 0, 600, 600)
GUIDE = 0xE100  # Editor preview only. No mapping in either distributed font.
AXES = ("hj", "vj")


def divide(box, axis, weights):
    x, y, w, h = box
    length = w if axis == "hj" else h
    edges = [
        round(length * sum(weights[:i]) / sum(weights)) for i in range(len(weights) + 1)
    ]
    return [
        (x + a, y, b - a, h) if axis == "hj" else (x, y + h - b, w, b - a)
        for a, b in pairwise(edges)
    ]


def templates(data):
    """Return structural patterns and leaf boxes in text order."""
    patterns = {}

    def add(pattern, boxes):
        assert sum(
            k in ("S", "T") or k.startswith("=") for k in pattern.split()
        ) == len(boxes)
        assert all(min(b[2:]) >= 100 for b in boxes)
        if patterns.setdefault(pattern, boxes) != boxes:
            raise ValueError("Conflicting placement for " + pattern)

    for key, boxes in data.get("quadrats", {}).items():
        a, b, c = key.split("/")
        add(f"={a} hj ={b} vj ={c}", list(map(tuple, boxes)))

    def run(axis, n):
        return (" " + axis + " ").join(["S"] * n)

    def group(axis, n):
        return "BS " + run(axis, n) + " ES"

    for axis, other in (AXES, AXES[::-1]):
        for n in range(1, 7):
            boxes = divide(FULL, axis, [1] * n)
            add(run(axis, n), boxes)
            add(group(axis, n), boxes)
            add("BS " + group(axis, n) + " ES", boxes)
            for side, weight in product((0, 1), range(4)):
                weights = [3, 3]
                weights[side] = weight or 3
                pair = divide(FULL, other, weights)
                for depth in (1, 2):
                    part = "BS " * depth + run(axis, n) + " ES" * depth
                    if weight:
                        part += " C" + str(weight)
                    tokens = ["S", "S"]
                    tokens[side] = part
                    cells = pair.copy()
                    cells[side : side + 1] = divide(pair[side], axis, [1] * n)
                    add((" " + other + " ").join(tokens), cells)
        for a, b in product(range(4), repeat=2):
            left, right = ["S" + (f" C{v}" if v else "") for v in (a, b)]
            add(f"{left} {axis} {right}", divide(FULL, axis, [a or 3, b or 3]))
        # Decorated leaves and damage use the full and half-block inventory.
        for a, b in product(("S", "T", "S D", "T D"), repeat=2):
            add(f"{a} {axis} {b}", divide(FULL, axis, [1, 1]))
        # Weight 3 is explicit but leaves the default half-cell size unchanged.
        for a, b in (("S C3", "T"), ("T", "S C3")):
            add(f"{a} {axis} {b}", divide(FULL, axis, [1, 1]))
        # Parallel grouped rows or columns, including unequal lengths.
        for m, n in product(range(2, 7), repeat=2):
            pair = divide(FULL, other, [1, 1])
            add(
                group(axis, m) + " " + other + " " + group(axis, n),
                divide(pair[0], axis, [1] * m) + divide(pair[1], axis, [1] * n),
            )
        # Regular grids. Bound the expanded context to 60 input glyphs.
        for count, n in product(range(3, 7), range(2, 7)):
            if count * (3 * n + 2) - 1 <= 60:
                add(
                    (" " + other + " ").join([group(axis, n)] * count),
                    [
                        b
                        for part in divide(FULL, other, [1] * count)
                        for b in divide(part, axis, [1] * n)
                    ],
                )
        # Two actual nested splits with a grouped pair in one half of a half.
        for outer, inner in product((0, 1), repeat=2):
            nodes = ["S", "S"]
            parts = ["S", "S"]
            parts[inner] = group(axis, 2)
            nodes[outer] = "BS " + (" " + other + " ").join(parts) + " ES"
            boxes = divide(FULL, axis, [1, 1])
            sub = divide(boxes[outer], other, [1, 1])
            sub[inner : inner + 1] = divide(sub[inner], axis, [1, 1])
            boxes[outer : outer + 1] = sub
            add((" " + axis + " ").join(nodes), boxes)
    # Maya vertical joins bind more tightly than horizontal joins.
    for counts in [(a, b) for a, b in product(range(1, 7), repeat=2)] + list(
        product((1, 2, 3), repeat=3)
    ):
        columns = divide(FULL, "hj", [1] * len(counts))
        add(
            " hj ".join(run("vj", n) for n in counts),
            [r for c, n in zip(columns, counts) for r in divide(c, "vj", [1] * n)],
        )
    for k in ("S", "T", "S D", "T D"):
        add(k, [FULL])
        for weight in COMP:
            add(f"{k} {weight}", [FULL])
    return dict(
        sorted(
            patterns.items(),
            key=lambda item: (-len(item[0].split()), -item[0].count("=")),
        )
    )


def frame(w, h):
    a, b = 0.04, 0.96
    q = min(0.04, 9 / w)
    r = min(0.04, 9 / h)
    return polygon(
        [
            [(a, a), (a, b), (b, b), (b, a)],
            [(a + q, a + r), (b - q, a + r), (b - q, b - r), (a + q, b - r)],
        ],
        w,
        h,
    )


def compile_assembly(src, data, out, *, preview=False):
    """Compile verified source geometry. The experimental edition enables guides."""
    if data["version"] != 2 or data.get("ligatures") or data.get("insertions"):
        raise ValueError(
            "Assembly requires v2 syllabic signs without insertions or ligatures"
        )
    if any(s["weights"] != [3, 3] for s in data["signs"]):
        raise ValueError("Assembly requires equal default weights")
    signs = {s["id"]: s for s in data["signs"]}
    patterns = templates(data)
    glyphs = {}
    widths = {}
    cmap = {}

    def put(name, g=None, advance=0, cp=None):
        if name not in glyphs:
            glyphs[name] = g if g is not None else polygon([], 0, 0)
            widths[name] = advance
            if cp is not None:
                cmap[cp] = name
        return name

    put(".notdef", frame(500, 600), 600)
    put("space", None, 300, 32)
    put("latinX", latin_x(), 500, 88)
    put("quadrat", None, 600)
    put("skip")
    for k, c in CP.items():
        put("ctrl" + k, polygon([[(0, 0), (0.5, 1), (1, 0)]], 180, 300), 200, c)
    defs = ["languagesystem DFLT dflt;"]

    def klass(name, names):
        defs.append("@" + name + " = [" + " ".join(names) + "];")

    def lookup(name, statements):
        defs.append(
            "lookup " + name + " {\n" + "\n".join(statements) + "\n} " + name + ";"
        )
        return name

    regular = [(k, "", False) for k in signs] + [("guide", "", False)]
    transformed = [
        (k, t, red)
        for red in (False, True)
        for t in [""] + TRANS
        for k in signs
        if red or t
    ]

    def label(root, t, red):
        return root + ("." + t if t else "") + (".red" if red else "")

    # Encode source characters only. Intermediate glyphs have no scalar.
    for k, t, red in regular + transformed:
        name = label(k, t, red)
        cp = (
            ((GUIDE if preview else None) if k == "guide" else signs[k]["cp"])
            if not t and not red
            else None
        )
        g = (
            glyphs[name[:-4]]
            if red
            else frame(600, 600)
            if k == "guide"
            else sized(src, signs[k], t, 600, 600)
        )
        put(name, g, 0, cp)
    klass("S", [k for k, t, r in regular])
    klass("T", [label(*item) for item in transformed])
    klass("D", ["ctrl" + k for k in DAMAGE])
    lookup("Rotate", [f"sub {k} ctrl{t} by {k}.{t};" for k in signs for t in TRANS])
    lookup(
        "Paint",
        [
            f"sub {label(k, t, False)} ctrlcm by {label(k, t, True)};"
            for t in [""] + TRANS
            for k in signs
        ],
    )
    # Give each input a placeholder for its position. Keep the contextual
    # pass length-preserving until all positions and dimensions are assigned.
    put("pending")
    lookup(
        "Expand",
        [
            f"sub {n} by pending {n};"
            for n in (label(*x) for x in regular + transformed)
        ],
    )
    lookup("Hide", [f"sub ctrl{k} by skip;" for k in [*AXES, "BS", "ES", *COMP]])
    markers = {}

    def position(i, x, y):
        marker = put(f"at{x}_{y}")
        name = ("Start" if i == 0 else "Next") + marker
        if name not in markers:
            markers[name] = marker
            target = put("first" + marker) if i == 0 else marker
            lookup(name, [f"sub pending by {target};"])
        return name

    sizes = set()
    ink = set()
    masks = set()

    def size(kind, w, h):
        name = f"Fit{kind}{w}x{h}"
        if name in sizes:
            return name
        sizes.add(name)
        selected = []
        if kind == "D":
            for i in range(1, 16):
                selected.append(put(f"mask{i}.{w}x{h}", damage(i, w, h)))
            masks.update(selected)
        else:
            for root, t, red in regular if kind == "S" else transformed:
                stem = label(root, t, False) + ("" if w == h == 600 else f".{w}x{h}")
                if stem not in glyphs:
                    put(
                        stem,
                        frame(w, h)
                        if root == "guide"
                        else sized(src, signs[root], t, w, h),
                    )
                ink.add(stem)
                selected.append(put(stem + ".red", glyphs[stem]) if red else stem)
            ink.update(selected)
        klass(name, selected)
        return lookup(name, [f"sub @{kind} by @{name};"])

    rules = []
    for pattern, boxes in patterns.items():
        steps = []
        i = 0
        for token in pattern.split():
            if token in ("S", "T") or token.startswith("="):
                x, y, w, h = boxes[i]
                kind = "T" if token == "T" else "S"
                src_token = token[1:] if token.startswith("=") else "@" + kind
                steps.extend(
                    [
                        f"pending' lookup {position(i, x, y)}",
                        f"{src_token}' lookup {size(kind, w, h)}",
                    ]
                )
                i += 1
            elif token == "D":
                steps.append(f"@D' lookup {size('D', w, h)}")
            else:
                steps.append(f"ctrl{token}' lookup Hide")
        rules.append("sub " + " ".join(steps) + ";")
    lookup("Assemble", rules)
    lookup(
        "Bases",
        [
            f"sub first{m} by quadrat {m};"
            for k, m in markers.items()
            if k.startswith("Start")
        ],
    )
    defs.append(
        "feature rlig { lookup Rotate; lookup Paint; lookup Expand; lookup Assemble; lookup Bases; } rlig;"
    )
    # The invisible base sets the advance. A located slot attaches to the
    # base, then a drawing attaches to the slot and optional damage to ink.
    positions = sorted(set(markers.values()))
    for name in positions:
        defs.append(f"markClass {name} <anchor 0 0> @M{name};")
    klass("Ink", sorted(ink))
    klass("Mask", sorted(masks))
    klass("Slots", positions)
    defs.extend(
        [
            "markClass @Ink <anchor 0 0> @Drawing;",
            "markClass @Mask <anchor 0 0> @Hatch;",
        ]
    )
    anchors = []
    for name in positions:
        x, y = name[2:].split("_")
        anchors.append(f"<anchor {x} {y}> mark @M{name}")
    defs.append("feature mark { pos base quadrat " + " ".join(anchors) + "; } mark;")
    defs.append("""feature mkmk {
lookup Draw { pos mark @Slots <anchor 0 0> mark @Drawing; } Draw;
lookup Hatch { pos mark @Ink <anchor 0 0> mark @Hatch; } Hatch;
} mkmk;
table GDEF { GlyphClassDef [quadrat space], , [@Slots @Ink @Mask skip], ; } GDEF;""")
    out.parent.mkdir(parents=True, exist_ok=True)
    save(
        out,
        glyphs,
        widths,
        cmap,
        data["family"],
        "\n".join(defs),
        data["credit"],
    )
    print(
        len(patterns),
        "patterns,",
        len(positions),
        "locations,",
        len(glyphs),
        "glyphs,",
        out.stat().st_size,
        "bytes",
    )
    return patterns
