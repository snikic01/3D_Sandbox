import math
import numpy as np


class Entity:
    """
    Osnovni objekat u svijetu.
    Svi entiteti (heroj, creep, građevina, prepreka) imaju ista osnovna polja
    da bi renderer i logika kretanja mogli da ih obrađuju na jednom mjestu.
    """

    def __init__(
        self,
        name="Entity",
        kind="object",
        pos=(0.0, 0.5, 0.0),
        size=(1.0, 1.0, 1.0),
        color=(0.6, 0.6, 0.6),
        move_speed=0.0,
        selectable=False,
        can_build=False,
    ):
        self.name = name
        self.kind = kind
        self.pos = np.array(pos, dtype=np.float32)
        self.size = np.array(size, dtype=np.float32)
        self.color = color
        self.move_speed = move_speed

        self.selectable = selectable
        self.can_build = can_build
        self.selected = False
        self.target_pos = None

    def set_move_target(self, x, z):
        """Postavlja cilj kretanja na podlozi ako entitet može da se kreće."""
        if self.move_speed <= 0.0:
            return
        self.target_pos = np.array([x, self.pos[1], z], dtype=np.float32)

    def update(self, dt):
        """Pomjera entitet ka target_pos ako je zadat."""
        if self.target_pos is None or self.move_speed <= 0.0:
            return

        diff = self.target_pos - self.pos
        dist_xz = math.hypot(float(diff[0]), float(diff[2]))
        step = self.move_speed * dt

        if dist_xz <= step or dist_xz < 1e-4:
            self.pos[0] = self.target_pos[0]
            self.pos[2] = self.target_pos[2]
            self.target_pos = None
            return

        self.pos[0] += (diff[0] / dist_xz) * step
        self.pos[2] += (diff[2] / dist_xz) * step


class Hero(Entity):
    """Heroj — pokretni, selektabilni entitet koji kasnije može graditi objekte."""

    def __init__(self, name="Heroj", pos=(0.0, 0.5, 0.0)):
        super().__init__(
            name=name,
            kind="hero",
            pos=pos,
            size=(1.0, 1.0, 1.0),
            color=(0.95, 0.75, 0.15),
            move_speed=5.5,
            selectable=True,
            can_build=True,
        )


class Creep(Entity):
    """Creep — jednostavna jedinica sa kretanjem, ali bez gradnje."""

    def __init__(self, name="Creep", pos=(-2.0, 0.4, 2.0)):
        super().__init__(
            name=name,
            kind="creep",
            pos=pos,
            size=(0.8, 0.8, 0.8),
            color=(0.85, 0.25, 0.35),
            move_speed=3.5,
            selectable=True,
            can_build=False,
        )


class Building(Entity):
    """Građevina (npr. farma ili turret) — statičan entitet u svijetu."""

    def __init__(self, name="Građevina", building_type="farm", pos=(3.0, 1.0, -3.0), size=(2.0, 2.0, 2.0)):
        color = (0.90, 0.45, 0.25) if building_type == "turret" else (0.30, 0.80, 0.50)
        super().__init__(
            name=name,
            kind=building_type,
            pos=pos,
            size=size,
            color=color,
            move_speed=0.0,
            selectable=True,
            can_build=False,
        )


def create_initial_entities():
    """Vraća jedinstvenu listu svih početnih entiteta na sceni."""
    return [
        Hero(name="Heroj 1", pos=(0.0, 0.5, 0.0)),
        Creep(name="Creep 1", pos=(-2.0, 0.4, 2.0)),
        Building(name="Farma 1", building_type="farm", pos=(-3.0, 0.75, -2.0), size=(1.5, 1.5, 1.5)),
        Building(name="Turret 1", building_type="turret", pos=(3.0, 1.0, -3.0), size=(2.0, 2.0, 2.0)),
    ]