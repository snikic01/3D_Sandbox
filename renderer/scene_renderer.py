from renderer.context import clear_frame
from renderer.primitives import draw_cube, draw_grid, draw_selection_ring


def render_scene(camera, entities, width, height):
    clear_frame()
    camera.apply_view(width, height)
    draw_grid(size=20, step=1.0)

    for entity in entities:
        if entity.selected:
            radius = max(float(entity.size[0]), float(entity.size[2])) * 0.85
            draw_selection_ring(entity.pos[0], entity.pos[2], radius=radius)

        draw_cube(
            center=tuple(entity.pos),
            size=tuple(entity.size),
            color=entity.color,
        )