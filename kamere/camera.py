import math
import numpy as np
import pygame
from OpenGL.GL import GL_MODELVIEW, GL_PROJECTION, glLoadIdentity, glMatrixMode
from OpenGL.GLU import gluLookAt, gluPerspective


class Camera:
    """
    RTS / top-down kamera.
    Podržava:
      - pomjeranje kamere kada se miš približi ivicama/ćoškovima ekrana (edge panning),
      - zumiranje točkićem miša (scroll wheel) uz ograničenja,
      - opciono pomjeranje preko WASD / strelica i reset/centriranje.
    """

    def __init__(
        self,
        pos=(0.0, 9.0, 9.0),
        yaw=0.0,
        pitch=0.75,          # Ugao spuštanja pogleda nadole (u radijanima)
        pan_speed=12.0,      # Brzina pomjeranja po mapi (jedinica/s)
        zoom_speed=1.2,      # Jačina zuma po jednom "kliku" točkića
        min_height=3.0,      # Najbliže podlozi (da ne prođe kroz grid Y=0)
        max_height=25.0,     # Najdalje od podloge
        edge_margin=24,      # Koliko piksela od ivice/ćoška aktivira pomjeranje
    ):
        self.pos = np.array(pos, dtype=np.float32)
        self.yaw = yaw
        self.pitch = pitch
        self.pan_speed = pan_speed
        self.zoom_speed = zoom_speed
        self.min_height = min_height
        self.max_height = max_height
        self.edge_margin = edge_margin

    def get_forward_3d(self):
        """Vraća jedinični 3D vektor pravca gledanja (uključujući nagib nadole)."""
        cos_pitch = math.cos(self.pitch)
        dx = math.sin(self.yaw) * cos_pitch
        dy = -math.sin(self.pitch)
        dz = -math.cos(self.yaw) * cos_pitch
        vec = np.array([dx, dy, dz], dtype=np.float32)
        return vec / np.linalg.norm(vec)

    def get_ground_axes(self):
        """
        Vraća 'naprijed' i 'desno' vektore projektovane na horizontalnu (XZ) ravan,
        da pomjeranje mišem po ekranu uvijek prati ekran nezavisno od nagiba kamere.
        """
        forward_xz = np.array([math.sin(self.yaw), 0.0, -math.cos(self.yaw)], dtype=np.float32)
        right_xz = np.array([math.cos(self.yaw), 0.0, math.sin(self.yaw)], dtype=np.float32)
        return forward_xz, right_xz

    def handle_scroll(self, wheel_y):
        """
        Reaguje na točkić miša:
          - wheel_y > 0 -> scroll gore -> zumira unutra (bliže sceni)
          - wheel_y < 0 -> scroll dole -> zumira napolje (dalje od scene)
        """
        if wheel_y == 0:
            return

        forward = self.get_forward_3d()
        step = wheel_y * self.zoom_speed
        new_pos = self.pos + forward * step

        # Ograniči visinu kamere da ostane između min_height i max_height
        if self.min_height <= new_pos[1] <= self.max_height:
            self.pos = new_pos

    def update(self, keys, dt, width, height, enable_edge_pan=True):
        """
        Ažurira poziciju kamere na osnovu položaja miša (ivice/ćoškovi)
        i opciono tastera.
        """
        forward_xz, right_xz = self.get_ground_axes()
        move_dir = np.zeros(3, dtype=np.float32)

        # 1. Edge panning: provjera da li je miš blizu ivice ili ćoška prozora
        if enable_edge_pan and pygame.mouse.get_focused():
            mx, my = pygame.mouse.get_pos()

            if mx <= self.edge_margin:
                move_dir -= right_xz
            elif mx >= width - self.edge_margin:
                move_dir += right_xz

            # U Pygame koordinatama y=0 je vrh ekrana, y=height je dno
            if my <= self.edge_margin:
                move_dir += forward_xz
            elif my >= height - self.edge_margin:
                move_dir -= forward_xz

        # 2. Opciona kontrola tastaturom (korisno ako testiraš bez guranja miša u ćošak)
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move_dir -= right_xz
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move_dir += right_xz
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move_dir += forward_xz
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move_dir -= forward_xz

        # Normalizuj vektor kretanja da dijagonalno pomjeranje (u ćošku) ne bude brže
        norm = np.linalg.norm(move_dir)
        if norm > 0.0:
            move_dir = move_dir / norm
            self.pos += move_dir * self.pan_speed * dt

    def apply_view(self, width, height):
        """Postavlja perspektivnu kameru i pogled ka tački ispred kamere."""
        forward = self.get_forward_3d()
        target = self.pos + forward

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(60.0, width / height, 0.1, 150.0)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        gluLookAt(
            self.pos[0], self.pos[1], self.pos[2],
            target[0], target[1], target[2],
            0.0, 1.0, 0.0
        )