"""Učitavanje creep.obj i proceduralne animacije (bez spoljnih biblioteka)."""
import math
import os

# deo: (roditelj, tačka rotacije). Roditelji moraju biti pre dece.
RIG = {"kukovi": (None, (0, .39, -.09)), "trup": ("kukovi", (0, .44, -.07)),
       "glava": ("trup", (0, .62, .14)), "vilica": ("glava", (0, .62, .21))}
for s, n in ((-1, "L"), (1, "R")):
    RIG.update({
        "nadlaktica_" + n: ("trup", (s * .21, .58, .08)),
        "podlaktica_" + n: ("nadlaktica_" + n, (s * .31, .38, .04)),
        "saka_" + n: ("podlaktica_" + n, (s * .29, .19, .21)),
        "butina_" + n: ("kukovi", (s * .11, .39, -.09)),
        "potkolenica_" + n: ("butina_" + n, (s * .17, .24, .08)),
        "stopalo_" + n: ("potkolenica_" + n, (s * .15, .11, -.09)),
    })

DURATION = {"idle": 2.0, "run": 0.5, "attack": 0.8}   # sekunde po ciklusu
ATTACK_HITS = (0.30, 0.70)   # deo ciklusa u kom kandža pogađa


def load_creep(path):
    """Vraća {deo: [(boja, normala, [v1, v2, v3]), ...]}."""
    colors, verts, norms, model = {}, [], [], {}
    part, color = None, (1, 1, 1)
    with open(path) as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0] == "mtllib":
                with open(os.path.join(os.path.dirname(os.path.abspath(path)), p[1])) as m:
                    for q in map(str.split, m):
                        if q and q[0] == "newmtl":
                            name = q[1]
                        elif q and q[0] == "Kd":
                            colors[name] = tuple(map(float, q[1:4]))
            elif p[0] == "o":
                part = p[1]
                model[part] = []
            elif p[0] == "v":
                verts.append(tuple(map(float, p[1:4])))
            elif p[0] == "vn":
                norms.append(tuple(map(float, p[1:4])))
            elif p[0] == "usemtl":
                color = colors[p[1]]
            elif p[0] == "f":
                idx = [c.split("//") for c in p[1:]]
                model[part].append((color, norms[int(idx[0][1]) - 1],
                                    [verts[int(i[0]) - 1] for i in idx]))
    return model


def _keys(t, keys):
    """Glatka interpolacija između ključnih poza [(vreme, vrednost), ...]."""
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0)
            return a + (b - a) * u * u * (3 - 2 * u)
    return keys[-1][1]


def _pose(name, t):
    """Uglovi (rx, ry, rz) u stepenima po delu. Negativan rx = ud ide napred."""
    a = {}
    w = 2 * math.pi * t
    if name == "idle":
        b = math.sin(w)
        a["trup"] = (3 * b, 0, 0)
        a["glava"] = (-3 * b, 14 * math.sin(w) ** 3, 0)
        a["vilica"] = (8 + 8 * b, 0, 0)
        for n, s in (("L", -1), ("R", 1)):
            a["nadlaktica_" + n] = (-4 * b, 0, s * 3 * b)
            a["saka_" + n] = (8 * math.sin(w * 2 + s), 0, 0)
    elif name == "run":
        a["trup"] = (16 + 9 * math.sin(w), 6 * math.sin(w), 0)
        a["glava"] = (-18 - 7 * math.sin(w), -5 * math.sin(w), 0)
        a["vilica"] = (14 + 8 * math.sin(w * 2), 0, 0)
        for n, off in (("L", 0.0), ("R", 0.9)):   # skoro u galopu
            arm, leg = w + off, w + off + 2.4
            a["nadlaktica_" + n] = (-18 - 48 * math.sin(arm), 0, 0)
            a["podlaktica_" + n] = (-22 * max(0, math.cos(arm)), 0, 0)
            a["saka_" + n] = (30 * math.cos(arm), 0, 0)
            a["butina_" + n] = (-38 * math.sin(leg), 0, 0)
            a["potkolenica_" + n] = (30 * max(0, math.cos(leg)), 0, 0)
            a["stopalo_" + n] = (-25 * math.cos(leg), 0, 0)
    elif name == "attack":
        # zamah desnom (pogodak 0.30), pa levom (pogodak 0.70)
        def swing(hit, keys):
            return _keys((t - hit + 0.30) % 1.0, keys)
        twist = 0
        for n, s, hit in (("R", 1, ATTACK_HITS[0]), ("L", -1, ATTACK_HITS[1])):
            up = swing(hit, [(0, 0), (.18, -125), (.30, -35), (.42, 15), (.65, 0), (1, 0)])
            out = swing(hit, [(0, 0), (.18, 35), (.30, -20), (.42, -30), (.65, 0), (1, 0)])
            a["nadlaktica_" + n] = (up, 0, s * out)
            a["podlaktica_" + n] = (swing(hit, [(0, 0), (.18, -45), (.30, -5), (.65, 0), (1, 0)]), 0, 0)
            a["saka_" + n] = (swing(hit, [(0, 0), (.18, -30), (.30, 35), (.55, 0), (1, 0)]), 0, 0)
            twist += s * swing(hit, [(0, 0), (.18, 18), (.32, -22), (.60, 0), (1, 0)])
        a["trup"] = (10 + 7 * math.sin(w * 2 - 2.2), twist, 0)
        a["glava"] = (-10, -twist * .6, 0)
        a["vilica"] = (18 + 14 * math.sin(w * 2 - 1.5), 0, 0)
        for n in "LR":
            a["butina_" + n] = (-9, 0, 0)
            a["potkolenica_" + n] = (16, 0, 0)
            a["stopalo_" + n] = (-7, 0, 0)
    return a


def _matrix(rx, ry, rz):
    cx, sx = math.cos(math.radians(rx)), math.sin(math.radians(rx))
    cy, sy = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    cz, sz = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    return _mm(((cy, 0, sy), (0, 1, 0), (-sy, 0, cy)),
               _mm(((1, 0, 0), (0, cx, -sx), (0, sx, cx)),
                   ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))))


def _mm(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _mv(m, v):
    return tuple(m[i][0] * v[0] + m[i][1] * v[1] + m[i][2] * v[2] for i in range(3))


def animate(model, name="idle", time=0.0):
    """Vraća listu trouglova (boja, normala, temena) za dati trenutak u sekundama."""
    t = (time / DURATION[name]) % 1.0
    angles = _pose(name, t)
    world, tris = {}, []
    for part, (parent, pivot) in RIG.items():
        pm, po = world[parent] if parent else (((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0, 0, 0))
        r = _matrix(*angles.get(part, (0, 0, 0)))
        m = _mm(pm, r)
        # x' = m*x + o
        rp = _mv(r, pivot)
        o = tuple(a + b for a, b in zip(_mv(pm, tuple(p - q for p, q in zip(pivot, rp))), po))
        world[part] = (m, o)
        for color, n, verts in model.get(part, ()):
            tris.append((color, _mv(m, n),
                         [tuple(a + b for a, b in zip(_mv(m, v), o)) for v in verts]))
    # drži najnižu tačku na tlu; pri trčanju mali skok
    low = min(v[1] for _, _, vs in tris for v in vs)
    hop = 0.07 * max(0, math.sin(2 * math.pi * t)) if name == "run" else 0
    return [(c, n, [(x, y - low + hop, z) for x, y, z in vs]) for c, n, vs in tris]
