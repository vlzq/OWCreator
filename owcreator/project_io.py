from __future__ import annotations

import io
import struct
from pathlib import Path

from .model import (
    Frame, FrameRole, PaletteBank, PlayerVariant, Project, ProjectType,
    SheetKind, SheetLayout, SpriteSheet, create_project,
)

MAGIC = b"OWC1"
CURRENT_VERSION = 6


class ProjectFormatError(ValueError):
    pass


def _write(stream: io.BufferedWriter | io.BytesIO, pattern: str, *values: int) -> None:
    stream.write(struct.pack("<" + pattern, *values))


def _read(stream: io.BufferedReader | io.BytesIO, pattern: str) -> tuple[int, ...]:
    size = struct.calcsize("<" + pattern)
    data = stream.read(size)
    if len(data) != size:
        raise ProjectFormatError("El proyecto está incompleto o dañado.")
    return struct.unpack("<" + pattern, data)


def _write_palette(stream: io.BufferedWriter | io.BytesIO, palette: list[int], count: int, transparency: bool) -> None:
    values = (palette + [0] * 16)[:16]
    _write(stream, "16I", *values)
    _write(stream, "BB", max(1, min(16, count)), int(transparency))


def _read_palette(stream: io.BufferedReader | io.BytesIO) -> tuple[list[int], int, bool]:
    palette = list(_read(stream, "16I"))
    count, transparency = _read(stream, "BB")
    return palette, max(1, min(16, count)), bool(transparency)


def _write_frame(stream: io.BufferedWriter | io.BytesIO, frame: Frame, width: int, height: int) -> None:
    expected = width * height
    if len(frame.pixels) != expected:
        raise ProjectFormatError("Un frame no coincide con las dimensiones de su hoja.")
    anchor_x = max(0, min(width - 1, frame.anchor_x))
    anchor_y = max(0, min(height - 1, frame.anchor_y))
    _write(stream, "Bhh", int(frame.role), anchor_x, anchor_y)
    stream.write(frame.pixels)


def _read_frame(stream: io.BufferedReader | io.BytesIO, width: int, height: int, version: int, index: int) -> Frame:
    if version >= 2:
        (raw_role,) = _read(stream, "B")
        role = FrameRole(raw_role) if raw_role in {item.value for item in FrameRole} else FrameRole.CUSTOM
    else:
        role = FrameRole(index) if index <= 11 else FrameRole.CUSTOM
    if version >= 3:
        anchor_x, anchor_y = _read(stream, "hh")
        anchor_x = max(0, min(width - 1, anchor_x))
        anchor_y = max(0, min(height - 1, anchor_y))
    else:
        anchor_x, anchor_y = width // 2, height - 1
    pixels = stream.read(width * height)
    if len(pixels) != width * height:
        raise ProjectFormatError("El proyecto está incompleto o dañado.")
    return Frame(bytearray(pixels), role, anchor_x, anchor_y)


def dumps(project: Project) -> bytes:
    stream = io.BytesIO()
    sheet = project.sheet
    stream.write(MAGIC)
    _write(stream, "5I", CURRENT_VERSION, sheet.width, sheet.height, len(sheet.frames), sheet.current_frame)
    _write(stream, "16I", *(project.palette + [0] * 16)[:16])
    _write(stream, "BBH", project.palette_count, int(project.show_index_zero_as_transparency), 0)
    for frame in sheet.frames:
        _write_frame(stream, frame, sheet.width, sheet.height)

    _write(stream, "BBII", int(project.project_type), int(project.player_variant), len(project.sheets), project.current_sheet)
    _write_palette(stream, project.primary_palette, project.primary_palette_count, project.primary_transparency)
    _write_palette(stream, project.underwater_palette, project.underwater_palette_count, project.underwater_transparency)
    _write_palette(stream, project.reflection_palette, project.reflection_palette_count, project.reflection_transparency)
    for stored_sheet in project.sheets:
        _write(
            stream, "BBBB4I", int(stored_sheet.kind), int(stored_sheet.layout),
            int(stored_sheet.palette_bank), int(stored_sheet.fixed_frame_count),
            stored_sheet.width, stored_sheet.height, len(stored_sheet.frames), stored_sheet.current_frame,
        )
        for frame in stored_sheet.frames:
            _write_frame(stream, frame, stored_sheet.width, stored_sheet.height)
    return stream.getvalue()


