from pathlib import Path
import time
import pygame
from pygame.locals import DOUBLEBUF, FULLSCREEN, OPENGL, RESIZABLE

from kamere.camera import Camera
from core.build_controller import BuildController
from core.input_handler import InputHandler
from core.map_editor import MapEditorSession
from renderer.context import init_context
from renderer.scene_renderer import render_scene
from ui.hud import RtsHud
from ui.map_editor_ui import MapEditorUI
from ui.pause_menu import PauseMenu
from ui.start_menu import StartMenu
from ui.top_header import TopHeader
from world.buildings import Building
from world.collisions import resolve_collisions
from world.map_io import load_map
from world.spawner import create_initial_entities, spawn_entities_from_map
from world.terrain import TerrainSystem

GAME_CAPTION = "Moj 3D Engine - Sandbox"


def _apply_display_mode(fullscreen: bool, fallback_size: tuple[int, int] = (960, 640)) -> tuple[int, int]:
    """Postavlja fullscreen ili windowed OpenGL prozor i vraća aktuelne (width, height)."""
    info = pygame.display.Info()
    if fullscreen:
        w = info.current_w if info.current_w > 0 else fallback_size[0]
        h = info.current_h if info.current_h > 0 else fallback_size[1]
        flags = DOUBLEBUF | OPENGL | FULLSCREEN
    else:
        w, h = fallback_size
        flags = DOUBLEBUF | OPENGL | RESIZABLE

    pygame.display.set_mode((w, h), flags)
    pygame.display.set_caption(GAME_CAPTION)
    init_context()
    return w, h


def _reset_singleplayer_world(selected_map=None):
    """Kreira početne entitete, projektile i teren za Single Player."""
    projectiles = []
    terrain = TerrainSystem()

    if selected_map is None:
        entities = create_initial_entities()
    else:
        map_path = selected_map.get("path") if isinstance(selected_map, dict) else selected_map
        p = Path(map_path) if map_path else None
        if p and p.exists():
            map_data = load_map(p)
            terrain.from_map_terrain(map_data.get("terrain"))
            entities = spawn_entities_from_map(map_data, terrain=terrain)
        else:
            entities = create_initial_entities()

    for ent in entities:
        ent.terrain = terrain
        if hasattr(terrain, "get_height_at_world"):
            gy = float(terrain.get_height_at_world(float(ent.pos[0]), float(ent.pos[2])))
            if not hasattr(ent, "base_y_offset") or ent.base_y_offset is None:
                ent.base_y_offset = float(ent.pos[1])
            target_y = gy + float(ent.base_y_offset)
            if isinstance(ent.pos, list):
                ent.pos[1] = target_y
            elif isinstance(ent.pos, tuple):
                ent.pos = (float(ent.pos[0]), target_y, float(ent.pos[2]))

    return entities, projectiles, terrain


def _bind_world_systems(terrain, builder, input_handler):
    """Osigurava da gradnja i obrada klikova koriste aktuelni TerrainSystem."""
    builder.terrain = terrain
    input_handler.terrain = terrain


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


def _find_selected_entity(entities):
    for e in entities:
        if getattr(e, "selected", False):
            return e
    return None


