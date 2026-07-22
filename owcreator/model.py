from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from enum import IntEnum
from pathlib import Path


class FrameRole(IntEnum):
    DOWN_IDLE = 0
    DOWN_STEP_A = 1
    DOWN_STEP_B = 2
    UP_IDLE = 3
    UP_STEP_A = 4
    UP_STEP_B = 5
    LEFT_IDLE = 6
    LEFT_STEP_A = 7
    LEFT_STEP_B = 8
    RIGHT_IDLE = 9
    RIGHT_STEP_A = 10
    RIGHT_STEP_B = 11
    CUSTOM = 255


class ProjectType(IntEnum):
    CUSTOM = 0
    NPC9 = 1
    NPC12 = 2
    TRAINER_FRONT = 3
    TRAINER_BACK = 4
    POKEMON_FRONT = 5
    POKEMON_BACK = 6
    POKEMON_ICON = 7
    POKEMON_OVERWORLD = 8
    FOOTPRINT = 9
    MAP_OBJECT = 10
    PLAYER_EMERALD = 11


class PlayerVariant(IntEnum):
    BRENDAN = 0


class SheetKind(IntEnum):
    CUSTOM = 0
    NPC = 1
    TRAINER_FRONT = 2
    TRAINER_BACK = 3
    POKEMON_FRONT = 4
    POKEMON_BACK = 5
    POKEMON_ICON = 6
    POKEMON_OVERWORLD = 7
    FOOTPRINT = 8
    MAP_OBJECT = 9
    PLAYER_WALKING = 10
    PLAYER_RUNNING = 11
    PLAYER_MACH_BIKE = 12
    PLAYER_ACRO_BIKE = 13
    PLAYER_SURFING = 14
    PLAYER_UNDERWATER = 15
    PLAYER_FIELD_MOVE = 16
    PLAYER_FISHING = 17
    PLAYER_WATERING = 18
    PLAYER_DECORATING = 19


class SheetLayout(IntEnum):
    HORIZONTAL = 0
    VERTICAL = 1


class PaletteBank(IntEnum):
    PRIMARY = 0
    UNDERWATER = 1
    REFLECTION = 2


def colorref(red: int, green: int, blue: int) -> int:
    """Create a Windows COLORREF-compatible 0x00BBGGRR value."""
    return (red & 0xFF) | ((green & 0xFF) << 8) | ((blue & 0xFF) << 16)


def colorref_channels(color: int) -> tuple[int, int, int]:
    return color & 0xFF, (color >> 8) & 0xFF, (color >> 16) & 0xFF


def quantize_channel(value: int) -> int:
    five_bit = (max(0, min(255, value)) * 31 + 127) // 255
    return (five_bit * 255 + 15) // 31


def quantize_gba(color: int) -> int:
    r, g, b = colorref_channels(color)
    return colorref(quantize_channel(r), quantize_channel(g), quantize_channel(b))


def default_palette() -> list[int]:
    colors = [
        colorref(0, 255, 0), colorref(24, 24, 32), colorref(248, 248, 248),
        colorref(208, 208, 208), colorref(120, 120, 128), colorref(72, 48, 40),
        colorref(144, 80, 48), colorref(224, 152, 88), colorref(248, 208, 152),
        colorref(176, 48, 48), colorref(232, 80, 72), colorref(48, 104, 176),
        colorref(72, 152, 224), colorref(48, 136, 72), colorref(104, 192, 96),
        colorref(248, 216, 64),
    ]
    return [quantize_gba(value) for value in colors]


NPC9_ROLES = [
    FrameRole.DOWN_IDLE, FrameRole.UP_IDLE, FrameRole.LEFT_IDLE,
    FrameRole.DOWN_STEP_A, FrameRole.DOWN_STEP_B,
    FrameRole.UP_STEP_A, FrameRole.UP_STEP_B,
    FrameRole.LEFT_STEP_A, FrameRole.LEFT_STEP_B,
]

