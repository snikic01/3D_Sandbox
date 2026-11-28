import math
import numpy as np
from world.stats import StatsMixin


class Entity(StatsMixin):
    """Osnovni objekat u svijetu sa zajedničkim poljima za renderer, kretanje i životni ciklus."""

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
        team="player",
        max_hp=100.0,
        armor=0.0,
        death_duration=1.2,
    ):
        # Osnovni identitet, 3D transformacija i vizuelne karakteristike
        self.name = name
        self.kind = kind
        self.pos = np.array(pos, dtype=np.float32)
        self.size = np.array(size, dtype=np.float32)
        self.color = color
        self.move_speed = float(move_speed)
        self.team = team

        # Selekcija, gradnja i ciljevi kretanja (target_pos = trenutni cilj, manual_target_pos = ručna komanda)
        self.selectable = selectable
        self.can_build = can_build
        self.selected = False
        self.target_pos = None
        self.manual_target_pos = None

        # Stanje animacije umiranja i nestajanja nakon pada HP-a na 0
        self.is_dying = False
        self.death_timer = 0.0
        self.death_duration = float(death_duration)
        self.visible = True

        # Inicijalizacija HP-a i armora preko StatsMixin-a
        self.init_stats(max_hp=max_hp, armor=armor)

    @property
    def is_selectable(self) -> bool:
        """Entitet može biti selektovan samo dok je živ, nije u fazi nestajanja i vidljiv je."""
        return self.selectable and self.is_alive and not self.is_dying and self.visible

    @property
    def is_finished(self) -> bool:
        """Označava da je animacija nestajanja završena i da se entitet može ukloniti iz svijeta."""
        return (not self.is_alive) and (not self.visible)

    def start_dying(self):
        """Pokreće fazu umiranja: uklanja selekciju i zaustavlja dalje kretanje."""
        if self.is_dying:
            return
        self.is_dying = True
        self.death_timer = 0.0
        self.selected = False
        self.target_pos = None
        self.manual_target_pos = None

    def update_dying(self, dt: float):
        """Postepeno spušta entitet u podlogu i smanjuje ga dok potpuno ne nestane."""
        if not self.visible:
            return

        self.death_timer += dt
        progress = min(1.0, self.death_timer / max(0.01, self.death_duration))

        # Lagano tonjenje i smanjivanje dimenzija tokom faze nestajanja
        self.pos[1] -= 0.8 * dt
        shrink = max(0.0, 1.0 - 1.2 * dt)
        self.size[0] = max(0.02, self.size[0] * shrink)
        self.size[1] = max(0.02, self.size[1] * shrink)
        self.size[2] = max(0.02, self.size[2] * shrink)

        if progress >= 1.0:
            self.visible = False

    def set_move_target(self, x, z):
        """Postavlja ručnu ciljnu (x, z) tačku kretanja koja ima prioritet nad auto-combat AI-jem."""
        if not self.is_alive or self.is_dying or self.move_speed <= 0.0:
            return
        goal = np.array([float(x), float(self.pos[1]), float(z)], dtype=np.float32)
        self.target_pos = goal
        self.manual_target_pos = goal.copy()

    def update(self, dt, all_entities=None):
        """Ažurira nestajanje ako je objekat mrtav, inače pomjera entitet ka trenutnom cilju."""
        if not self.is_alive:
            self.start_dying()
            self.update_dying(dt)
            return

        if self.target_pos is None or self.move_speed <= 0.0:
            return

        # Računanje vektora i rastojanja do cilja u XZ ravni
        dx = float(self.target_pos[0] - self.pos[0])
        dz = float(self.target_pos[2] - self.pos[2])
        dist = math.hypot(dx, dz)
        step = self.move_speed * dt

        # Dolazak na cilj: postavi tačnu poziciju i očisti aktivne ciljeve kretanja
        if dist <= step or dist < 1e-4:
            self.pos[0] = self.target_pos[0]
            self.pos[2] = self.target_pos[2]
            self.target_pos = None
            self.manual_target_pos = None
            return

        # Normalizovani korak ka cilju
        self.pos[0] += (dx / dist) * step
        self.pos[2] += (dz / dist) * step