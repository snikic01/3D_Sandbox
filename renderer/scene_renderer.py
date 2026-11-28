from renderer.context import clear_frame
from renderer.primitives import draw_cube, draw_grid, draw_selection_ring


def _draw_projectiles(projectiles):
    """Iscrtava sve aktivne projektile (metke) u 3D prostoru."""
    if not projectiles:
        return

    for proj in projectiles:
        if not getattr(proj, "active", False):
            continue
        draw_cube(
            center=tuple(proj.pos),
            size=tuple(proj.size),
            color=proj.color,
        )


def render_scene(camera, entities, width, height, projectiles=None):
    """Čisti ekran, primjenjuje kameru i iscrtava mrežu, entitete, prstenove i metke."""
    clear_frame()
    camera.apply_view(width, height)
    draw_grid(size=20, step=1.0)

    for entity in entities:
        # Preskoči potpuno nestale entitete
        if not getattr(entity, "visible", True):
            continue

        # Prsten selekcije i (ako postoji) crveni prsten dometa napada za selektovani objekat
        if entity.selected:
            radius = max(float(entity.size[0]), float(entity.size[2])) * 0.85
            draw_selection_ring(entity.pos[0], entity.pos[2], radius=radius)

            attack_range = getattr(entity, "attack_range", None)
            if attack_range:
                draw_selection_ring(
                    entity.pos[0],
                    entity.pos[2],
                    radius=float(attack_range),
                    y=0.01,
                    segments=48,
                    color=(0.95, 0.35, 0.25),
                )

        # Glavni 3D oblik entiteta (jedinice, creep-a ili zgrade)
        draw_cube(
            center=tuple(entity.pos),
            size=tuple(entity.size),
            color=entity.color,
        )

    # Iscrtaj metke koji trenutno lete ka svojim metama
    _draw_projectiles(projectiles)