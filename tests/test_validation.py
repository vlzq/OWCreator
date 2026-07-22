from owcreator.model import ProjectType, create_project
from owcreator.validation import Severity, validate_project


def test_blank_npc_has_warnings_but_no_errors() -> None:
    report = validate_project(create_project(ProjectType.NPC12))
    assert not report.errors
    assert report.warnings


def test_complete_npc_is_clean() -> None:
    project = create_project(ProjectType.NPC12)
    for index, frame in enumerate(project.sheet.frames):
        frame.pixels[index] = index % 15 + 1
    report = validate_project(project)
    assert report.issues == []


def test_wrong_frame_count_is_error() -> None:
    project = create_project(ProjectType.NPC12)
    project.sheet.frames.pop()
    report = validate_project(project)
    assert any(issue.severity == Severity.ERROR for issue in report.issues)
