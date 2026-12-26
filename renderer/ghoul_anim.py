"""Učitavanje sekvence .obj frejmova za ghoul (kompatibilno sa creep_anim ugovorom)."""
import glob
import os

DURATION = {"idle": 1.6, "walk": 0.7, "run": 0.5, "attack": 1.6}
ATTACK_HITS = (0.30, 0.70)


def _load_mtl(mtl_path):
    colors = {}
    name = None
    if not os.path.exists(mtl_path):
        return colors
    with open(mtl_path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0] == "newmtl" and len(p) > 1:
                name = p[1]
            elif p[0] == "Kd" and name is not None and len(p) >= 4:
                colors[name] = tuple(map(float, p[1:4]))
    return colors


def _parse_face_token(tok):
    # Podržava v, v/vt, v//vn, v/vt/vn
    parts = tok.split("/")
    vi = int(parts[0]) - 1 if parts[0] else -1
    ni = int(parts[2]) - 1 if len(parts) >= 3 and parts[2] else -1
    return vi, ni


def _load_obj_tris(path, fallback_colors):
    colors = dict(fallback_colors)
    verts, norms, tris = [], [], []
    part = "ghoul"
    color = colors.get("default", (0.65, 0.65, 0.65))

    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0] == "mtllib" and len(p) > 1:
                mtl_path = os.path.join(os.path.dirname(os.path.abspath(path)), p[1])
                colors.update(_load_mtl(mtl_path))
            elif p[0] == "o" and len(p) > 1:
                part = p[1]
            elif p[0] == "v" and len(p) >= 4:
                verts.append(tuple(map(float, p[1:4])))
            elif p[0] == "vn" and len(p) >= 4:
                norms.append(tuple(map(float, p[1:4])))
            elif p[0] == "usemtl" and len(p) > 1:
                color = colors.get(p[1], color)
            elif p[0] == "f" and len(p) >= 4:
                idxs = [_parse_face_token(t) for t in p[1:]]
                # Fan triangulacija ako polygon ima > 3 temena
                for i in range(1, len(idxs) - 1):
                    tri_idxs = (idxs[0], idxs[i], idxs[i + 1])
                    v_tri = [verts[vi] for vi, _ in tri_idxs]
                    if all(ni >= 0 and ni < len(norms) for _, ni in tri_idxs):
                        n = norms[tri_idxs[0][1]]
                    else:
                        ax = v_tri[1][0] - v_tri[0][0]
                        ay = v_tri[1][1] - v_tri[0][1]
                        az = v_tri[1][2] - v_tri[0][2]
                        bx = v_tri[2][0] - v_tri[0][0]
                        by = v_tri[2][1] - v_tri[0][1]
                        bz = v_tri[2][2] - v_tri[0][2]
                        nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
                        ln = (nx * nx + ny * ny + nz * nz) ** 0.5 or 1.0
                        n = (nx / ln, ny / ln, nz / ln)
                    tris.append((color, n, v_tri))
    return part, tris


def load_ghoul(asset_dir):
    """Vraća {'idle': [tris_frame0, ...], 'walk': [tris_frame0, ...], 'base': [tris]}."""
    mtl_colors = _load_mtl(os.path.join(asset_dir, "ghoul_stylized.mtl"))
    base_path = os.path.join(asset_dir, "ghoul_stylized.obj")

    def load_seq(pattern):
        files = sorted(glob.glob(os.path.join(asset_dir, pattern)))
        return [_load_obj_tris(fp, mtl_colors)[1] for fp in files]

    model = {
        "idle": load_seq("idle/ghoul_idle_*.obj") or load_seq("ghoul_idle_*.obj"),
        "walk": load_seq("walk/ghoul_walk_*.obj") or load_seq("ghoul_walk_*.obj"),
        "base": _load_obj_tris(base_path, mtl_colors)[1] if os.path.exists(base_path) else [],
    }
    return model


def animate(model, name="idle", time=0.0):
    """Vraća listu trouglova (boja, normala, temena) za dati trenutak."""
    state = name if name in model and model[name] else ("idle" if model.get("idle") else "base")
    frames = model.get(state) or model.get("base") or []
    if not frames:
        return []
    dur = DURATION.get(name, DURATION.get(state, 1.0))
    t = (time / dur) % 1.0
    idx = min(int(t * len(frames)), len(frames) - 1)
    tris = frames[idx]

    # Poravnanje dna na y=0 kao u creep_anim.py
    low = min(v[1] for _, _, vs in tris for v in vs)
    return [(c, n, [(x, y - low, z) for x, y, z in vs]) for c, n, vs in tris]