NPC12_ROLES = [
    FrameRole.DOWN_IDLE, FrameRole.UP_IDLE, FrameRole.LEFT_IDLE, FrameRole.RIGHT_IDLE,
    FrameRole.DOWN_STEP_A, FrameRole.DOWN_STEP_B,
    FrameRole.UP_STEP_A, FrameRole.UP_STEP_B,
    FrameRole.LEFT_STEP_A, FrameRole.LEFT_STEP_B,
    FrameRole.RIGHT_STEP_A, FrameRole.RIGHT_STEP_B,
]

SIX_DIRECTION_ROLES = [
    FrameRole.DOWN_IDLE, FrameRole.DOWN_STEP_A,
    FrameRole.UP_IDLE, FrameRole.UP_STEP_A,
    FrameRole.LEFT_IDLE, FrameRole.LEFT_STEP_A,
]

FOUR_DIRECTION_ROLES = [
    FrameRole.DOWN_IDLE, FrameRole.UP_IDLE,
    FrameRole.LEFT_IDLE, FrameRole.RIGHT_IDLE,
]

ROLE_LABELS = {
    FrameRole.DOWN_IDLE: "Abajo quieto",
    FrameRole.DOWN_STEP_A: "Abajo paso A",
    FrameRole.DOWN_STEP_B: "Abajo paso B",
    FrameRole.UP_IDLE: "Arriba quieto",
    FrameRole.UP_STEP_A: "Arriba paso A",
    FrameRole.UP_STEP_B: "Arriba paso B",
    FrameRole.LEFT_IDLE: "Izquierda quieto",
    FrameRole.LEFT_STEP_A: "Izquierda paso A",
    FrameRole.LEFT_STEP_B: "Izquierda paso B",
    FrameRole.RIGHT_IDLE: "Derecha quieto",
    FrameRole.RIGHT_STEP_A: "Derecha paso A",
    FrameRole.RIGHT_STEP_B: "Derecha paso B",
}

ROLE_FILE_NAMES = {
    FrameRole.DOWN_IDLE: "down_idle",
    FrameRole.DOWN_STEP_A: "down_step_1",
    FrameRole.DOWN_STEP_B: "down_step_2",
    FrameRole.UP_IDLE: "up_idle",
    FrameRole.UP_STEP_A: "up_step_1",
    FrameRole.UP_STEP_B: "up_step_2",
    FrameRole.LEFT_IDLE: "left_idle",
    FrameRole.LEFT_STEP_A: "left_step_1",
    FrameRole.LEFT_STEP_B: "left_step_2",
    FrameRole.RIGHT_IDLE: "right_idle",
    FrameRole.RIGHT_STEP_A: "right_step_1",
    FrameRole.RIGHT_STEP_B: "right_step_2",
}

SHEET_LABELS = {
    SheetKind.CUSTOM: "Personalizado",
    SheetKind.NPC: "NPC",
    SheetKind.TRAINER_FRONT: "Entrenador frontal",
    SheetKind.TRAINER_BACK: "Entrenador espalda",
    SheetKind.POKEMON_FRONT: "Pokémon frontal",
    SheetKind.POKEMON_BACK: "Pokémon espalda",
    SheetKind.POKEMON_ICON: "Icono Pokémon",
    SheetKind.POKEMON_OVERWORLD: "Pokémon overworld",
    SheetKind.FOOTPRINT: "Huella Pokémon",
    SheetKind.MAP_OBJECT: "Objeto de mapa",
    SheetKind.PLAYER_WALKING: "Caminar",
    SheetKind.PLAYER_RUNNING: "Correr",
    SheetKind.PLAYER_MACH_BIKE: "Bici Mach",
    SheetKind.PLAYER_ACRO_BIKE: "Bici Acro",
    SheetKind.PLAYER_SURFING: "Surf",
    SheetKind.PLAYER_UNDERWATER: "Bajo el agua",
    SheetKind.PLAYER_FIELD_MOVE: "Movimiento de campo",
    SheetKind.PLAYER_FISHING: "Pesca",
    SheetKind.PLAYER_WATERING: "Regar",
    SheetKind.PLAYER_DECORATING: "Decorar",
}

