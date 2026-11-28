import math
import numpy as np


class Projectile:
    """3D projektil/metak koji leti od izvora ka ciljnom entitetu i nanosi štetu pri udaru."""

    def __init__(
        self,
        start_pos,
        target,
        damage: float,
        speed: float = 16.0,
        size=(0.22, 0.22, 0.22),
        color=(1.0, 0.85, 0.2),
        owner=None,
    ):
        # Početna pozicija metka (npr. vrh kule), ciljni entitet i jačina napada
        self.pos = np.array(start_pos, dtype=np.float32)
        self.target = target
        self.damage = float(damage)
        self.speed = float(speed)
        self.size = np.array(size, dtype=np.float32)
        self.color = color
        self.owner = owner
        self.active = True

    def update(self, dt: float):
        """Pomjera metak ka trenutnoj poziciji mete i primjenjuje štetu pri pogotku."""
        if not self.active:
            return

        # Ako je meta u međuvremenu umrla ili nestala, deaktiviraj metak
        if self.target is None or not getattr(self.target, "is_alive", False) or getattr(self.target, "is_dying", False):
            self.active = False
            return

        # Ciljamo centar mete po X, Y i Z osi
        dx = float(self.target.pos[0] - self.pos[0])
        dy = float(self.target.pos[1] - self.pos[1])
        dz = float(self.target.pos[2] - self.pos[2])
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        step = self.speed * dt

        # Pogodak kada metak stigne do mete
        if dist <= step or dist < 0.2:
            if hasattr(self.target, "take_damage"):
                self.target.take_damage(self.damage)
            self.active = False
            return

        # Normalizovani 3D pomjeraj ka meti
        self.pos[0] += (dx / dist) * step
        self.pos[1] += (dy / dist) * step
        self.pos[2] += (dz / dist) * step