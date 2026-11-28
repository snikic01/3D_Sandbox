import pygame
from pygame.locals import (
    DOUBLEBUF,
    KEYDOWN,
    K_ESCAPE,
    MOUSEBUTTONDOWN,
    MOUSEWHEEL,
    OPENGL,
    QUIT,
)

from core.build_controller import BuildController
from core.picking import pick_entity_at_ground, screen_to_ground_xz
from kamere.camera import Camera
from renderer.context import init_context
from renderer.scene_renderer import render_scene
from ui.hud import RtsHud
from world.entities import create_initial_entities


def handle_mouse_click(button, mx, my, height, entities):
    """Obrađuje lijevi klik (selekcija) i desni klik (komanda kretanja) na podlozi."""
    ground_hit = screen_to_ground_xz(mx, my, height)
    if ground_hit is None:
        return

    hit_x, hit_z = ground_hit

    if button == 1:
        clicked_entity = pick_entity_at_ground(entities, hit_x, hit_z)
        for entity in entities:
            entity.selected = entity is clicked_entity
    elif button == 3:
        for entity in entities:
            if entity.selected and entity.move_speed > 0.0:
                entity.set_move_target(hit_x, hit_z)


def main():
    pygame.init()
    width, height = 960, 640
    pygame.display.set_mode((width, height), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("Moj 3D Engine - Sandbox")

    init_context()
    camera = Camera()
    entities = create_initial_entities()
    hud = RtsHud()
    builder = BuildController()

    clock = pygame.time.Clock()
    running = True
    pending_clicks = []

    while running:
        dt = clock.tick(60) / 1000.0
        selected_entity = next((e for e in entities if e.selected), None)

        # 1. Obrada događaja
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    if builder.is_active:
                        builder.cancel()
                    else:
                        running = False
                else:
                    builder.handle_key(event.key, selected_entity)
            elif event.type == MOUSEWHEEL:
                camera.handle_scroll(event.y)
            elif event.type == MOUSEBUTTONDOWN and event.button in (1, 3):
                mx, my = event.pos
                if hud.is_point_over_hud(mx, my, width, height):
                    if event.button == 1:
                        builder.handle_hud_click(hud, mx, my, selected_entity)
                else:
                    pending_clicks.append((event.button, mx, my))

        # 2. Ažuriranje stanja svijeta i kamere
        keys = pygame.key.get_pressed()
        camera.update(keys, dt, width, height, enable_edge_pan=True)

        for entity in entities:
            entity.update(dt)

        # 3. Renderovanje 3D scene, preview gradnje, klikovi i 2D HUD
        render_scene(camera, entities, width, height)

        mx, my = pygame.mouse.get_pos()
        builder.draw_preview(mx, my, width, height, hud)

        for button, click_x, click_y in pending_clicks:
            if not builder.handle_world_click(button, click_x, click_y, height, entities):
                handle_mouse_click(button, click_x, click_y, height, entities)
        pending_clicks.clear()

        selected_entity = next((e for e in entities if e.selected), None)
        hud.draw(width, height, selected_entity, pending_build_type=builder.pending_build_type)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()