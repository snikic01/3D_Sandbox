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


def _resolve_unit_vs_building(unit, u_rad: float, building):
    """Izgurava pokretnu jedinicu van XZ pravougaonika statične zgrade uz glatko klizanje uz ivicu."""
    ux = float(unit.pos[0])
    uz = float(unit.pos[2])

    bx = float(building.pos[0])
    bz = float(building.pos[2])
    half_w = float(building.size[0]) * 0.5 + u_rad
    half_d = float(building.size[2]) * 0.5 + u_rad

    dx = ux - bx
    dz = uz - bz

    overlap_x = half_w - abs(dx)
    overlap_z = half_d - abs(dz)

    if overlap_x <= 0.0 or overlap_z <= 0.0:
        return

    if overlap_x < overlap_z:
        sign_x = 1.0 if dx >= 0.0 else -1.0
        unit.pos[0] = bx + sign_x * half_w
    else:
        sign_z = 1.0 if dz >= 0.0 else -1.0
        unit.pos[2] = bz + sign_z * half_d


def _resolve_unit_vs_unit(a, a_rad: float, a_movable: bool, b, b_rad: float, b_movable: bool):
    """Razdvaja dve preklapajuće jedinice u XZ ravni."""
    ax, az = float(a.pos[0]), float(a.pos[2])
    bx, bz = float(b.pos[0]), float(b.pos[2])

    min_dist = a_rad + b_rad
    dx = bx - ax
    dz = bz - az
    dist_sq = dx * dx + dz * dz

    if dist_sq >= min_dist * min_dist:
        return

    dist = math.sqrt(dist_sq)
    overlap = min_dist - dist
    if dist < 1e-5:
        nx, nz = 1.0, 0.0
    else:
        inv_dist = 1.0 / dist
        nx, nz = dx * inv_dist, dz * inv_dist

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
    if n < 2:
        return

    radii: list[float] = []
    movables: list[bool] = []
    for e in active:
        sx = float(e.size[0])
        sz = float(e.size[2])
        radii.append(0.5 * math.hypot(sx, sz) * 0.80)
        movables.append(float(getattr(e, "move_speed", 0.0)) > 0.0)

    for i in range(n):
        a = active[i]
        a_mov = movables[i]
        a_rad = radii[i]

        for j in range(i + 1, n):
            b = active[j]
            b_mov = movables[j]

            if not a_mov and not b_mov:
                continue

            if a_mov and not b_mov:
                _resolve_unit_vs_building(a, a_rad, b)
            elif b_mov and not a_mov:
                _resolve_unit_vs_building(b, radii[j], a)
            else:
                _resolve_unit_vs_unit(a, a_rad, True, b, radii[j], True)