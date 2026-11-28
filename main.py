import pygame
from pygame.locals import DOUBLEBUF, MOUSEBUTTONDOWN, KEYDOWN, K_ESCAPE, MOUSEWHEEL, OPENGL, QUIT

from kamere.camera import Camera
from renderer.context import init_context
from renderer.scene_renderer import render_scene
from world.entities import create_initial_entities
from core.picking import pick_entity_at_ground, screen_to_ground_xz

# Glavna ulazna tačka aplikacije: drži samo inicijalizaciju, petlju i koordinaciju modula.


def handle_mouse_click(button, mx, my, height, entities):
    """Obrađuje levi klik (selekcija) i desni klik (komanda kretanja) na podlozi."""
    ground_hit = screen_to_ground_xz(mx, my, height)
    if ground_hit is None:
        return

    hit_x, hit_z = ground_hit

    # Levi klik: selektuj entitet ispod kursora ili poništi selekciju na praznom prostoru
    if button == 1:
        clicked_entity = pick_entity_at_ground(entities, hit_x, hit_z)
        for entity in entities:
            entity.selected = entity is clicked_entity

    # Desni klik: pošalji selektovane pokretne entitete (npr. heroja) na kliknutu tačku
    elif button == 3:
        for entity in entities:
            if entity.selected and entity.move_speed > 0.0:
                entity.set_move_target(hit_x, hit_z)


def main():
    # Inicijalizacija Pygame prozora sa OpenGL i double-buffering podrškom
    pygame.init()
    width, height = 960, 640
    pygame.display.set_mode((width, height), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("Moj 3D Engine - Sandbox")

    # Inicijalizacija grafičkog konteksta, kamere i početnih entiteta u svijetu
    init_context()
    camera = Camera()
    entities = create_initial_entities()

    clock = pygame.time.Clock()
    running = True
    pending_clicks = []

    while running:
        # Delta time (dt) u sekundama — osigurava ujednačenu brzinu nezavisno od FPS-a
        dt = clock.tick(60) / 1000.0

        # 1. Obrada sistemskih događaja (zatvaranje prozora, ESC, točkić, klik mišem)
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN and event.key == K_ESCAPE:
                running = False
            elif event.type == MOUSEWHEEL:
                camera.handle_scroll(event.y)
            elif event.type == MOUSEBUTTONDOWN and event.button in (1, 3):
                pending_clicks.append((event.button, *event.pos))

        # 2. Ažuriranje stanja na osnovu trenutnog unosa i vremena dt
        keys = pygame.key.get_pressed()
        camera.update(keys, dt, width, height, enable_edge_pan=True)

        for entity in entities:
            entity.update(dt)

        # 3. Renderovanje 3D scene i zamjena prednjeg/zadnjeg bafera
        render_scene(camera, entities, width, height)

        for button, mx, my in pending_clicks:
            handle_mouse_click(button, mx, my, height, entities)
        pending_clicks.clear()

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()