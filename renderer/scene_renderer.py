from renderer.context import clear_frame
from renderer.primitives import draw_cube, draw_grid

# Orkestrator iscrtavanja: spaja čisti frame, kameru, podlogu i objekte iz svijeta.


def render_scene(camera, objects, width, height):
    """Iscrtava kompletan 3D frame za zadatu kameru, listu objekata i dimenzije prozora."""
    # 1. Očisti prethodni frame i dubinski bafer
    clear_frame()
    # 2. Primijeni kameru (projekcija i pogled)
    camera.apply_view(width, height)
    # 3. Nacrtaj referentnu mrežu podloge
    draw_grid(size=20, step=1.0)

    # 4. Nacrtaj sve objekte iz svijeta
    for obj in objects:
        draw_cube(
            center=obj["center"],
            size=obj["size"],
            color=obj["color"],
        )