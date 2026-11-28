import math
import numpy as np
from world.stats import StatsMixin, compute_unit_derived_stats


class Entity(StatsMixin):
    """Osnovni objekat u svijetu sa zajedničkim poljima za renderer i kretanje."""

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
    ):
        self.name = name
        self.kind = kind
        self.pos = np.array(pos, dtype=np.float32)
        self.size = np.array(size, dtype=np.float32)
        self.color = color
        self.move_speed = float(move_speed)
        self.team = team

        self.selectable = selectable
        self.can_build = can_build
        self.selected = False
        self.target_pos = None
        self.init_stats(max_hp=max_hp, armor=armor)

    def set_move_target(self, x, z):
        if not self.is_alive or self.move_speed <= 0.0:
            return
        self.target_pos = np.array([float(x), float(self.pos[1]), float(z)], dtype=np.float32)

    def update(self, dt, all_entities=None):
        if not self.is_alive or self.target_pos is None or self.move_speed <= 0.0:
            return

        dx = float(self.target_pos[0] - self.pos[0])
        dz = float(self.target_pos[2] - self.pos[2])
        dist = math.hypot(dx, dz)
        step = self.move_speed * dt

        if dist <= step or dist < 1e-4:
            self.pos[0] = self.target_pos[0]
            self.pos[2] = self.target_pos[2]
            self.target_pos = None
            return

        self.pos[0] += (dx / dist) * step
        self.pos[2] += (dz / dist) * step


class Unit(Entity):
    """Jedinica sa WC3 atributima (STR, AGI, INT)."""

    def __init__(
        self,
        name="Unit",
        kind="unit",
        pos=(0.0, 0.5, 0.0),
        size=(1.0, 1.0, 1.0),
        color=(0.8, 0.8, 0.8),
        move_speed=4.0,
        selectable=True,
        can_build=False,
        team="player",
        strength=15,
        agility=15,
        intelligence=15,
        primary_attr="str",
        base_hp=150.0,
        base_damage=15.0,
        base_armor=0.0,
    ):
        self.strength = int(strength)
        self.agility = int(agility)
        self.intelligence = int(intelligence)
        self.primary_attr = primary_attr
        self.base_hp = float(base_hp)
        self.base_damage = float(base_damage)
        self.base_armor = float(base_armor)

        stats = compute_unit_derived_stats(
            self.strength, self.agility, self.intelligence,
            self.primary_attr, self.base_hp, self.base_damage, self.base_armor
        )
        super().__init__(
            name=name, kind=kind, pos=pos, size=size, color=color,
            move_speed=move_speed, selectable=selectable, can_build=can_build,
            team=team, max_hp=stats["max_hp"], armor=stats["armor"],
        )
        self.recalculate_stats(full_restore=True)

    def recalculate_stats(self, full_restore: bool = False):
        prev_max_hp = getattr(self, "max_hp", self.base_hp)
        stats = compute_unit_derived_stats(
            self.strength, self.agility, self.intelligence,
            self.primary_attr, self.base_hp, self.base_damage, self.base_armor
        )
        self.max_hp = stats["max_hp"]
        self.hp_regen = stats["hp_regen"]
        self.armor = stats["armor"]
        self.max_mana = stats["max_mana"]
        self.mana_regen = stats["mana_regen"]
        self.attack_damage = stats["attack_damage"]

        if full_restore or not hasattr(self, "hp"):
            self.hp = self.max_hp
            self.mana = self.max_mana
        else:
            ratio = (self.hp / prev_max_hp) if prev_max_hp > 0.0 else 1.0
            self.hp = min(self.max_hp, self.max_hp * ratio)
            self.mana = min(self.max_mana, self.mana)

    def update(self, dt, all_entities=None):
        if not self.is_alive:
            return
        self.hp = min(self.max_hp, self.hp + self.hp_regen * dt)
        self.mana = min(self.max_mana, self.mana + self.mana_regen * dt)
        super().update(dt, all_entities=all_entities)


class Hero(Unit):
    def __init__(self, name="Heroj", pos=(0.0, 0.5, 0.0), strength=22, agility=16, intelligence=16, primary_attr="str", team="player"):
        super().__init__(
            name=name, kind="hero", pos=pos, size=(1.0, 1.0, 1.0), color=(0.95, 0.75, 0.15),
            move_speed=5.5, selectable=True, can_build=True, team=team,
            strength=strength, agility=agility, intelligence=intelligence,
            primary_attr=primary_attr, base_hp=200.0, base_damage=22.0, base_armor=1.0,
        )


class Creep(Unit):
    def __init__(self, name="Creep", pos=(-2.0, 0.4, 2.0), strength=12, agility=10, intelligence=6, primary_attr="str", team="neutral"):
        super().__init__(
            name=name, kind="creep", pos=pos, size=(0.8, 0.8, 0.8), color=(0.85, 0.25, 0.35),
            move_speed=3.5, selectable=True, can_build=False, team=team,
            strength=strength, agility=agility, intelligence=intelligence,
            primary_attr=primary_attr, base_hp=100.0, base_damage=12.0, base_armor=0.0,
        )


def create_initial_entities():
    from world.buildings import Building
    return [
        Hero(name="Heroj 1", pos=(0.0, 0.5, 0.0)),
        Creep(name="Creep 1", pos=(-2.0, 0.4, 2.0)),
        Building(name="Farma 1", building_type="farm", pos=(-3.0, 0.75, -2.0), size=(1.5, 1.5, 1.5)),
        Building(name="Turret 1", building_type="turret", pos=(3.0, 1.0, -3.0), size=(2.0, 2.0, 2.0)),
    ]