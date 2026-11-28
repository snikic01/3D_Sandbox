def calculate_armor_reduction(armor: float, multiplier: float = 0.06) -> float:
    """WC3-style koeficijent redukcije štete na osnovu armora."""
    if armor >= 0.0:
        return (armor * multiplier) / (1.0 + armor * multiplier)
    neg = -armor
    return -((neg * multiplier) / (1.0 + neg * multiplier))


def compute_unit_derived_stats(strength: int, agility: int, intelligence: int, primary_attr: str, base_hp: float, base_damage: float, base_armor: float) -> dict:
    """Izračunava izvedene WC3 statistike iz STR, AGI i INT."""
    max_hp = float(base_hp) + strength * 25.0
    hp_regen = 0.25 + strength * 0.05
    armor = float(base_armor) + agility * 0.30
    max_mana = 75.0 + intelligence * 15.0
    mana_regen = 0.20 + intelligence * 0.05

    attr_values = {"str": strength, "agi": agility, "int": intelligence}
    bonus_dmg = float(attr_values.get(primary_attr, 0))
    attack_damage = float(base_damage) + bonus_dmg

    return {
        "max_hp": max_hp,
        "hp_regen": hp_regen,
        "armor": armor,
        "max_mana": max_mana,
        "mana_regen": mana_regen,
        "attack_damage": attack_damage,
    }


class StatsMixin:
    """Osnovne HP i armor operacije za jedinice i zgrade."""

    def init_stats(self, max_hp: float = 100.0, armor: float = 0.0):
        self.max_hp = float(max_hp)
        self.hp = float(max_hp)
        self.armor = float(armor)

    def take_damage(self, raw_damage: float, multiplier: float = 0.06) -> float:
        reduction = calculate_armor_reduction(getattr(self, "armor", 0.0), multiplier)
        effective = max(0.0, float(raw_damage) * (1.0 - reduction))
        self.hp = max(0.0, self.hp - effective)
        return effective

    def heal(self, amount: float):
        self.hp = min(self.max_hp, self.hp + max(0.0, float(amount)))

    @property
    def is_alive(self) -> bool:
        return self.hp > 0.0