def main():
    """Glavna petlja 3D RTS engine-a: početni meni, editor mapa, pauza/meni u igri, simulacija, render i HUD."""
    pygame.init()
    windowed_size = (960, 640)
    is_fullscreen = True
    width, height = _apply_display_mode(is_fullscreen, windowed_size)

    camera = Camera()
    start_menu = StartMenu(maps_dir="maps")
    top_header = TopHeader()
    pause_menu = PauseMenu()
    editor = MapEditorSession(maps_dir="maps")
    editor_ui = MapEditorUI()

    current_map = None
    entities, projectiles, terrain = _reset_singleplayer_world(current_map)
    hud = RtsHud()
    builder = BuildController(terrain=terrain)
    input_handler = InputHandler(camera, builder, hud, terrain=terrain)
    _bind_world_systems(terrain, builder, input_handler)

    mode = "menu"  # "menu" | "playing" | "editor"
    clock = pygame.time.Clock()
    running = True
    last_lag_log = 0.0

    def toggle_fullscreen():
        nonlocal is_fullscreen, width, height
        is_fullscreen = not is_fullscreen
        width, height = _apply_display_mode(is_fullscreen, windowed_size)

    terrain_painting_btn: int | None = None  # 1 = LMB paint, 3 = RMB erase water

    while running:
        dt = min(clock.tick(60) / 1000.0, 0.1)

        if mode == "menu":
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    break
                if event.type == pygame.VIDEORESIZE and not is_fullscreen:
                    width, height = event.w, event.h
                    windowed_size = (width, height)
                    init_context()

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F11 or (event.key == pygame.K_RETURN and (event.mod & pygame.KMOD_ALT)):
                        toggle_fullscreen()
                        continue
                    if event.key == pygame.K_e:
                        editor.new_map(name="Custom Map", filename="custom_map.rtsmap")
                        editor_ui.reset_overlays()
                        mode = "editor"
                        break

                result = start_menu.handle_event(event)
                if result:
                    action = result.get("action")
                    if action == "exit":
                        running = False
                        break
                    elif action == "start_singleplayer":
                        current_map = result.get("map")
                        entities, projectiles, terrain = _reset_singleplayer_world(current_map)
                        _bind_world_systems(terrain, builder, input_handler)
                        builder.pending_build_type = None
                        pause_menu.close()
                        pygame.display.set_caption(GAME_CAPTION)
                        mode = "playing"
                        break
                    elif action == "open_editor":
                        selected = result.get("map")
                        sel_path = selected.get("path") if isinstance(selected, dict) else selected
                        if sel_path and Path(sel_path).exists():
                            editor.load_from_file(sel_path)
                        else:
                            editor.new_map(name="Custom Map", filename="custom_map.rtsmap")
                        editor_ui.reset_overlays()
                        mode = "editor"
                        break

            if running and mode == "menu":
                start_menu.render(width, height)
                pygame.display.flip()
            continue

        # --- MAP EDITOR ("editor") ---
        if mode == "editor":
            pending_editor_clicks = []
            pending_delete_at_cursor = False

            for event in pygame.event.get():
                if event.type == pygame.MOUSEBUTTONUP and event.button in (1, 3):
                    if terrain_painting_btn == event.button:
                        terrain_painting_btn = None
                if event.type == pygame.QUIT:
                    running = False
                    break
                if event.type == pygame.VIDEORESIZE and not is_fullscreen:
                    width, height = event.w, event.h
                    windowed_size = (width, height)
                    init_context()

                if event.type == pygame.KEYDOWN and (
                    event.key == pygame.K_F11 or (event.key == pygame.K_RETURN and (event.mod & pygame.KMOD_ALT))
                ):
                    toggle_fullscreen()
                    continue

                ui_res = editor_ui.handle_event(event, editor)
                ui_action = ui_res.get("action")
                if ui_action == "save":
                    editor.save_to_file()
                    continue
                elif ui_action == "play_test":
                    saved = editor.save_to_file()
                    current_map = str(saved)
                    entities, projectiles, terrain = _reset_singleplayer_world(current_map)
                    _bind_world_systems(terrain, builder, input_handler)
                    builder.pending_build_type = None
                    pause_menu.close()
                    editor_ui.reset_overlays()
                    pygame.display.set_caption(GAME_CAPTION)
                    mode = "playing"
                    break
                elif ui_action == "exit_editor":
                    editor_ui.reset_overlays()
                    pygame.display.set_caption(GAME_CAPTION)
                    mode = "menu"
                    start_menu.screen = "main"
                    break

                if ui_res.get("consumed"):
                    continue

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if getattr(editor, "is_dirty", False):
                            editor_ui.confirm_exit_unsaved = True
                        else:
                            editor_ui.reset_overlays()
                            pygame.display.set_caption(GAME_CAPTION)
                            mode = "menu"
                            start_menu.screen = "main"
                            break
                    elif event.key == pygame.K_1:
                        editor_ui.erase_mode = False
                        editor_ui.active_tab = "units_buildings"
                        editor.tool = "farm"
                    elif event.key == pygame.K_2:
                        editor_ui.erase_mode = False
                        editor_ui.active_tab = "units_buildings"
                        editor.tool = "turret"
                    elif event.key == pygame.K_3:
                        editor_ui.erase_mode = False
                        editor_ui.active_tab = "units_buildings"
                        editor.tool = "creep"
                    elif event.key == pygame.K_4:
                        editor_ui.erase_mode = False
                        editor_ui.active_tab = "units_buildings"
                        editor.tool = "hero"
                    elif event.key == pygame.K_5:
                        editor_ui.erase_mode = False
                        editor_ui.active_tab = "units_buildings"
                        editor.tool = "wall"
                    elif event.key == pygame.K_6:
                        editor_ui.erase_mode = False
                        editor_ui.active_tab = "units_buildings"
                        editor.tool = "gate"
                    elif event.key in (pygame.K_r, pygame.K_v):
                        if hasattr(editor, "toggle_wall_orientation"):
                            editor.toggle_wall_orientation()
                    elif event.key == pygame.K_TAB:
                        editor_ui.erase_mode = False
                        editor.cycle_tool()
                    elif event.key == pygame.K_t:
                        editor.cycle_slot(step=1) if hasattr(editor, "cycle_slot") else editor.toggle_team()
                    elif event.key == pygame.K_F5 or (
                        event.key == pygame.K_s and (event.mod & pygame.KMOD_CTRL)
                    ):
                        editor.save_to_file()
                    elif event.key == pygame.K_F9:
                        saved = editor.save_to_file()
                        current_map = str(saved)
                        entities, projectiles, terrain = _reset_singleplayer_world(current_map)
                        _bind_world_systems(terrain, builder, input_handler)
                        builder.pending_build_type = None
                        pause_menu.close()
                        editor_ui.reset_overlays()
                        pygame.display.set_caption(GAME_CAPTION)
                        mode = "playing"
                        break
                    elif event.key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                        pending_delete_at_cursor = True

                if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
                    if editor_ui.is_point_over_ui(event.pos):
                        continue
                    if editor_ui.active_tab == "terrain":
                        terrain_painting_btn = event.button
                    pending_editor_clicks.append((event.pos[0], event.pos[1], event.button))

            if not running or mode != "editor":
                continue

            if not editor_ui.confirm_exit_unsaved:
                keys = pygame.key.get_pressed()
                camera.update(keys, dt, width, height, enable_edge_pan=True)

            mx, my = pygame.mouse.get_pos()
            editor_preview = None
            terrain_brush_preview = None
            over_ui = editor_ui.is_point_over_ui((mx, my)) or editor_ui.confirm_exit_unsaved
            if over_ui:
                terrain_painting_btn = None
            else:
                camera.apply_view(width, height)
                hit = editor.screen_to_ground_xz(mx, my, height)
                if hit is not None:
                    if editor_ui.active_tab == "terrain" and hasattr(editor, "build_terrain_brush_preview"):
                        terrain_brush_preview = editor.build_terrain_brush_preview(hit[0], hit[1])
                        if terrain_painting_btn == 1:
                            editor.paint_terrain_at(hit[0], hit[1])
                        elif terrain_painting_btn == 3:
                            if editor.terrain.apply_brush(
                                hit[0],
                                hit[1],
                                mode="erase_water",
                                radius_tiles=editor.terrain_brush_radius,
                            ):
                                editor._sync_entities_to_terrain()
                                editor.is_dirty = True
                    elif hasattr(editor, "build_ghost_preview"):
                        editor_preview = editor.build_ghost_preview(
                            hit[0],
                            hit[1],
                            erase_mode=editor_ui.erase_mode,
                        )

            if pending_delete_at_cursor and not over_ui:
                camera.apply_view(width, height)
                hit = editor.screen_to_ground_xz(mx, my, height)
                if hit is not None:
                    editor.remove_nearest_entity(hit[0], hit[1], max_radius=2.0)

            if pending_editor_clicks:
                camera.apply_view(width, height)
                for cx, cy, btn in pending_editor_clicks:
                    hit = editor.screen_to_ground_xz(cx, cy, height)
                    if hit is not None:
                        if editor_ui.active_tab == "terrain":
                            if btn == 1:
                                editor.paint_terrain_at(hit[0], hit[1])
                            elif btn == 3:
                                if editor.terrain.apply_brush(
                                    hit[0],
                                    hit[1],
                                    mode="erase_water",
                                    radius_tiles=editor.terrain_brush_radius,
                                ):
                                    editor._sync_entities_to_terrain()
                                    editor.is_dirty = True
                        else:
                            if btn == 1:
                                if editor_ui.erase_mode:
                                    editor.remove_nearest_entity(hit[0], hit[1], max_radius=2.0)
                                else:
                                    editor.place_entity_at(hit[0], hit[1])
                            elif btn == 3:
                                editor.remove_nearest_entity(hit[0], hit[1], max_radius=2.0)

            render_scene(
                camera,
                editor.entities,
                width,
                height,
                projectiles=[],
                build_preview=editor_preview,
                terrain=editor.terrain,
                terrain_brush_preview=terrain_brush_preview,
            )

            editor_ui.render(width, height, editor)
            pygame.display.set_caption(
                f"Map Editor | Alat: {editor.tool} | Slot: {editor.slot_id} (Tim: {editor.team}) | "
                f"{editor.map_path.name} | {editor.status_message}"
            )
            pygame.display.flip()
            continue

        # --- SINGLE PLAYER ("playing") ---
        if pause_menu.is_open:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    break
                if event.type == pygame.VIDEORESIZE and not is_fullscreen:
                    width, height = event.w, event.h
                    windowed_size = (width, height)
                    init_context()

                if event.type == pygame.KEYDOWN and (
                    event.key == pygame.K_F11 or (event.key == pygame.K_RETURN and (event.mod & pygame.KMOD_ALT))
                ):
                    toggle_fullscreen()
                    continue

                outcome = pause_menu.handle_event(event)
                if outcome == "restart_game":
                    entities, projectiles, terrain = _reset_singleplayer_world(current_map)
                    _bind_world_systems(terrain, builder, input_handler)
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

            render_scene(camera, entities, width, height, projectiles=projectiles, terrain=terrain)
            selected_entity = _find_selected_entity(entities)
            hud.draw(width, height, selected_entity, pending_build_type=builder.pending_build_type)
            top_header.render(width, height)
            pause_menu.render(width, height)
            pygame.display.flip()
            continue

        if _consume_header_menu_click(top_header):
            pause_menu.open()
            render_scene(camera, entities, width, height, projectiles=projectiles, terrain=terrain)
            selected_entity = _find_selected_entity(entities)
            hud.draw(width, height, selected_entity, pending_build_type=builder.pending_build_type)
            top_header.render(width, height)
            pause_menu.render(width, height)
            pygame.display.flip()
            continue

        for ev in pygame.event.get(pygame.KEYDOWN):
            if ev.key == pygame.K_F11 or (ev.key == pygame.K_RETURN and (ev.mod & pygame.KMOD_ALT)):
                toggle_fullscreen()
            else:
                pygame.event.post(ev)

        running = input_handler.handle_events(entities, width, height)
        if not running:
            break

        keys = pygame.key.get_pressed()
        camera.update(keys, dt, width, height, enable_edge_pan=True)

        t0 = time.perf_counter()
        for entity in list(entities):
            if isinstance(entity, Building):
                spawned = entity.update(dt, all_entities=entities)
                if spawned is not None and hasattr(spawned, "update") and hasattr(spawned, "active"):
                    projectiles.append(spawned)
            else:
                entity.update(dt, all_entities=entities)

        resolve_collisions(entities)

        if projectiles:
            next_projectiles = []
            for proj in projectiles:
                if hasattr(proj, "update"):
                    proj.update(dt)
                if getattr(proj, "active", False):
                    next_projectiles.append(proj)
            projectiles = next_projectiles

        if any(getattr(e, "is_finished", False) for e in entities):
            entities[:] = [e for e in entities if not getattr(e, "is_finished", False)]
        sim_ms = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        render_scene(camera, entities, width, height, projectiles=projectiles, terrain=terrain)
        input_handler.process_world_clicks(entities, height, terrain=terrain)
        selected_entity = _find_selected_entity(entities)
        mx, my = pygame.mouse.get_pos()
        builder.draw_preview(
            mx,
            my,
            width,
            height,
            hud,
            entities=entities,
            selected_entity=selected_entity,
            terrain=terrain,
        )
        render_ms = (time.perf_counter() - t1) * 1000.0

        t2 = time.perf_counter()
        hud.draw(width, height, selected_entity, pending_build_type=builder.pending_build_type)
        top_header.render(width, height)

        pygame.display.flip()
        ui_flip_ms = (time.perf_counter() - t2) * 1000.0

        now = time.monotonic()
        if max(sim_ms, render_ms, ui_flip_ms) > 25.0 and (now - last_lag_log) > 0.5:
            last_lag_log = now
            print(
                f"[LAG | FPS={clock.get_fps():.1f}] "
                f"sim={sim_ms:.1f}ms, render={render_ms:.1f}ms, ui+flip={ui_flip_ms:.1f}ms"
            )

    terrain.dispose()
    editor.terrain.dispose()
    editor_ui.dispose()
    pause_menu.dispose()
    top_header.dispose()
    start_menu.dispose()
    pygame.quit()


if __name__ == "__main__":
    main()