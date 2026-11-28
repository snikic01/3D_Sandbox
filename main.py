import pygame
from pygame.locals import DOUBLEBUF, OPENGL

from core.build_controller import BuildController
from core.input_handler import InputHandler
from kamere.camera import Camera
from renderer.context import init_context
from renderer.scene_renderer import render_scene
from ui.hud import RtsHud
from world.buildings import Building
from world.entities import create_initial_entities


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
    input_handler = InputHandler(camera, builder, hud)

    clock = pygame.time.Clock()
    running = True

    while running:
        dt = clock.tick(60) / 1000.0

        # 1. Događaji
        running = input_handler.handle_events(entities, width, height)
        if not running:
            break

        # 2. Ažuriranje kamere i entiteta
        keys = pygame.key.get_pressed()
        camera.update(keys, dt, width, height, enable_edge_pan=True)

        for entity in entities:
            if isinstance(entity, Building):
                event_out = entity.update(dt, all_entities=entities)
            else:
                entity.update(dt)

        # 3. Renderovanje scene i preview-a gradnje
        render_scene(camera, entities, width, height)

        mx, my = pygame.mouse.get_pos()
        builder.draw_preview(mx, my, width, height, hud)

        # 4. Klikovi u svijetu i HUD
        input_handler.process_world_clicks(entities, height)

        selected_entity = next((e for e in entities if e.selected), None)
        hud.draw(width, height, selected_entity, pending_build_type=builder.pending_build_type)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()