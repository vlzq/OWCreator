from __future__ import annotations

import struct
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage

from .model import (
    Frame, FrameRole, PaletteBank, Project, SheetLayout, SpriteSheet,
    colorref, colorref_channels, quantize_gba, role_file_name,
    SHEET_FILE_NAMES,
)


def qcolor_from_colorref(value: int, alpha: int = 255) -> QColor:
    red, green, blue = colorref_channels(value)
    return QColor(red, green, blue, alpha)


def colorref_from_qcolor(value: QColor) -> int:
    return colorref(value.red(), value.green(), value.blue())


def frame_to_image(
    frame: Frame,
    width: int,
    height: int,
    palette: list[int],
    *,
    transparent_zero: bool = True,
) -> QImage:
    image = QImage(width, height, QImage.Format.Format_RGBA8888)
    image.fill(0)
    for y in range(height):
        for x in range(width):
            index = frame.pixels[y * width + x]
            color = palette[index] if index < len(palette) else palette[0]
            image.setPixelColor(x, y, qcolor_from_colorref(color, 0 if index == 0 and transparent_zero else 255))
    return image


def sheet_to_image(sheet: SpriteSheet, palette: list[int]) -> QImage:
    vertical = sheet.layout == SheetLayout.VERTICAL
    width = sheet.width if vertical else sheet.width * len(sheet.frames)
    height = sheet.height * len(sheet.frames) if vertical else sheet.height
    output = QImage(width, height, QImage.Format.Format_RGBA8888)
    output.fill(0)
    for index, frame in enumerate(sheet.frames):
        tile = frame_to_image(frame, sheet.width, sheet.height, palette)
        left = 0 if vertical else index * sheet.width
        top = index * sheet.height if vertical else 0
        for y in range(sheet.height):
            for x in range(sheet.width):
                output.setPixelColor(left + x, top + y, tile.pixelColor(x, y))
    return output


def save_png(image: QImage, path: str | Path) -> None:
    if image.isNull() or not image.save(str(path), "PNG"):
        raise OSError(f"No se pudo guardar el PNG: {path}")


def export_frame(project: Project, path: str | Path) -> None:
    save_png(frame_to_image(project.frame, project.sheet.width, project.sheet.height, project.palette), path)


def export_sheet(project: Project, path: str | Path, sheet: SpriteSheet | None = None) -> None:
    sheet = sheet or project.sheet
    if sheet.palette_bank == PaletteBank.UNDERWATER:
        palette = project.underwater_palette
    elif sheet.palette_bank == PaletteBank.REFLECTION:
        palette = project.reflection_palette
    else:
        palette = project.primary_palette
    save_png(sheet_to_image(sheet, palette), path)


def export_frames(project: Project, folder: str | Path) -> list[Path]:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    used: Counter[str] = Counter()
    outputs: list[Path] = []
    for index, frame in enumerate(project.sheet.frames):
        stem = role_file_name(frame.role, index)
        used[stem] += 1
        if used[stem] > 1:
            stem += f"_{used[stem]}"
        output = folder / f"{stem}.png"
        save_png(frame_to_image(frame, project.sheet.width, project.sheet.height, project.palette), output)
        outputs.append(output)
    return outputs


