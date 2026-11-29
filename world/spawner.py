from world.buildings import Building
from world.units import Creep, Hero


def create_initial_entities():
    """Kreira početne jedinice i građevine na mapi bez kružnih uvoza."""
    return [
        Hero(name="Heroj 1", pos=(0.0, 0.5, 0.0)),
        Creep(name="Creep 1", pos=(-2.0, 0.4, 2.0)),
        Creep(name="Creep 1", pos=(-3.0, 0.5, 3.0)),
        Building(name="Farma 1", building_type="farm", pos=(-3.0, 0.75, -2.0), size=(4.0, 1.5, 4.0)),
        Building(name="Turret 1", building_type="turret", pos=(3.0, 0.75, -3.0), size=(1.5, 1.5, 1.5)),
    ]