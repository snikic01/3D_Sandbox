from world.doodads.base import DoodadPart, DoodadSpec

SPEC = DoodadSpec(
    doodad_id="rock_small",
    label="Kamen",
    category="rocks",
    size=(1.0, 0.7, 1.0),
    color=(0.50, 0.52, 0.56),
    blocks_placement=True,
    parts=(
        # Glavni kameni blok i bočni izbočci
        DoodadPart(shape="box", offset=(0.0, 0.22, 0.0), dims=(0.68, 0.44, 0.64), color_shift=(0.0, 0.0, 0.0)),
        DoodadPart(shape="box", offset=(0.14, 0.16, 0.12), dims=(0.36, 0.32, 0.34), color_shift=(-0.04, -0.04, -0.04)),
        DoodadPart(shape="box", offset=(-0.15, 0.14, -0.10), dims=(0.32, 0.28, 0.32), color_shift=(-0.03, -0.03, -0.03)),
        # Gornji kamen sa blagim reljefom
        DoodadPart(shape="box", offset=(0.04, 0.44, -0.03), dims=(0.42, 0.24, 0.40), color_shift=(0.06, 0.06, 0.06)),
        DoodadPart(shape="sphere", offset=(-0.06, 0.48, 0.06), dims=(0.16, 0.12, 0.16), color_shift=(0.04, 0.04, 0.04)),
    ),
)