SHEET_FILE_NAMES = {
    SheetKind.PLAYER_WALKING: "walking.png",
    SheetKind.PLAYER_RUNNING: "running.png",
    SheetKind.PLAYER_MACH_BIKE: "mach_bike.png",
    SheetKind.PLAYER_ACRO_BIKE: "acro_bike.png",
    SheetKind.PLAYER_SURFING: "surfing.png",
    SheetKind.PLAYER_UNDERWATER: "underwater.png",
    SheetKind.PLAYER_FIELD_MOVE: "field_move.png",
    SheetKind.PLAYER_FISHING: "fishing.png",
    SheetKind.PLAYER_WATERING: "watering.png",
    SheetKind.PLAYER_DECORATING: "decorating.png",
    SheetKind.TRAINER_FRONT: "trainer_front.png",
    SheetKind.TRAINER_BACK: "trainer_back.png",
    SheetKind.POKEMON_FRONT: "anim_front.png",
    SheetKind.POKEMON_BACK: "back.png",
    SheetKind.POKEMON_ICON: "icon.png",
    SheetKind.POKEMON_OVERWORLD: "overworld.png",
    SheetKind.FOOTPRINT: "footprint.png",
    SheetKind.MAP_OBJECT: "map_object.png",
    SheetKind.NPC: "npc.png",
    SheetKind.CUSTOM: "sprite_sheet.png",
}


@dataclass(slots=True)
class Frame:
    pixels: bytearray
    role: FrameRole = FrameRole.CUSTOM
    anchor_x: int = -1
    anchor_y: int = -1

    def copy(self) -> "Frame":
        return Frame(bytearray(self.pixels), self.role, self.anchor_x, self.anchor_y)


@dataclass(slots=True)
class SpriteSheet:
    kind: SheetKind
    width: int
    height: int
    frames: list[Frame]
    layout: SheetLayout = SheetLayout.HORIZONTAL
    palette_bank: PaletteBank = PaletteBank.PRIMARY
    fixed_frame_count: bool = False
    current_frame: int = 0

    def copy(self) -> "SpriteSheet":
        return SpriteSheet(
            self.kind, self.width, self.height, [frame.copy() for frame in self.frames],
            self.layout, self.palette_bank, self.fixed_frame_count, self.current_frame,
        )


@dataclass(slots=True)
class Project:
    project_type: ProjectType
    sheets: list[SpriteSheet]
    player_variant: PlayerVariant = PlayerVariant.BRENDAN
    primary_palette: list[int] = field(default_factory=default_palette)
    underwater_palette: list[int] = field(default_factory=default_palette)
    reflection_palette: list[int] = field(default_factory=default_palette)
    primary_palette_count: int = 16
    underwater_palette_count: int = 16
    reflection_palette_count: int = 16
    primary_transparency: bool = False
    underwater_transparency: bool = False
    reflection_transparency: bool = False
    current_sheet: int = 0
    file_path: Path | None = None
    dirty: bool = False
    selected_palette_bank: PaletteBank = PaletteBank.PRIMARY

    @property
    def sheet(self) -> SpriteSheet:
        return self.sheets[self.current_sheet]

    @property
    def frame(self) -> Frame:
        return self.sheet.frames[self.sheet.current_frame]

    @property
    def palette_bank(self) -> PaletteBank:
        return self.selected_palette_bank

    @property
    def palette(self) -> list[int]:
        if self.palette_bank == PaletteBank.UNDERWATER:
            return self.underwater_palette
        if self.palette_bank == PaletteBank.REFLECTION:
            return self.reflection_palette
        return self.primary_palette

    @property
    def palette_count(self) -> int:
        if self.palette_bank == PaletteBank.UNDERWATER:
            return self.underwater_palette_count
        if self.palette_bank == PaletteBank.REFLECTION:
            return self.reflection_palette_count
        return self.primary_palette_count

    @palette_count.setter
    def palette_count(self, value: int) -> None:
        value = max(1, min(16, value))
        if self.palette_bank == PaletteBank.UNDERWATER:
            self.underwater_palette_count = value
        elif self.palette_bank == PaletteBank.REFLECTION:
            self.reflection_palette_count = value
        else:
            self.primary_palette_count = value

    @property
    def show_index_zero_as_transparency(self) -> bool:
        if self.palette_bank == PaletteBank.UNDERWATER:
            return self.underwater_transparency
        if self.palette_bank == PaletteBank.REFLECTION:
            return self.reflection_transparency
        return self.primary_transparency

    @show_index_zero_as_transparency.setter
    def show_index_zero_as_transparency(self, value: bool) -> None:
        if self.palette_bank == PaletteBank.UNDERWATER:
            self.underwater_transparency = value
        elif self.palette_bank == PaletteBank.REFLECTION:
            self.reflection_transparency = value
        else:
            self.primary_transparency = value

    def snapshot(self) -> "Project":
        return deepcopy(self)


