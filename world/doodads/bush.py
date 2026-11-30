from world.doodads.base import DoodadPart, DoodadSpec

SPEC = DoodadSpec(
    doodad_id="bush",
    label="Žbun",
    category="props",
    size=(1.1, 0.8, 1.1),
    color=(0.26, 0.60, 0.22),
    blocks_placement=False,
    parts=(
        # Skup manjih sferoidnih žbunića različitih nijansi i visina
        DoodadPart(shape="sphere", offset=(0.0, 0.34, 0.0), dims=(0.26, 0.22, 0.26), color_shift=(0.0, 0.0, 0.0)),
        DoodadPart(shape="sphere", offset=(-0.20, 0.28, 0.08), dims=(0.20, 0.17, 0.20), color_shift=(-0.04, -0.05, -0.02)),
        DoodadPart(shape="sphere", offset=(0.20, 0.27, -0.07), dims=(0.19, 0.16, 0.19), color_shift=(-0.02, -0.03, -0.01)),
        DoodadPart(shape="sphere", offset=(0.05, 0.32, 0.20), dims=(0.18, 0.16, 0.18), color_shift=(0.03, 0.05, 0.02)),
        DoodadPart(shape="sphere", offset=(-0.06, 0.33, -0.19), dims=(0.17, 0.15, 0.17), color_shift=(-0.03, -0.04, -0.02)),
        DoodadPart(shape="sphere", offset=(0.04, 0.46, 0.04), dims=(0.17, 0.15, 0.17), color_shift=(0.06, 0.08, 0.04)),
    ),
)