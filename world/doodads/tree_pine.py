from world.doodads.base import DoodadPart, DoodadSpec

SPEC = DoodadSpec(
    doodad_id="tree_pine",
    label="Bor",
    category="trees",
    size=(1.35, 3.1, 1.35),
    color=(0.12, 0.39, 0.16),
    blocks_placement=True,
    parts=(
        # Baza i vitko stablo
        DoodadPart(shape="box", offset=(0.0, 0.025, 0.0), dims=(0.24, 0.05, 0.24), color_shift=(-0.05, -0.04, -0.02), use_trunk_color=True),
        DoodadPart(shape="box", offset=(0.0, 0.37, 0.0), dims=(0.14, 0.74, 0.14), color_shift=(0.0, 0.0, 0.0), use_trunk_color=True),

        # 1. donji sprat (nizi, siri, razbijen na vise manjih krosnjica)
        DoodadPart(shape="sphere", offset=(0.0, 0.37, 0.0), dims=(0.26, 0.095, 0.26), color_shift=(-0.05, -0.06, -0.03)),
        DoodadPart(shape="sphere", offset=(-0.16, 0.35, 0.09), dims=(0.14, 0.075, 0.14), color_shift=(-0.04, -0.05, -0.02)),
        DoodadPart(shape="sphere", offset=(0.16, 0.36, -0.08), dims=(0.14, 0.075, 0.14), color_shift=(-0.04, -0.05, -0.02)),
        DoodadPart(shape="sphere", offset=(0.03, 0.36, -0.17), dims=(0.12, 0.07, 0.12), color_shift=(-0.05, -0.06, -0.03)),

        # 2. srednje-donji sprat
        DoodadPart(shape="sphere", offset=(0.0, 0.51, 0.0), dims=(0.22, 0.09, 0.22), color_shift=(-0.02, -0.02, -0.01)),
        DoodadPart(shape="sphere", offset=(-0.12, 0.50, -0.09), dims=(0.12, 0.07, 0.12), color_shift=(-0.02, -0.03, -0.01)),
        DoodadPart(shape="sphere", offset=(0.12, 0.50, 0.09), dims=(0.12, 0.07, 0.12), color_shift=(-0.01, -0.01, 0.0)),

        # 3. srednje-gornji sprat
        DoodadPart(shape="sphere", offset=(0.0, 0.65, 0.0), dims=(0.17, 0.085, 0.17), color_shift=(0.02, 0.03, 0.01)),
        DoodadPart(shape="sphere", offset=(0.08, 0.64, -0.07), dims=(0.095, 0.065, 0.095), color_shift=(0.03, 0.04, 0.02)),

        # 4. gornji sprat i vrh
        DoodadPart(shape="sphere", offset=(0.0, 0.78, 0.0), dims=(0.125, 0.08, 0.125), color_shift=(0.05, 0.07, 0.03)),
        DoodadPart(shape="sphere", offset=(0.0, 0.89, 0.0), dims=(0.08, 0.085, 0.08), color_shift=(0.08, 0.10, 0.05)),
    ),
)