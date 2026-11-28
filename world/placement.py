def has_build_obstruction(pos, size, entities, ignore_entities=None, padding=0.05):
    """Vraća True ako hitbox na (pos, size) udara u neki postojeći entitet."""
    ignored = set(ignore_entities or ())
    px, py, pz = float(pos[0]), float(pos[1]), float(pos[2])
    sx = float(size[0]) + padding
    sy = float(size[1]) + padding
    sz = float(size[2]) + padding

    min_x, max_x = px - sx * 0.5, px + sx * 0.5
    min_y, max_y = py - sy * 0.5, py + sy * 0.5
    min_z, max_z = pz - sz * 0.5, pz + sz * 0.5

    for ent in entities:
        if ent in ignored or not getattr(ent, "visible", True):
            continue
        if getattr(ent, "is_ghost", False):
            continue

        epos = ent.pos
        esize = ent.size
        ex, ey, ez = float(epos[0]), float(epos[1]), float(epos[2])
        esx, esy, esz = float(esize[0]), float(esize[1]), float(esize[2])

        e_min_x, e_max_x = ex - esx * 0.5, ex + esx * 0.5
        e_min_y, e_max_y = ey - esy * 0.5, ey + esy * 0.5
        e_min_z, e_max_z = ez - esz * 0.5, ez + esz * 0.5

        overlap_x = (min_x < e_max_x) and (max_x > e_min_x)
        overlap_y = (min_y < e_max_y) and (max_y > e_min_y)
        overlap_z = (min_z < e_max_z) and (max_z > e_min_z)

        if overlap_x and overlap_y and overlap_z:
            return True

    return False