import math
from world.entities import Entity


class Building(Entity):
    """Građevina (farma ili turret) sa HP-om, armorom i specifičnom logikom."""

    def __init__(
        self,
        name="Građevina",
        building_type="farm",
        pos=(3.0, 1.0, -3.0),
        size=(2.0, 2.0, 2.0),
        color=None,
        team="player",
        max_hp=None,
        armor=None,
    ):
        if color is None:
            color = (0.90, 0.45, 0.25) if building_type == "turret" else (0.30, 0.80, 0.50)

        if building_type == "turret":
            hp_val = 600.0 if max_hp is None else max_hp
            armor_val = 5.0 if armor is None else armor
            self.attack_range = 8.0
            self.attack_damage = 25.0
            self.attack_cooldown = 1.2
            self._attack_timer = 0.0
            self.aim_yaw = 0.0
            self.target = None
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

    def update(self, dt, all_entities=None):
        if not self.is_alive:
            return None

        if self.kind == "farm":
            self._income_timer += dt
            if self._income_timer >= self.income_interval:
                self._income_timer -= self.income_interval
                return {"type": "income", "amount": self.income_amount, "team": self.team}

        elif self.kind == "turret":
            self._attack_timer = max(0.0, self._attack_timer - dt)
            self.target = None
            if all_entities:
                self._update_turret_combat(dt, all_entities)

        return None

    def _update_turret_combat(self, dt, all_entities):
        nearest_enemy = None
        nearest_dist = self.attack_range

        for other in all_entities:
            if other is self or not getattr(other, "is_alive", True):
                continue
            other_team = getattr(other, "team", None)
            if other_team is None or other_team == self.team:
                continue

            dist = math.hypot(float(other.pos[0] - self.pos[0]), float(other.pos[2] - self.pos[2]))
            if dist <= nearest_dist:
                nearest_dist = dist
                nearest_enemy = other

        self.target = nearest_enemy
        if nearest_enemy is None:
            return

        dx = float(nearest_enemy.pos[0] - self.pos[0])
        dz = float(nearest_enemy.pos[2] - self.pos[2])
        self.aim_yaw = math.atan2(dx, dz)

        if self._attack_timer <= 0.0:
            self._attack_timer = self.attack_cooldown
            if hasattr(nearest_enemy, "take_damage"):
                nearest_enemy.take_damage(self.attack_damage)