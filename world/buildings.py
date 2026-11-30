import math
from world.entities import Entity
from world.factions import are_entities_hostile
from world.projectiles import Projectile


def _default_wall_size(orientation: str) -> tuple[float, float, float]:
    orient = (orientation or "horizontal").strip().lower()
    if orient in ("vertical", "vert", "v", "z"):
        return (0.75, 1.45, 3.4)
    return (3.4, 1.45, 0.75)


class Building(Entity):
    """Građevina (farma, turret ili zid/kapija) sa HP-om, armorom, prihodom ili automatskim napadom."""

    def __init__(
        self,
        name="Građevina",
        building_type="farm",
        pos=(3.0, 0.725, -3.0),
        size=None,
        color=None,
        team="player",
        max_hp=None,
        armor=None,
        orientation="horizontal",
        is_gate=False,
        is_open=False,
    ):
        self.building_type = building_type

        orient_norm = "vertical" if (orientation or "").strip().lower() in ("vertical", "vert", "v", "z") else "horizontal"
        self.orientation = orient_norm
        self.is_gate = bool(is_gate)
        self.is_open = bool(is_open) if self.is_gate else False
        self._gate_open_progress = 1.0 if self.is_open else 0.0

        if size is None:
            if building_type == "wall":
                size = _default_wall_size(self.orientation)
            else:
                size = (2.0, 2.0, 2.0)

        if color is None:
            if building_type == "turret":
                color = (0.88, 0.44, 0.24)
            elif building_type == "wall":
                color = (0.46, 0.50, 0.56) if not self.is_gate else (0.54, 0.44, 0.30)
            else:
                color = (0.30, 0.80, 0.50)

        if building_type == "turret":
            hp_val = 600.0 if max_hp is None else max_hp
            armor_val = 5.0 if armor is None else armor
            self.attack_range = 8.0
            self.attack_damage = 25.0
            self.attack_cooldown = 1.2
            self._attack_timer = 0.0
            self.aim_yaw = 0.0
            self.target = None
        elif building_type == "wall":
            base_wall_hp = 950.0 if self.is_gate else 550.0
            base_wall_armor = 6.0 if self.is_gate else 4.0
            hp_val = base_wall_hp if max_hp is None else max_hp
            armor_val = base_wall_armor if armor is None else armor
        else:
            hp_val = 400.0 if max_hp is None else max_hp
            armor_val = 2.0 if armor is None else armor
            self.income_amount = 10
            self.income_interval = 5.0
            self._income_timer = 0.0

        super().__init__(
            name=name,
            kind=building_type,
            pos=pos,
            size=size,
            color=color,
            move_speed=0.0,
            selectable=True,
            can_build=False,
            team=team,
            max_hp=hp_val,
            armor=armor_val,
        )

    @property
    def is_passable(self) -> bool:
        """Kapija propušta jedinice samo kada je upgrade-ovana i otvorena."""
        return self.building_type == "wall" and self.is_gate and self.is_open

    def set_orientation(self, orientation: str, adjust_size: bool = True):
        orient_norm = "vertical" if (orientation or "").strip().lower() in ("vertical", "vert", "v", "z") else "horizontal"
        self.orientation = orient_norm
        if adjust_size and self.building_type == "wall":
            sx, sy, sz = float(self.size[0]), float(self.size[1]), float(self.size[2])
            if orient_norm == "horizontal" and sx < sz:
                self.size = (sz, sy, sx)
            elif orient_norm == "vertical" and sz < sx:
                self.size = (sz, sy, sx)

    def upgrade_to_gate(self, bonus_hp: float = 400.0, bonus_armor: float = 2.0) -> bool:
        """Pretvara zid u kapiju sa dva vrata koja mogu da se otvaraju i zatvaraju."""
        if self.building_type != "wall" or self.is_gate:
            return False
        self.is_gate = True
        self.is_open = False
        self._gate_open_progress = 0.0
        self.max_hp = float(self.max_hp) + float(bonus_hp)
        self.hp = min(self.max_hp, float(self.hp) + float(bonus_hp))
        self.armor = float(self.armor) + float(bonus_armor)
        if self.name.startswith("Zid") or self.name == "Građevina":
            self.name = self.name.replace("Zid", "Kapija", 1) if self.name.startswith("Zid") else "Kapija"
        self.color = (0.54, 0.44, 0.30)
        return True

    def set_gate_open(self, open_state: bool) -> bool:
        if self.building_type != "wall" or not self.is_gate:
            return False
        self.is_open = bool(open_state)
        return True

    def toggle_gate(self) -> bool:
        """Menja stanje otvoreno/zatvoreno ako je zid upgrade-ovan u kapiju."""
        if self.building_type != "wall" or not self.is_gate:
            return False
        self.is_open = not self.is_open
        return self.is_open

    def update(self, dt, all_entities=None):
        """Ažurira zgradu: pokreće nestajanje ako je uništena, generiše prihod, ispaljuje metak ili animira kapiju."""
        if not self.is_alive:
            self.start_dying()
            self.update_dying(dt)
            return None

        if self.building_type == "farm":
            self._income_timer += dt
            if self._income_timer >= self.income_interval:
                self._income_timer -= self.income_interval
                return {"type": "income", "amount": self.income_amount, "team": self.team}

        elif self.building_type == "turret":
            self._attack_timer = max(0.0, self._attack_timer - dt)
            self.target = None
            if all_entities:
                return self._update_turret_combat(dt, all_entities)

        elif self.building_type == "wall":
            target_prog = 1.0 if (self.is_gate and self.is_open) else 0.0
            anim_speed = 3.2
            if self._gate_open_progress < target_prog:
                self._gate_open_progress = min(target_prog, self._gate_open_progress + anim_speed * dt)
            elif self._gate_open_progress > target_prog:
                self._gate_open_progress = max(target_prog, self._gate_open_progress - anim_speed * dt)

        return None

    def _update_turret_combat(self, dt, all_entities):
        """Pronalazi najbližeg živog neprijatelja u dometu i ispaljuje projektil kada istekne cooldown."""
        nearest_enemy = None
        nearest_dist = self.attack_range

        for other in all_entities:
            if other is self or not getattr(other, "is_alive", True) or getattr(other, "is_dying", False):
                continue
            if not are_entities_hostile(self, other):
                continue

            dist = math.hypot(float(other.pos[0] - self.pos[0]), float(other.pos[2] - self.pos[2]))
            if dist <= nearest_dist:
                nearest_dist = dist
                nearest_enemy = other

        self.target = nearest_enemy
        if nearest_enemy is None:
            return None

        dx = float(nearest_enemy.pos[0] - self.pos[0])
        dz = float(nearest_enemy.pos[2] - self.pos[2])
        self.aim_yaw = math.atan2(dx, dz)

        if self._attack_timer <= 0.0:
            self._attack_timer = self.attack_cooldown
            muzzle_pos = (
                float(self.pos[0]),
                float(self.pos[1] + self.size[1] * 0.45),
                float(self.pos[2]),
            )
            return Projectile(
                start_pos=muzzle_pos,
                target=nearest_enemy,
                damage=self.attack_damage,
                speed=18.0,
                size=(0.24, 0.24, 0.24),
                color=(1.0, 0.88, 0.25),
                owner=self,
            )

        return None