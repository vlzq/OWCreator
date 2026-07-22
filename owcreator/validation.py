from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .model import (
    NPC9_ROLES, NPC12_ROLES, PaletteBank, Project, ProjectType, SheetKind,
    quantize_gba, SHEET_LABELS,
)


class Severity(Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True, slots=True)
class Issue:
    severity: Severity
    message: str


@dataclass(slots=True)
class ValidationReport:
    issues: list[Issue]

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == Severity.ERROR]

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == Severity.WARNING]

    @property
    def can_export(self) -> bool:
        return not self.errors


EXPECTED = {
    SheetKind.NPC: None,
    SheetKind.TRAINER_FRONT: (64, 64, 1),
    SheetKind.TRAINER_BACK: (64, 64, 4),
    SheetKind.POKEMON_FRONT: (64, 64, 2),
    SheetKind.POKEMON_BACK: (64, 64, 1),
    SheetKind.POKEMON_ICON: (32, 32, 2),
    SheetKind.POKEMON_OVERWORLD: (32, 32, 6),
    SheetKind.FOOTPRINT: (16, 16, 1),
    SheetKind.PLAYER_WALKING: (16, 32, 9),
    SheetKind.PLAYER_RUNNING: (16, 32, 9),
    SheetKind.PLAYER_MACH_BIKE: (32, 32, 9),
    SheetKind.PLAYER_ACRO_BIKE: (32, 32, 27),
    SheetKind.PLAYER_SURFING: (32, 32, 6),
    SheetKind.PLAYER_UNDERWATER: (32, 32, 4),
    SheetKind.PLAYER_FIELD_MOVE: (32, 32, 5),
    SheetKind.PLAYER_FISHING: (32, 32, 12),
    SheetKind.PLAYER_WATERING: (32, 32, 6),
    SheetKind.PLAYER_DECORATING: (16, 32, 1),
}

ANCHOR_SHEETS = {
    SheetKind.NPC, SheetKind.PLAYER_WALKING, SheetKind.PLAYER_RUNNING,
    SheetKind.PLAYER_MACH_BIKE, SheetKind.PLAYER_ACRO_BIKE,
    SheetKind.PLAYER_SURFING, SheetKind.PLAYER_UNDERWATER,
    SheetKind.PLAYER_FIELD_MOVE, SheetKind.PLAYER_FISHING,
    SheetKind.PLAYER_WATERING, SheetKind.PLAYER_DECORATING,
}


