import pygame
from pygame.locals import DOUBLEBUF, OPENGL

from core.build_controller import BuildController
from core.input_handler import InputHandler
from kamere.camera import Camera
from renderer.context import init_context
from renderer.scene_renderer import render_scene
from ui.hud import RtsHud
from world.buildings import Building
from world.spawner import create_initial_entities
from world.collisions import resolve_collisions


def main():
    """Glavna petlja 3D RTS engine-a: događaji, ažuriranje svijeta, renderovanje i HUD."""
    pygame.init()
    width, height = 960, 640
    pygame.display.set_mode((width, height), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("Moj 3D Engine - Sandbox")

    # Inicijalizacija OpenGL konteksta, kamere, entiteta, HUD-a i kontrolera
    init_context()
    camera = Camera()
    entities = create_initial_entities()
    projectiles = []
    hud = RtsHud()
    builder = BuildController()
    input_handler = InputHandler(camera, builder, hud)

    clock = pygame.time.Clock()
    running = True

    while running:
        # Delta time u sekundama (ograničeno preko 60 FPS clock-a)
        dt = clock.tick(60) / 1000.0

        # 1. Obrada ulaznih događaja (tastatura, miš, izlaz)
        running = input_handler.handle_events(entities, width, height)
        if not running:
            break

        # 2. Ažuriranje kamere, entiteta, projektila i čišćenje nestalih objekata
        keys = pygame.key.get_pressed()
        camera.update(keys, dt, width, height, enable_edge_pan=True)

        for entity in entities:
            if isinstance(entity, Building):
                spawned = entity.update(dt, all_entities=entities)
                if spawned is not None and hasattr(spawned, "update") and hasattr(spawned, "active"):
                    projectiles.append(spawned)
            else:
                entity.update(dt, all_entities=entities)

        # Razriješi sudare jedinica sa zgradama i drugim jedinicama u XZ ravni
        resolve_collisions(entities)

        # Ažuriraj samo validne projektile
        for proj in projectiles:
            if hasattr(proj, "update"):
                proj.update(dt)
        projectiles = [proj for proj in projectiles if getattr(proj, "active", False)]
        
        # Pomjeranje aktivnih metaka i uklanjanje onih koji su pogodili ili izgubili metu
        for proj in projectiles:
            proj.update(dt)
        projectiles = [proj for proj in projectiles if proj.active]

        # Ukloni entitete koji su završili animaciju nestajanja (is_finished == True)
        entities[:] = [e for e in entities if not getattr(e, "is_finished", False)]

        # 3. Renderovanje 3D scene, projektila i preview-a gradnje
        render_scene(camera, entities, width, height, projectiles=projectiles)

        mx, my = pygame.mouse.get_pos()
        builder.draw_preview(mx, my, width, height, hud)

        # 4. Izvršavanje klikova na svijet/HUD i iscrtavanje donjeg HUD panela
        input_handler.process_world_clicks(entities, height)

        selected_entity = next((e for e in entities if e.selected), None)
        hud.draw(width, height, selected_entity, pending_build_type=builder.pending_build_type)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()