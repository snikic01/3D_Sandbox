import math


def _is_active_collider(entity) -> bool:
    """Vraća True ako entitet učestvuje u kolizijama (živ, vidljiv, nije u fazi nestajanja i nije prohodna otvorena kapija)."""
    if entity is None:
        return False
    if not getattr(entity, "visible", True):
        return False
    if not getattr(entity, "is_alive", True) or getattr(entity, "is_dying", False):
        return False
    if getattr(entity, "is_passable", False):
        return False
    return True


def _xz_radius(entity) -> float:
    """Procjenjuje radijus entiteta u XZ ravni na osnovu širine i dubine."""
    sx = float(entity.size[0])
    sz = float(entity.size[2])
    return 0.5 * math.hypot(sx, sz) * 0.82


def _resolve_unit_vs_building(unit, building):
    """Izgurava pokretnu jedinicu van XZ pravougaonika statične zgrade uz glatko klizanje uz ivicu."""
    ux = float(unit.pos[0])
    uz = float(unit.pos[2])
    u_rad = _xz_radius(unit)

    bx = float(building.pos[0])
    bz = float(building.pos[2])
    half_w = float(building.size[0]) * 0.5 + u_rad
    half_d = float(building.size[2]) * 0.5 + u_rad

    dx = ux - bx
    dz = uz - bz

    overlap_x = half_w - abs(dx)
    overlap_z = half_d - abs(dz)

    # Nema preklapanja ako je razmak po bar jednoj osi veći ili jednak zbiru polu-dimenzija
    if overlap_x <= 0.0 or overlap_z <= 0.0:
        return

    # Razdvoji po osi manjeg preklapanja da jedinica može prirodno da klizi duž zida zgrade
    if overlap_x < overlap_z:
        sign_x = 1.0 if dx >= 0.0 else -1.0
        unit.pos[0] = bx + sign_x * half_w
    else:
        sign_z = 1.0 if dz >= 0.0 else -1.0
        unit.pos[2] = bz + sign_z * half_d


def _resolve_unit_vs_unit(a, b):
    """Razdvaja dvije preklapajuće jedinice u XZ ravni."""
    ax, az = float(a.pos[0]), float(a.pos[2])
    bx, bz = float(b.pos[0]), float(b.pos[2])

    min_dist = _xz_radius(a) + _xz_radius(b)
    dx = bx - ax
    dz = bz - az
    dist = math.hypot(dx, dz)

    if dist >= min_dist:
        return

    overlap = min_dist - dist
    if dist < 1e-5:
        # Ako su tačno na istoj tački, razdvoji ih po X osi
        nx, nz = 1.0, 0.0
    else:
        nx, nz = dx / dist, dz / dist

    a_movable = float(getattr(a, "move_speed", 0.0)) > 0.0
    b_movable = float(getattr(b, "move_speed", 0.0)) > 0.0

    if a_movable and b_movable:
        push = overlap * 0.5
        a.pos[0] -= nx * push
        a.pos[2] -= nz * push
        b.pos[0] += nx * push
        b.pos[2] += nz * push
    elif a_movable:
        a.pos[0] -= nx * overlap
        a.pos[2] -= nz * overlap
    elif b_movable:
        b.pos[0] += nx * overlap
        b.pos[2] += nz * overlap


def resolve_collisions(entities):
    """Rješava kolizije u XZ ravni između jedinica i zgrada, kao i između samih jedinica."""
    if not entities:
        return

    active = [e for e in entities if _is_active_collider(e)]
    n = len(active)

    # Više kratkih iteracija smanjuje trzanje kada se više jedinica sudari oko iste zgrade
    for _ in range(2):
        for i in range(n):
            a = active[i]
            a_movable = float(getattr(a, "move_speed", 0.0)) > 0.0

            for j in range(i + 1, n):
                b = active[j]
                b_movable = float(getattr(b, "move_speed", 0.0)) > 0.0

                # Ako nijedan objekat ne može da se pomjera (npr. dvije zgrade), nema šta da se gura
                if not a_movable and not b_movable:
                    continue

                if a_movable and not b_movable:
                    _resolve_unit_vs_building(a, b)
                elif b_movable and not a_movable:
                    _resolve_unit_vs_building(b, a)
                else:
                    _resolve_unit_vs_unit(a, b)