def validate_project(project: Project) -> ValidationReport:
    issues: list[Issue] = []
    error = lambda message: issues.append(Issue(Severity.ERROR, message))
    warning = lambda message: issues.append(Issue(Severity.WARNING, message))

    if project.project_type == ProjectType.PLAYER_EMERALD:
        required = list(SheetKind)[10:20]
        if len(project.sheets) != 10:
            error(f"El jugador completo necesita 10 hojas; el proyecto contiene {len(project.sheets)}.")
        for kind in required:
            if sum(sheet.kind == kind for sheet in project.sheets) != 1:
                error(f"{SHEET_LABELS[kind]}: debe existir exactamente una hoja.")
    elif project.project_type != ProjectType.CUSTOM and len(project.sheets) != 1:
        error("Este tipo de proyecto debe contener una sola hoja.")

    banks = [("Paleta normal", project.primary_palette, project.primary_palette_count)]
    if project.project_type == ProjectType.PLAYER_EMERALD:
        banks += [
            ("Paleta de reflejo", project.reflection_palette, project.reflection_palette_count),
            ("Paleta de agua", project.underwater_palette, project.underwater_palette_count),
        ]
    for label, palette, count in banks:
        if not 1 <= count <= 16:
            error(f"{label}: la cantidad de colores debe estar entre 1 y 16.")
        elif any(quantize_gba(color) != color for color in palette[:count]):
            warning(f"{label}: hay colores fuera de la precisión GBA de 15 bits.")

    for sheet in project.sheets:
        name = SHEET_LABELS[sheet.kind]
        prefix = f"{name}: "
        dimensions_valid = 1 <= sheet.width <= 256 and 1 <= sheet.height <= 256
        if not dimensions_valid:
            error(prefix + "las dimensiones deben estar entre 1 y 256 píxeles.")
        elif sheet.width % 8 or sheet.height % 8:
            warning(prefix + "las dimensiones no son múltiplos de 8 y no encajan exactamente en tiles GBA.")

        expected = EXPECTED.get(sheet.kind)
        if sheet.kind == SheetKind.NPC:
            expected = (16, 32, 9 if project.project_type == ProjectType.NPC9 else 12)
        if expected:
            ew, eh, ef = expected
            if (sheet.width, sheet.height) != (ew, eh):
                error(prefix + f"se esperaban dimensiones {ew}×{eh}, pero se encontraron {sheet.width}×{sheet.height}.")
            if len(sheet.frames) != ef:
                error(prefix + f"se esperaban {ef} frames, pero se encontraron {len(sheet.frames)}.")
        if not sheet.frames:
            error(prefix + "no contiene frames.")
            continue

        palette_count = (project.underwater_palette_count if sheet.palette_bank == PaletteBank.UNDERWATER
                         else project.reflection_palette_count if sheet.palette_bank == PaletteBank.REFLECTION
                         else project.primary_palette_count)
        expected_pixels = sheet.width * sheet.height if dimensions_valid else 0
        invalid_buffers = invalid_indices = empty = duplicates = 0
        previous_nonempty: list[bytearray] = []
        for frame in sheet.frames:
            if len(frame.pixels) != expected_pixels:
                invalid_buffers += 1
                continue
            is_empty = not any(frame.pixels)
            empty += int(is_empty)
            invalid_indices += int(any(index >= palette_count for index in frame.pixels))
            if not is_empty:
                duplicates += int(any(frame.pixels == previous for previous in previous_nonempty))
                previous_nonempty.append(frame.pixels)
        if invalid_buffers:
            error(prefix + f"{invalid_buffers} frames tienen un tamaño de datos inválido.")
        if invalid_indices:
            error(prefix + f"{invalid_indices} frames usan índices fuera de la paleta activa.")
        if empty:
            warning(prefix + f"{empty} frames están vacíos.")
        if duplicates:
            warning(prefix + f"{duplicates} frames repiten exactamente otro frame.")

        if sheet.kind in ANCHOR_SHEETS:
            invalid = [frame for frame in sheet.frames if not (0 <= frame.anchor_x < sheet.width and 0 <= frame.anchor_y < sheet.height)]
            if invalid:
                error(prefix + "hay anclas fuera de los límites del frame.")
            else:
                reference = (sheet.frames[0].anchor_x, sheet.frames[0].anchor_y)
                misaligned = sum((frame.anchor_x, frame.anchor_y) != reference for frame in sheet.frames)
                if misaligned:
                    warning(prefix + f"{misaligned} frames tienen el ancla desalineada.")

        if sheet.kind == SheetKind.NPC:
            expected_roles = NPC9_ROLES if project.project_type == ProjectType.NPC9 else NPC12_ROLES
            if any(sum(frame.role == role for frame in sheet.frames) != 1 for role in expected_roles):
                error(prefix + "faltan movimientos o hay movimientos duplicados.")
    return ValidationReport(issues)


def format_report(report: ValidationReport) -> str:
    lines = ["Validador de exportación", "", f"Errores: {len(report.errors)}   ·   Advertencias: {len(report.warnings)}"]
    if not report.issues:
        lines += ["", "Todo está listo para exportar."]
    else:
        lines.append("")
        for issue in report.issues[:14]:
            lines.append(f"{'ERROR' if issue.severity == Severity.ERROR else 'AVISO'} · {issue.message}")
        if len(report.issues) > 14:
            lines.append(f"…y {len(report.issues) - 14} incidencias adicionales.")
    return "\n".join(lines)