def gba_palette_bytes(palette: list[int]) -> bytes:
    result = bytearray()
    for value in (palette + [0] * 16)[:16]:
        red, green, blue = colorref_channels(value)
        gba = ((red * 31 + 127) // 255) | (((green * 31 + 127) // 255) << 5) | (((blue * 31 + 127) // 255) << 10)
        result += struct.pack("<H", gba)
    return bytes(result)


def export_palette(palette: list[int], path: str | Path) -> None:
    Path(path).write_bytes(gba_palette_bytes(palette))


def read_gba_palette(path: str | Path) -> tuple[list[int], int]:
    data = Path(path).read_bytes()
    if len(data) < 2 or len(data) % 2:
        raise ValueError("La paleta GBA debe contener pares de bytes.")
    count = min(16, len(data) // 2)
    palette: list[int] = []
    for index in range(count):
        (gba,) = struct.unpack_from("<H", data, index * 2)
        red = (gba & 0x1F) * 255 // 31
        green = ((gba >> 5) & 0x1F) * 255 // 31
        blue = ((gba >> 10) & 0x1F) * 255 // 31
        palette.append(quantize_gba(colorref(red, green, blue)))
    palette += [palette[0]] * (16 - len(palette))
    return palette, count


def frame_to_4bpp(frame: Frame, width: int, height: int) -> bytes:
    if width % 8 or height % 8:
        raise ValueError("El ancho y alto deben ser múltiplos de 8.")
    output = bytearray()
    for tile_y in range(0, height, 8):
        for tile_x in range(0, width, 8):
            for y in range(8):
                for x in range(0, 8, 2):
                    low = frame.pixels[(tile_y + y) * width + tile_x + x]
                    high = frame.pixels[(tile_y + y) * width + tile_x + x + 1]
                    output.append((low & 0x0F) | ((high & 0x0F) << 4))
    return bytes(output)


def export_4bpp(project: Project, path: str | Path) -> None:
    Path(path).write_bytes(frame_to_4bpp(project.frame, project.sheet.width, project.sheet.height))


def export_complete_package(project: Project, root: str | Path) -> list[Path]:
    root = Path(root)
    player = project.project_type.value == 11
    variant = "brendan"
    png_folder = root / "graphics/object_events/pics/people" / variant if player else root
    palette_folder = root / "graphics/object_events/palettes" if player else root
    png_folder.mkdir(parents=True, exist_ok=True)
    palette_folder.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    for sheet in project.sheets:
        output = png_folder / SHEET_FILE_NAMES[sheet.kind]
        export_sheet(project, output, sheet)
        outputs.append(output)
    primary_name = f"{variant}.pal" if player else "palette.pal"
    output = palette_folder / primary_name
    export_palette(project.primary_palette, output)
    outputs.append(output)
    if player:
        output = palette_folder / f"{variant}_reflection.pal"
        export_palette(project.reflection_palette, output)
        outputs.append(output)
    if any(sheet.palette_bank == PaletteBank.UNDERWATER for sheet in project.sheets):
        output = palette_folder / ("player_underwater.pal" if player else "underwater.pal")
        export_palette(project.underwater_palette, output)
        outputs.append(output)
    return outputs


def load_image(path: str | Path) -> QImage:
    image = QImage(str(path))
    if image.isNull():
        raise ValueError(f"No se pudo leer la imagen: {path}")
    return image.convertToFormat(QImage.Format.Format_RGBA8888)


def _distance(first: int, second: int) -> int:
    ar, ag, ab = colorref_channels(first)
    br, bg, bb = colorref_channels(second)
    return (ar - br) ** 2 + (ag - bg) ** 2 + (ab - bb) ** 2


def ordered_image_colors(image: QImage, mask: list[bool] | None = None) -> list[int]:
    frequency: Counter[int] = Counter()
    first_seen: dict[int, int] = {}
    serial = 0
    for y in range(image.height()):
        for x in range(image.width()):
            offset = y * image.width() + x
            color = image.pixelColor(x, y)
            if color.alpha() < 128 or (mask is not None and not mask[offset]):
                continue
            value = quantize_gba(colorref_from_qcolor(color))
            frequency[value] += 1
            if value not in first_seen:
                first_seen[value] = serial
                serial += 1
    if len(frequency) <= 15:
        return sorted(frequency, key=lambda value: first_seen[value])

    # Preserve dominant tones and small distant accents rather than frequency alone.
    selected = [frequency.most_common(1)[0][0]]
    while len(selected) < 15:
        candidates = [value for value in frequency if value not in selected]
        if not candidates:
            break
        selected.append(max(candidates, key=lambda value: min(_distance(value, chosen) for chosen in selected)
                            * max(1, frequency[value] ** 0.35)))
    return sorted(selected, key=lambda value: first_seen[value])


def palette_from_image(image: QImage, index_zero: int, regions: list[QRect] | None = None) -> tuple[list[int], int]:
    """Build the active 16-color GBA palette from the visible image content.

    Index zero remains user-controlled; every drawable color comes from the
    imported image and is quantized exactly as it will be stored on GBA.
    """
    visible = foreground_mask(image)
    if regions:
        included = [False] * len(visible)
        for region in regions:
            clipped = region.intersected(image.rect())
            for y in range(clipped.top(), clipped.bottom() + 1):
                for x in range(clipped.left(), clipped.right() + 1):
                    offset = y * image.width() + x
                    included[offset] = visible[offset]
        visible = included
    index_zero = quantize_gba(index_zero)
    colors = [value for value in ordered_image_colors(image, visible) if value != index_zero][:15]
    palette = [index_zero, *colors]
    count = max(1, len(palette))
    palette += [index_zero] * (16 - len(palette))
    return palette, count


def foreground_mask(image: QImage) -> list[bool]:
    width, height = image.width(), image.height()
    alpha_present = any(image.pixelColor(x, y).alpha() < 128 for y in range(height) for x in range(width))
    background = image.pixelColor(0, 0)
    bg_rgb = (background.red(), background.green(), background.blue())
    mask: list[bool] = []
    for y in range(height):
        for x in range(width):
            pixel = image.pixelColor(x, y)
            visible = pixel.alpha() >= 128
            if not alpha_present:
                visible = visible and (pixel.red(), pixel.green(), pixel.blue()) != bg_rgb
            mask.append(visible)
    return mask


@dataclass(slots=True)
class DetectedRegion:
    rect: QRect
    enabled: bool = True
    role: FrameRole = FrameRole.CUSTOM


def detect_regions(image: QImage) -> list[DetectedRegion]:
    width, height = image.width(), image.height()
    mask = foreground_mask(image)
    visited = [False] * len(mask)
    regions: list[DetectedRegion] = []
    for start in range(len(mask)):
        if visited[start] or not mask[start]:
            continue
        queue = deque([start])
        visited[start] = True
        min_x = max_x = start % width
        min_y = max_y = start // width
        while queue:
            current = queue.popleft()
            x, y = current % width, current // width
            min_x, max_x = min(min_x, x), max(max_x, x)
            min_y, max_y = min(min_y, y), max(max_y, y)
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    neighbor = ny * width + nx
                    if not visited[neighbor] and mask[neighbor]:
                        visited[neighbor] = True
                        queue.append(neighbor)
        regions.append(DetectedRegion(QRect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)))
    return sorted(regions, key=lambda region: (region.rect.y(), region.rect.x()))


def grid_regions(image: QImage, cell_width: int, cell_height: int) -> list[DetectedRegion]:
    if image.width() % cell_width or image.height() % cell_height:
        raise ValueError(f"La imagen no se divide exactamente en celdas de {cell_width}×{cell_height}.")
    return [DetectedRegion(QRect(x, y, cell_width, cell_height))
            for y in range(0, image.height(), cell_height)
            for x in range(0, image.width(), cell_width)]


def import_region_into_frame(
    project: Project,
    image: QImage,
    region: QRect,
    frame_index: int | None = None,
    *,
    expand_palette: bool = True,
) -> None:
    sheet = project.sheet
    frame_index = sheet.current_frame if frame_index is None else frame_index
    frame = sheet.frames[frame_index]
    frame.pixels[:] = bytes(len(frame.pixels))
    source = image.copy(region).convertToFormat(QImage.Format.Format_RGBA8888)
    mask = foreground_mask(source)
    colors = ordered_image_colors(source, mask)
    if expand_palette:
        for value in colors:
            if value not in project.palette[:project.palette_count] and project.palette_count < 16:
                project.palette[project.palette_count] = value
                project.palette_count += 1
    left = max(0, (sheet.width - source.width()) // 2)
    top = max(0, (sheet.height - source.height()) // 2)
    for y in range(min(source.height(), sheet.height)):
        for x in range(min(source.width(), sheet.width)):
            if not mask[y * source.width() + x]:
                continue
            value = quantize_gba(colorref_from_qcolor(source.pixelColor(x, y)))
            candidates = project.palette[1:project.palette_count]
            index = 1 + min(range(len(candidates)), key=lambda position: _distance(value, candidates[position])) if candidates else 0
            frame.pixels[(top + y) * sheet.width + left + x] = index
    project.dirty = True


def import_exact_sheet(project: Project, image: QImage) -> bool:
    sheet = project.sheet
    vertical = sheet.layout == SheetLayout.VERTICAL
    expected_width = sheet.width if vertical else sheet.width * len(sheet.frames)
    expected_height = sheet.height * len(sheet.frames) if vertical else sheet.height
    if image.width() != expected_width or image.height() != expected_height:
        return False
    for index in range(len(sheet.frames)):
        left = 0 if vertical else index * sheet.width
        top = index * sheet.height if vertical else 0
        import_region_into_frame(project, image, QRect(left, top, sheet.width, sheet.height), index)
    return True


def read_png_palette(path: str | Path) -> tuple[list[int], int]:
    image = load_image(path)
    mask = foreground_mask(image)
    colors = ordered_image_colors(image, mask)
    background = quantize_gba(colorref_from_qcolor(image.pixelColor(0, 0)))
    palette = [background] + colors[:15]
    count = len(palette)
    palette += [palette[0]] * (16 - len(palette))
    return palette, count


def read_aseprite_palette(path: str | Path) -> tuple[list[int], int]:
    data = Path(path).read_bytes()
    if len(data) < 128 or struct.unpack_from("<H", data, 4)[0] != 0xA5E0:
        raise ValueError("El archivo no es un documento Aseprite válido.")
    frame_count = struct.unpack_from("<H", data, 6)[0]
    color_depth = struct.unpack_from("<H", data, 12)[0]
    header_count = struct.unpack_from("<H", data, 32)[0] or 256
    transparent_index = data[28]
    modern: list[tuple[int, int]] = []
    legacy: list[tuple[int, int]] = []
    offset = 128
    for _ in range(frame_count):
        if offset + 16 > len(data) or struct.unpack_from("<H", data, offset + 4)[0] != 0xF1FA:
            raise ValueError("Frame Aseprite dañado.")
        frame_bytes = struct.unpack_from("<I", data, offset)[0]
        old_count = struct.unpack_from("<H", data, offset + 6)[0]
        new_count = struct.unpack_from("<I", data, offset + 12)[0]
        chunk_count = new_count or old_count
        cursor = offset + 16
        end = offset + frame_bytes
        for _chunk in range(chunk_count):
            if cursor + 6 > end:
                raise ValueError("Chunk Aseprite dañado.")
            chunk_bytes, chunk_type = struct.unpack_from("<IH", data, cursor)
            payload = memoryview(data)[cursor + 6:cursor + chunk_bytes]
            if chunk_type == 0x2019:
                size, first, last = struct.unpack_from("<III", payload, 0)
                modern = modern or [(colorref(0, 0, 0), 255)] * size
                position = 20
                for index in range(first, last + 1):
                    flags = struct.unpack_from("<H", payload, position)[0]
                    red, green, blue, alpha = struct.unpack_from("<4B", payload, position + 2)
                    position += 6
                    modern[index] = (colorref(red, green, blue), alpha)
                    if flags & 1:
                        name_length = struct.unpack_from("<H", payload, position)[0]
                        position += 2 + name_length
            elif chunk_type in (0x0004, 0x0011):
                entries = legacy or [(colorref(0, 0, 0), 255)] * header_count
                packet_count = struct.unpack_from("<H", payload, 0)[0]
                position, palette_index = 2, 0
                for _packet in range(packet_count):
                    skip, stored_count = struct.unpack_from("<BB", payload, position)
                    position += 2
                    palette_index += skip
                    count = stored_count or 256
                    while len(entries) < palette_index + count:
                        entries.append((colorref(0, 0, 0), 255))
                    for _color in range(count):
                        red, green, blue = struct.unpack_from("<BBB", payload, position)
                        position += 3
                        if chunk_type == 0x0011:
                            red, green, blue = ((red * 255 + 31) // 63, (green * 255 + 31) // 63, (blue * 255 + 31) // 63)
                        entries[palette_index] = (colorref(red, green, blue), 255)
                        palette_index += 1
                legacy = entries
            cursor += chunk_bytes
        offset = end
    source = modern or legacy
    if not source:
        raise ValueError("El archivo Aseprite no contiene una paleta.")
    if color_depth != 8:
        transparent_index = next((index for index, (_, alpha) in enumerate(source) if alpha < 128), 0)
    transparent_index = transparent_index if transparent_index < len(source) else 0
    order = [transparent_index] + [index for index in range(len(source)) if index != transparent_index]
    palette = [quantize_gba(source[index][0]) for index in order[:16]]
    count = max(1, len(palette))
    palette += [palette[0]] * (16 - len(palette))
    return palette, count


def read_palette(path: str | Path) -> tuple[list[int], int]:
    suffix = Path(path).suffix.lower()
    if suffix == ".png":
        return read_png_palette(path)
    if suffix in (".ase", ".aseprite"):
        return read_aseprite_palette(path)
    return read_gba_palette(path)


def apply_palette(project: Project, palette: list[int], count: int) -> None:
    old_palette = list(project.palette)
    old_count = project.palette_count
    count = max(1, min(16, count))
    # Reflection is an alternate rendering of the same indices, so changing it
    # must never reorder pixels. Normal and underwater banks remap every sheet
    # that actually owns that bank, not merely the sheet visible in the UI.
    target_sheets = [] if project.palette_bank == PaletteBank.REFLECTION else [
        sheet for sheet in project.sheets if sheet.palette_bank == project.palette_bank
    ]
    for sheet in target_sheets:
        for frame in sheet.frames:
            for offset, old_index in enumerate(frame.pixels):
                if old_index == 0:
                    continue
                color = old_palette[old_index] if old_index < old_count else old_palette[0]
                candidates = palette[1:count]
                frame.pixels[offset] = 1 + min(range(len(candidates)), key=lambda index: _distance(color, candidates[index])) if candidates else 0
    target = project.palette
    target[:] = (palette + [palette[0]] * 16)[:16]
    project.palette_count = count
    project.dirty = True
