import pygame
from pygame.locals import DOUBLEBUF, OPENGL

from core.build_controller import BuildController
from core.input_handler import InputHandler
from kamere.camera import Camera
from renderer.context import init_context
from renderer.scene_renderer import render_scene
from ui.hud import RtsHud
from ui.pause_menu import PauseMenu
from ui.start_menu import StartMenu
from ui.top_header import TopHeader
from world.buildings import Building
from world.collisions import resolve_collisions
from world.spawner import create_initial_entities


def _reset_singleplayer_world(selected_map=None):
    """Kreira početne entitete i čistu borbenu/graditeljsku sesiju za Single Player."""
    # TODO: Kada uvedemo format JSON mapa iz Map Editor-a, ovde učitavamo selected_map["path"]
    _ = selected_map
    entities = create_initial_entities()
    projectiles = []
    return entities, projectiles


def _consume_header_menu_click(top_header):
    """Proverava da li je u ovom frejmu kliknuto levim dugmetom na gornje-levo Menu dugme."""
    btn_rect = getattr(top_header, "menu_button_rect", None)
    if btn_rect is None:
        return False
    for ev in pygame.event.get(pygame.MOUSEBUTTONDOWN):
        if ev.button == 1 and btn_rect.collidepoint(ev.pos):
            return True
        pygame.event.post(ev)
    return False


def main():
    """Glavna petlja 3D RTS engine-a: početni meni, pauza/meni u igri, simulacija, render i HUD."""
    pygame.init()
    width, height = 960, 640
    pygame.display.set_mode((width, height), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("Moj 3D Engine - Sandbox")

    # Inicijalizacija OpenGL konteksta, kamere, menija, entiteta, HUD-a i kontrolera
    init_context()
    camera = Camera()
    start_menu = StartMenu(maps_dir="maps")
    top_header = TopHeader()
    pause_menu = PauseMenu()

    current_map = None
    entities, projectiles = _reset_singleplayer_world(current_map)
    hud = RtsHud()
    builder = BuildController()
    input_handler = InputHandler(camera, builder, hud)

    mode = "menu"  # "menu" | "playing"
    clock = pygame.time.Clock()
    running = True

    while running:
        dt = clock.tick(60) / 1000.0

        if mode == "menu":
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    break
                if event.type == pygame.VIDEORESIZE:
                    width, height = event.w, event.h

                result = start_menu.handle_event(event)
                if result:
                    action = result.get("action")
                    if action == "exit":
                        running = False
                        break
                    elif action == "start_singleplayer":
                        current_map = result.get("map")
                        entities, projectiles = _reset_singleplayer_world(current_map)
                        builder.pending_build_type = None
                        pause_menu.close()
                        mode = "playing"
                        break

            if running and mode == "menu":
                start_menu.render(width, height)
                pygame.display.flip()
            continue

        # --- SINGLE PLAYER ("playing") ---
        if pause_menu.is_open:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    break
                if event.type == pygame.VIDEORESIZE:
                    width, height = event.w, event.h

                outcome = pause_menu.handle_event(event)
                if outcome == "restart_game":
                    entities, projectiles = _reset_singleplayer_world(current_map)
                    builder.pending_build_type = None
                    break
                elif outcome == "back_to_start_menu":
                    mode = "menu"
                    start_menu.screen = "main"
                    break
                elif outcome == "exit_program":
                    running = False
                    break

            if not running or mode != "playing":
                continue

            render_scene(camera, entities, width, height, projectiles=projectiles)
            selected_entity = next((e for e in entities if e.selected), None)
            hud.draw(width, height, selected_entity, pending_build_type=builder.pending_build_type)
            top_header.render(width, height)
            pause_menu.render(width, height)
            pygame.display.flip()
            continue

        # Provera klika na Menu dugme u gornjem levom uglu pre obrade događaja u input_handler-u
        if _consume_header_menu_click(top_header):
            pause_menu.open()
            render_scene(camera, entities, width, height, projectiles=projectiles)
            selected_entity = next((e for e in entities if e.selected), None)
            hud.draw(width, height, selected_entity, pending_build_type=builder.pending_build_type)
            top_header.render(width, height)
            pause_menu.render(width, height)
            pygame.display.flip()
            continue

        # 1. Obrada ulaznih događaja (tastatura, miš, izlaz)
        running = input_handler.handle_events(entities, width, height)
        if not running:
            break

        # 2. Ažuriranje kamere, entiteta, sudara i projektila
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

        # Pomjeranje aktivnih metaka i uklanjanje onih koji su pogodili ili izgubili metu
        for proj in projectiles:
            if hasattr(proj, "update"):
                proj.update(dt)
        projectiles = [proj for proj in projectiles if getattr(proj, "active", False)]

        # Ukloni entitete koji su završili animaciju nestajanja (is_finished == True)
        entities[:] = [e for e in entities if not getattr(e, "is_finished", False)]

        # 3. Renderovanje 3D scene, metaka i ghost preview-a gradnje
        render_scene(camera, entities, width, height, projectiles=projectiles)

        mx, my = pygame.mouse.get_pos()
        builder.draw_preview(mx, my, width, height, hud, entities=entities)

        # 4. Izvršavanje klikova na svijet/HUD, iscrtavanje HUD-a i gornjeg-levog header-a
        input_handler.process_world_clicks(entities, height)

        selected_entity = next((e for e in entities if e.selected), None)
        hud.draw(width, height, selected_entity, pending_build_type=builder.pending_build_type)
        top_header.render(width, height)

        pygame.display.flip()

    pause_menu.dispose()
    top_header.dispose()
    start_menu.dispose()
    pygame.quit()


if __name__ == "__main__":
    main()