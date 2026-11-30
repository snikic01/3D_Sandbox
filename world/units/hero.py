from world.units.base import Unit


class Hero(Unit):
    """Heroj jedinica sa jačim atributima i mogućnošću gradnje."""

    def __init__(
        self,
        name="Heroj",
        pos=(0.0, 0.5, 0.0),
        strength=22,
        agility=16,
        intelligence=16,
        primary_attr="str",
        team="player",
    ):
        super().__init__(
            name=name,
            kind="hero",
            pos=pos,
            size=(1.0, 1.0, 1.0),
            color=(0.95, 0.75, 0.15),
            move_speed=5.5,
            selectable=True,
            can_build=True,
            team=team,
            strength=strength,
            agility=agility,
            intelligence=intelligence,
            primary_attr=primary_attr,
            base_hp=200.0,
            base_damage=22.0,
            base_armor=1.0,
        )