def make_frame(width: int, height: int, role: FrameRole = FrameRole.CUSTOM) -> Frame:
    return Frame(bytearray(width * height), role, width // 2, height - 1)


def make_sheet(
    kind: SheetKind,
    width: int,
    height: int,
    count: int,
    *,
    fixed: bool,
    layout: SheetLayout = SheetLayout.HORIZONTAL,
    bank: PaletteBank = PaletteBank.PRIMARY,
    roles: list[FrameRole] | None = None,
) -> SpriteSheet:
    frames = [make_frame(width, height, roles[index] if roles and index < len(roles) else FrameRole.CUSTOM)
              for index in range(count)]
    return SpriteSheet(kind, width, height, frames, layout, bank, fixed)


def create_project(project_type: ProjectType, variant: PlayerVariant = PlayerVariant.BRENDAN) -> Project:
    if project_type == ProjectType.NPC9:
        sheets = [make_sheet(SheetKind.NPC, 16, 32, 9, fixed=True, roles=NPC9_ROLES)]
    elif project_type == ProjectType.NPC12:
        sheets = [make_sheet(SheetKind.NPC, 16, 32, 12, fixed=True, roles=NPC12_ROLES)]
    elif project_type == ProjectType.TRAINER_FRONT:
        sheets = [make_sheet(SheetKind.TRAINER_FRONT, 64, 64, 1, fixed=True)]
    elif project_type == ProjectType.TRAINER_BACK:
        sheets = [make_sheet(SheetKind.TRAINER_BACK, 64, 64, 4, fixed=True, layout=SheetLayout.VERTICAL)]
    elif project_type == ProjectType.POKEMON_FRONT:
        sheets = [make_sheet(SheetKind.POKEMON_FRONT, 64, 64, 2, fixed=True, layout=SheetLayout.VERTICAL)]
    elif project_type == ProjectType.POKEMON_BACK:
        sheets = [make_sheet(SheetKind.POKEMON_BACK, 64, 64, 1, fixed=True)]
    elif project_type == ProjectType.POKEMON_ICON:
        sheets = [make_sheet(SheetKind.POKEMON_ICON, 32, 32, 2, fixed=True, layout=SheetLayout.VERTICAL)]
    elif project_type == ProjectType.POKEMON_OVERWORLD:
        sheets = [make_sheet(SheetKind.POKEMON_OVERWORLD, 32, 32, 6, fixed=True, roles=SIX_DIRECTION_ROLES)]
    elif project_type == ProjectType.FOOTPRINT:
        sheets = [make_sheet(SheetKind.FOOTPRINT, 16, 16, 1, fixed=True)]
    elif project_type == ProjectType.MAP_OBJECT:
        sheets = [make_sheet(SheetKind.MAP_OBJECT, 16, 16, 1, fixed=False)]
    elif project_type == ProjectType.PLAYER_EMERALD:
        sheets = [
            make_sheet(SheetKind.PLAYER_WALKING, 16, 32, 9, fixed=True, roles=NPC9_ROLES),
            make_sheet(SheetKind.PLAYER_RUNNING, 16, 32, 9, fixed=True, roles=NPC9_ROLES),
            make_sheet(SheetKind.PLAYER_MACH_BIKE, 32, 32, 9, fixed=True, roles=NPC9_ROLES),
            make_sheet(SheetKind.PLAYER_ACRO_BIKE, 32, 32, 27, fixed=True, roles=NPC9_ROLES),
            make_sheet(SheetKind.PLAYER_SURFING, 32, 32, 6, fixed=True, roles=SIX_DIRECTION_ROLES),
            make_sheet(SheetKind.PLAYER_UNDERWATER, 32, 32, 4, fixed=True, bank=PaletteBank.UNDERWATER, roles=FOUR_DIRECTION_ROLES),
            make_sheet(SheetKind.PLAYER_FIELD_MOVE, 32, 32, 5, fixed=True),
            make_sheet(SheetKind.PLAYER_FISHING, 32, 32, 12, fixed=True),
            make_sheet(SheetKind.PLAYER_WATERING, 32, 32, 6, fixed=True, roles=SIX_DIRECTION_ROLES),
            make_sheet(SheetKind.PLAYER_DECORATING, 16, 32, 1, fixed=True),
        ]
    else:
        sheets = [make_sheet(SheetKind.CUSTOM, 16, 32, 1, fixed=False)]
    return Project(project_type, sheets, player_variant=PlayerVariant.BRENDAN)


def create_custom_project(width: int, height: int) -> Project:
    project = create_project(ProjectType.CUSTOM)
    project.sheets = [make_sheet(SheetKind.CUSTOM, width, height, 1, fixed=False)]
    return project


def role_label(role: FrameRole, fallback_index: int = 0) -> str:
    return ROLE_LABELS.get(role, f"Frame {fallback_index + 1}")


def role_file_name(role: FrameRole, fallback_index: int = 0) -> str:
    return ROLE_FILE_NAMES.get(role, f"frame_{fallback_index + 1}")


def frame_label(sheet: SpriteSheet, index: int) -> str:
    if sheet.kind == SheetKind.NPC:
        return role_label(sheet.frames[index].role, index)
    direction_nine = [
        "Abajo quieto", "Arriba quieto", "Izquierda quieto",
        "Abajo paso A", "Abajo paso B", "Arriba paso A", "Arriba paso B",
        "Izquierda paso A", "Izquierda paso B",
    ]
    if sheet.kind in (SheetKind.PLAYER_WALKING, SheetKind.PLAYER_RUNNING, SheetKind.PLAYER_MACH_BIKE):
        return direction_nine[index] if index < 9 else f"Frame {index + 1}"
    if sheet.kind == SheetKind.PLAYER_ACRO_BIKE:
        if index < 9:
            return direction_nine[index]
        directions = ["Abajo", "Arriba", "Izquierda"]
        if index < 21:
            local = index - 9
            side = "caballito frente" if local % 4 >= 2 else "caballito atrás"
            return f"{directions[local // 4]} · {side} {'B' if local & 1 else 'A'}"
        if index < 27:
            local = index - 21
            return f"{directions[local // 2]} · caballito móvil {'B' if local & 1 else 'A'}"
    if sheet.kind in (SheetKind.PLAYER_SURFING, SheetKind.PLAYER_WATERING):
        directions = ["Abajo", "Arriba", "Izquierda"]
        if index < 6:
            return f"{directions[index // 2]} {'B' if index & 1 else 'A'}"
    if sheet.kind == SheetKind.PLAYER_UNDERWATER:
        names = ["Abajo", "Arriba", "Izquierda", "Derecha"]
        return names[index] if index < 4 else f"Frame {index + 1}"
    if sheet.kind == SheetKind.PLAYER_FISHING and index < 12:
        return f"{['Izquierda', 'Arriba', 'Abajo'][index // 4]} · pose {index % 4 + 1}"
    if sheet.kind == SheetKind.PLAYER_FIELD_MOVE:
        return f"Movimiento de campo · pose {index + 1}"
    if sheet.kind == SheetKind.TRAINER_BACK:
        return f"Lanzamiento · pose {index + 1}"
    if sheet.kind == SheetKind.POKEMON_FRONT:
        return "Pose base" if index == 0 else "Pose animada"
    if sheet.kind == SheetKind.POKEMON_ICON:
        return f"Icono · pose {index + 1}"
    if sheet.kind == SheetKind.POKEMON_OVERWORLD and index < 6:
        return f"{['Abajo', 'Arriba', 'Izquierda'][index // 2]} · {'paso' if index & 1 else 'base'}"
    if sheet.kind == SheetKind.PLAYER_DECORATING:
        return "Decorar"
    return f"Frame {index + 1}"
