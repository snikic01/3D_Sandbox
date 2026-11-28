import math
import numpy as np
import pygame
from OpenGL.GL import GL_MODELVIEW, GL_PROJECTION, glLoadIdentity, glMatrixMode
from OpenGL.GLU import gluLookAt, gluPerspective


class Camera:
    """
    Predstavlja 3D kameru u prostoru.
    Ovdje se čuva položaj i rotacija kamere, računa pravac kretanja
    i postavljaju projekciona i view matrica za OpenGL.
    """

    def __init__(self, pos=(0.0, 2.0, 8.0), yaw=0.0, move_speed=6.0, turn_speed=2.0):
        # Pozicija kamere u 3D prostoru (x, y, z) kao float32 vektor
        self.pos = np.array(pos, dtype=np.float32)
        # Horizontalni ugao gledanja (yaw) u radijanima; 0 gleda ka negativnoj Z osi
        self.yaw = yaw
        # Brzina kretanja (jedinica po sekundi) i brzina okretanja (radijana po sekundi)
        self.move_speed = move_speed
        self.turn_speed = turn_speed

    def get_vectors(self):
        """Vraća jedinične vektore 'naprijed' i 'desno' u horizontalnoj (XZ) ravni."""
        forward = np.array([math.sin(self.yaw), 0.0, -math.cos(self.yaw)], dtype=np.float32)
        right = np.array([math.cos(self.yaw), 0.0, math.sin(self.yaw)], dtype=np.float32)
        return forward, right

    def update(self, keys, dt):
        """Ažurira rotaciju i poziciju kamere na osnovu pritisnutih tastera i proteklog vremena dt."""
        # Okretanje lijevo/desno strelicama
        if keys[pygame.K_LEFT]:
            self.yaw += self.turn_speed * dt
        if keys[pygame.K_RIGHT]:
            self.yaw -= self.turn_speed * dt

        forward, right = self.get_vectors()

        # Kretanje naprijed/nazad i bočno (W/A/S/D)
        if keys[pygame.K_w]:
            self.pos += forward * self.move_speed * dt
        if keys[pygame.K_s]:
            self.pos -= forward * self.move_speed * dt
        if keys[pygame.K_d]:
            self.pos += right * self.move_speed * dt
        if keys[pygame.K_a]:
            self.pos -= right * self.move_speed * dt

        # Vertikalno pomjeranje po Y osi (Space = gore, Left Shift = dolje)
        if keys[pygame.K_SPACE]:
            self.pos[1] += self.move_speed * dt
        if keys[pygame.K_LSHIFT]:
            self.pos[1] -= self.move_speed * dt

    def apply_view(self, width, height):
        """Postavlja perspektivnu projekciju i položaj/cilj kamere u OpenGL matricama."""
        forward, _ = self.get_vectors()
        # Tačka u koju kamera gleda nalazi se ispred trenutne pozicije
        target = self.pos + forward

        # Projekciona matrica: definiše vidno polje (FOV), odnos stranica i blisku/daleku ravan
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(60.0, width / height, 0.1, 100.0)

        # ModelView matrica: smješta kameru u svijet (od 'pos' ka 'target', sa 'up' = +Y)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        gluLookAt(
            self.pos[0], self.pos[1], self.pos[2],
            target[0], target[1], target[2],
            0.0, 1.0, 0.0
        )