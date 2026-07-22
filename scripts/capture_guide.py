from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QFontDatabase, QImage, QPainter
from PySide6.QtWidgets import QApplication

from owcreator.image_io import detect_regions
from owcreator.model import NPC12_ROLES, ProjectType, create_project, frame_label
from owcreator.ui import MainWindow, configure_application
from owcreator.widgets import CropDialog, RegionImportDialog


OUTPUT = ROOT / "guia" / "images"


def paint_demo(project) -> None:
    for frame_index, frame in enumerate(project.sheet.frames):
        width = project.sheet.width
        # Cabeza, cabello, cuerpo y botas: una silueta original y muy simple.
        for y in range(5, 12):
            for x in range(5, 11):
                if (x - 8) ** 2 + (y - 8) ** 2 < 13:
                    frame.pixels[y * width + x] = 8
        for x in range(4, 12):
            frame.pixels[5 * width + x] = 11
        for y in range(12, 23):
            for x in range(4, 12):
                frame.pixels[y * width + x] = 12 if x < 8 else 11
        stride = -1 if frame_index % 3 == 1 else 1 if frame_index % 3 == 2 else 0
        for y in range(23, 30):
            frame.pixels[y * width + 5 + min(0, stride)] = 1
            frame.pixels[y * width + 10 + max(0, stride)] = 1
        frame.pixels[30 * width + 4 + min(0, stride)] = 1
        frame.pixels[30 * width + 11 + max(0, stride)] = 1
    project.primary_transparency = True
    project.dirty = False


def region_demo() -> QImage:
    image = QImage(360, 150, QImage.Format.Format_RGBA8888)
    image.fill(QColor(0, 0, 0, 0))
    painter = QPainter(image)
    colors = [(68, 211, 190), (127, 105, 226), (79, 149, 230)]
    for index, rgb in enumerate(colors):
        left = 28 + index * 116
        painter.fillRect(QRect(left + 22, 22, 44, 42), QColor(*rgb))
        painter.fillRect(QRect(left + 13, 64, 62, 48), QColor(*(min(255, channel + 22) for channel in rgb)))
        painter.fillRect(QRect(left + 18, 112, 18, 25), QColor(25, 42, 58))
        painter.fillRect(QRect(left + 52, 112, 18, 25), QColor(25, 42, 58))
    painter.end()
    return image


def save_grab(widget, name: str) -> None:
    widget.repaint()
    QApplication.processEvents()
    target = OUTPUT / name
    if not widget.grab().save(str(target), "PNG"):
        raise RuntimeError(f"No se pudo guardar {target}")


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    application = QApplication(sys.argv)
    configure_application(application)
    system_font = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "segoeui.ttf"
    if system_font.exists():
        QFontDatabase.addApplicationFont(str(system_font))
    QFontDatabase.addApplicationFont(str(ROOT / "third_party" / "lucide" / "lucide.ttf"))

    project = create_project(ProjectType.NPC12)
    paint_demo(project)
    project.sheet.current_frame = 4
    window = MainWindow()
    window.set_language("es")
    window.set_project(project, clear_history=True)
    window.resize(1540, 920)
    window.show()
    QApplication.processEvents()
    save_grab(window, "interfaz-qt.png")
    save_grab(window.canvas, "lienzo-herramientas-qt.png")
    save_grab(window.right_scroll, "paleta-vista-previa-qt.png")
    save_grab(window.timeline, "linea-tiempo-qt.png")
    save_grab(window.diagnostics, "validador-qt.png")

    reference_image = region_demo().copy(QRect(122, 8, 112, 136))
    reference = window._create_reference_window(reference_image, "diseño.png")
    QApplication.processEvents()
    save_grab(window, "referencia-editor-qt.png")
    reference.close()

    player = create_project(ProjectType.PLAYER_EMERALD)
    paint_demo(player)
    window.set_project(player, clear_history=True)
    QApplication.processEvents()
    save_grab(window.sheet_tabs, "jugador-pestanas-qt.png")
    window.project.dirty = False
    window.close()

    image = region_demo()
    dialog = CropDialog(image, detect_regions(image), "Seleccionar región", "Arrastra el marco luminoso para elegir el área que se mostrará.")
    dialog.resize(820, 610)
    dialog.show()
    dialog.canvas.selection = QRect(135, 14, 92, 128)
    QApplication.processEvents()
    save_grab(dialog, "selector-regiones-qt.png")
    save_grab(dialog, "recorte-referencia-qt.png")
    dialog.close()

    multi_project = create_project(ProjectType.NPC12)
    multi = RegionImportDialog(
        image, detect_regions(image), suggested_roles=NPC12_ROLES,
        target_labels=[frame_label(multi_project.sheet, index) for index in range(12)],
        allow_append=False,
    )
    multi.resize(1050, 680)
    multi.show()
    QApplication.processEvents()
    save_grab(multi, "importar-regiones-qt.png")
    multi.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
