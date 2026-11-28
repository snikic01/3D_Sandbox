from OpenGL.GL import (
    GL_COLOR_BUFFER_BIT,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    glClear,
    glClearColor,
    glEnable,
)

# Upravljanje osnovnim OpenGL kontekstom i stanjem bafera (bez geometrije i logike svijeta).


def init_context(bg_color=(0.08, 0.09, 0.12, 1.0)):
    """Inicijalizuje osnovna OpenGL stanja (uključuje depth test i postavlja boju pozadine)."""
    # Depth test obezbjeđuje da bliži objekti pravilno zaklanjaju dalje
    glEnable(GL_DEPTH_TEST)
    glClearColor(*bg_color)


def clear_frame():
    """Čisti bafer boja i dubinski bafer na početku svakog novog frame-a."""
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)