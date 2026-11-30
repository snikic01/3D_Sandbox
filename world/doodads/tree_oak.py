from world.doodads.base import DoodadPart, DoodadSpec

SPEC = DoodadSpec(
    doodad_id="tree_oak",
    label="Hrast",
    category="trees",
    size=(1.5, 2.7, 1.5),
    color=(0.21, 0.53, 0.17),
    blocks_placement=True,
    parts=(
        # Koren, stablo i glavne grane
        DoodadPart(shape="box", offset=(0.0, 0.035, 0.0), dims=(0.32, 0.07, 0.32), color_shift=(-0.05, -0.04, -0.02), use_trunk_color=True),
        DoodadPart(shape="box", offset=(0.0, 0.20, 0.0), dims=(0.20, 0.40, 0.20), color_shift=(0.0, 0.0, 0.0), use_trunk_color=True),
        DoodadPart(shape="box", offset=(-0.12, 0.43, 0.05), dims=(0.20, 0.065, 0.065), color_shift=(0.02, 0.01, 0.0), use_trunk_color=True),
        DoodadPart(shape="box", offset=(0.13, 0.42, -0.04), dims=(0.20, 0.065, 0.065), color_shift=(0.02, 0.01, 0.0), use_trunk_color=True),
        DoodadPart(shape="box", offset=(0.02, 0.47, 0.10), dims=(0.065, 0.065, 0.16), color_shift=(0.03, 0.02, 0.0), use_trunk_color=True),

        # Donji / spoljni grozdovi krosnjica (tamnije i sire za dubinu)
        DoodadPart(shape="sphere", offset=(-0.22, 0.50, 0.07), dims=(0.17, 0.11, 0.17), color_shift=(-0.05, -0.06, -0.03)),
        DoodadPart(shape="sphere", offset=(0.22, 0.49, -0.06), dims=(0.17, 0.11, 0.16), color_shift=(-0.03, -0.04, -0.02)),
        DoodadPart(shape="sphere", offset=(0.03, 0.48, 0.21), dims=(0.16, 0.10, 0.16), color_shift=(-0.04, -0.05, -0.02)),
        DoodadPart(shape="sphere", offset=(-0.04, 0.51, -0.20), dims=(0.15, 0.10, 0.15), color_shift=(-0.05, -0.06, -0.03)),

        # Srednji sloj krosnjica (glavna masa, blago razbijena)
        DoodadPart(shape="sphere", offset=(0.0, 0.61, 0.0), dims=(0.21, 0.14, 0.21), color_shift=(0.0, 0.0, 0.0)),
        DoodadPart(shape="sphere", offset=(-0.15, 0.62, -0.08), dims=(0.14, 0.10, 0.14), color_shift=(0.01, 0.02, 0.0)),
        DoodadPart(shape="sphere", offset=(0.15, 0.60, 0.11), dims=(0.14, 0.10, 0.14), color_shift=(0.02, 0.03, 0.01)),

        # Gornji / vršni grozdovi krosnjica (svetlije nijanse ka vrhu)
        DoodadPart(shape="sphere", offset=(0.05, 0.73, 0.08), dims=(0.14, 0.10, 0.14), color_shift=(0.05, 0.07, 0.03)),
        DoodadPart(shape="sphere", offset=(-0.07, 0.71, -0.09), dims=(0.13, 0.095, 0.13), color_shift=(0.04, 0.06, 0.02)),
        DoodadPart(shape="sphere", offset=(0.0, 0.80, 0.0), dims=(0.11, 0.085, 0.11), color_shift=(0.07, 0.09, 0.04)),
    ),
)