def dump(project: Project, path: str | Path) -> None:
    path = Path(path)
    path.write_bytes(dumps(project))
    project.file_path = path
    project.dirty = False


def loads(data: bytes, source: Path | None = None) -> Project:
    stream = io.BytesIO(data)
    if stream.read(4) != MAGIC:
        raise ProjectFormatError("El archivo no es un proyecto OWCreator válido.")
    version, width, height, frame_count, current = _read(stream, "5I")
    if not (1 <= version <= CURRENT_VERSION and 1 <= width <= 256 and 1 <= height <= 256
            and 1 <= frame_count <= 256 and width * height * frame_count <= 64 * 1024 * 1024):
        raise ProjectFormatError("El archivo no es un proyecto OWCreator válido.")

    active_palette = list(_read(stream, "16I"))
    if version >= 3:
        palette_count, transparent, _reserved = _read(stream, "BBH")
        palette_count = max(1, min(16, palette_count))
    else:
        palette_count, transparent = 16, 1
    active_frames = [_read_frame(stream, width, height, version, index) for index in range(frame_count)]

    if version >= 4:
        (raw_type,) = _read(stream, "B")
        raw_variant = _read(stream, "B")[0] if version >= 6 else 0
        sheet_count, active_sheet = _read(stream, "II")
        # El valor de variante 1 existió en proyectos C++ antiguos. Se acepta
        # al leer, pero el modelo actual siempre lo normaliza a Brendan.
        if not (raw_type <= ProjectType.PLAYER_EMERALD and raw_variant <= 1
                and 1 <= sheet_count <= 64 and active_sheet < sheet_count):
            raise ProjectFormatError("El proyecto está incompleto o dañado.")
        primary, primary_count, primary_transparency = _read_palette(stream)
        underwater, underwater_count, underwater_transparency = _read_palette(stream)
        if version >= 5:
            reflection, reflection_count, reflection_transparency = _read_palette(stream)
        else:
            reflection, reflection_count, reflection_transparency = list(primary), primary_count, primary_transparency

        sheets: list[SpriteSheet] = []
        total_pixels = 0
        for _ in range(sheet_count):
            kind, layout, bank, fixed, sw, sh, frames, selected = _read(stream, "BBBB4I")
            if not (kind <= SheetKind.PLAYER_DECORATING and layout <= SheetLayout.VERTICAL
                    and bank <= PaletteBank.REFLECTION and 1 <= sw <= 256 and 1 <= sh <= 256
                    and 1 <= frames <= 1024):
                raise ProjectFormatError("El proyecto está incompleto o dañado.")
            total_pixels += sw * sh * frames
            if total_pixels > 128 * 1024 * 1024:
                raise ProjectFormatError("El proyecto excede el límite de memoria permitido.")
            loaded_frames = [_read_frame(stream, sw, sh, 3, index) for index in range(frames)]
            sheets.append(SpriteSheet(
                SheetKind(kind), sw, sh, loaded_frames, SheetLayout(layout), PaletteBank(bank),
                bool(fixed), min(selected, frames - 1),
            ))
        project = Project(
            ProjectType(raw_type), sheets, PlayerVariant.BRENDAN, primary, underwater, reflection,
            primary_count, underwater_count, reflection_count,
            primary_transparency, underwater_transparency, reflection_transparency,
            active_sheet, source, False,
        )
    else:
        project_type = ProjectType.NPC12 if frame_count == 12 else ProjectType.NPC9 if frame_count == 9 else ProjectType.CUSTOM
        project = create_project(project_type)
        project.sheets[0].width = width
        project.sheets[0].height = height
        project.sheets[0].frames = active_frames
        project.sheets[0].current_frame = min(current, frame_count - 1)
        project.primary_palette = list(active_palette)
        project.underwater_palette = list(active_palette)
        project.reflection_palette = list(active_palette)
        project.primary_palette_count = project.underwater_palette_count = project.reflection_palette_count = palette_count
        project.primary_transparency = project.underwater_transparency = project.reflection_transparency = bool(transparent)

    project.sheet.current_frame = min(current, len(project.sheet.frames) - 1)
    project.selected_palette_bank = project.sheet.palette_bank
    project.file_path = source
    project.dirty = False
    return project


def load(path: str | Path) -> Project:
    path = Path(path)
    return loads(path.read_bytes(), path)
