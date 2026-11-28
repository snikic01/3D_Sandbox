import pygame
from pygame.locals import DOUBLEBUF, KEYDOWN, K_ESCAPE, MOUSEWHEEL, OPENGL, QUIT

from kamere.camera import Camera
from renderer.context import init_context
from renderer.scene_renderer import render_scene
from world.entities import create_initial_entities

# Glavna ulazna tačka aplikacije: drži samo inicijalizaciju, petlju i koordinaciju modula.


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

    while running:
        # Delta time (dt) u sekundama — osigurava ujednačenu brzinu nezavisno od FPS-a
        dt = clock.tick(60) / 1000.0

        # 1. Obrada sistemskih događaja (zatvaranje prozora, ESC, točkić miša)
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN and event.key == K_ESCAPE:
                running = False
            elif event.type == MOUSEWHEEL:
                camera.handle_scroll(event.y)

        # 2. Ažuriranje stanja na osnovu trenutnog unosa i vremena dt
        keys = pygame.key.get_pressed()
        camera.update(keys, dt, width, height, enable_edge_pan=True)

        for entity in entities:
            entity.update(dt)

        # 3. Renderovanje 3D scene i zamjena prednjeg/zadnjeg bafera
        render_scene(camera, entities, width, height)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()