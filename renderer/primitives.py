import math

import math

from OpenGL.GL import (
    GL_BLEND,
    GL_LINE_LOOP,
    GL_LINES,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_QUADS,
    GL_SRC_ALPHA,
    glBegin,
    glBlendFunc,
    glColor3f,
    glColor4f,
    glDepthMask,
    glDisable,
    glEnable,
    glEnd,
    glVertex3f,
    glVertex3fv,
)
# Niskonivojske funkcije za iscrtavanje osnovnih 3D oblika pomoću PyOpenGL-a.

def draw_ghost_building(x, z, size=(1.5, 1.5, 1.5), color=(0.30, 0.80, 0.50), alpha=0.45):
    """Crta providni 3D prikaz zgrade na podlozi (y = 0) ispod kursora."""
    sx, sy, sz = size
    cx, cy, cz = x, sy * 0.5, z
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5

    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(False)

    glBegin(GL_QUADS)
    glColor4f(color[0], color[1], color[2], alpha)

    # Prednja (+Z) i zadnja (-Z) strana
    glVertex3f(cx - hx, cy - hy, cz + hz)
    glVertex3f(cx + hx, cy - hy, cz + hz)
    glVertex3f(cx + hx, cy + hy, cz + hz)
    glVertex3f(cx - hx, cy + hy, cz + hz)

    glVertex3f(cx + hx, cy - hy, cz - hz)
    glVertex3f(cx - hx, cy - hy, cz - hz)
    glVertex3f(cx - hx, cy + hy, cz - hz)
    glVertex3f(cx + hx, cy + hy, cz - hz)

    # Leva (-X) i desna (+X) strana
    glVertex3f(cx - hx, cy - hy, cz - hz)
    glVertex3f(cx - hx, cy - hy, cz + hz)
    glVertex3f(cx - hx, cy + hy, cz + hz)
    glVertex3f(cx - hx, cy + hy, cz - hz)

    glVertex3f(cx + hx, cy - hy, cz + hz)
    glVertex3f(cx + hx, cy - hy, cz - hz)
    glVertex3f(cx + hx, cy + hy, cz - hz)
    glVertex3f(cx + hx, cy + hy, cz + hz)

    # Gornja (+Y) strana
    glVertex3f(cx - hx, cy + hy, cz + hz)
    glVertex3f(cx + hx, cy + hy, cz + hz)
    glVertex3f(cx + hx, cy + hy, cz - hz)
    glVertex3f(cx - hx, cy + hy, cz - hz)
    glEnd()

    glDepthMask(True)
    glDisable(GL_BLEND)

    # Kontura na podlozi da lakše proceniš tačnu poziciju
    draw_selection_ring(x, z, radius=max(sx, sz) * 0.65, y=0.03, color=color)

def draw_selection_ring(center_x, center_z, radius=1.0, y=0.02, segments=32, color=(0.2, 0.95, 0.4)):
    """Crta prsten na podlozi oko selektovanog entiteta."""
    glBegin(GL_LINE_LOOP)
    glColor3f(*color)
    for i in range(segments):
        angle = (2.0 * math.pi * i) / segments
        x = center_x + math.cos(angle) * radius
        z = center_z + math.sin(angle) * radius
        glVertex3f(x, y, z)
    glEnd()

def draw_grid(size=20, step=1.0):
    """Crta referentnu mrežu na podlozi (ravan Y = 0) radi lakše orijentacije u 3D prostoru."""
    glBegin(GL_LINES)
    glColor3f(0.3, 0.3, 0.35)
    for i in range(-size, size + 1):
        coord = i * step
        # Linije paralelne sa X osom
        glVertex3f(-size * step, 0.0, coord)
        glVertex3f(size * step, 0.0, coord)
        # Linije paralelne sa Z osom
        glVertex3f(coord, 0.0, -size * step)
        glVertex3f(coord, 0.0, size * step)
    glEnd()


def draw_cube(center=(0.0, 0.0, 0.0), size=(1.0, 1.0, 1.0), color=(0.2, 0.6, 0.9)):
    """Crta osno poravnat kvadar/kocku zadanog centra, dimenzija i RGB boje."""
    cx, cy, cz = center
    # Polovina dimenzija po svakoj osi za izračunavanje min/max koordinata temena
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2

    # 8 temena kvadra u 3D prostoru
    vertices = [
        (cx - sx, cy - sy, cz - sz),
        (cx + sx, cy - sy, cz - sz),
        (cx + sx, cy + sy, cz - sz),
        (cx - sx, cy + sy, cz - sz),
        (cx - sx, cy - sy, cz + sz),
        (cx + sx, cy - sy, cz + sz),
        (cx + sx, cy + sy, cz + sz),
        (cx - sx, cy + sy, cz + sz),
    ]

    # 6 stranica definisanih indeksima temena (svaka stranica ima 4 temena)
    faces = [
        (0, 1, 2, 3),
        (4, 5, 6, 7),
        (0, 4, 7, 3),
        (1, 5, 6, 2),
        (3, 2, 6, 7),
        (0, 1, 5, 4),
    ]

    glBegin(GL_QUADS)
    glColor3f(*color)
    for face in faces:
        for idx in face:
            glVertex3fv(vertices[idx])
    glEnd()
    