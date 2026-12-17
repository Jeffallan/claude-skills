from pathlib import Path


def spec_status_warnings(capsys) -> list[str]:
    from rubric.__main__ import main

    assert main(["spec-status"]) == 0
    out = capsys.readouterr()
    return [line for line in (out.out + out.err).splitlines() if "warning" in line.lower()]


def test_spec_status_warns_about_a_leftover_marker(git_repo, capsys):
    assert spec_status_warnings(capsys) == []

    marker = Path(git_repo.git("rev-parse", "--absolute-git-dir")) / "ticket-guard" / "marker.json"
    marker.parent.mkdir(parents=True)
    marker.write_text('{"ticket": "T1"}\n', encoding="utf-8")

    warnings = spec_status_warnings(capsys)
    assert len(warnings) == 1, warnings
    assert f"rm {marker}" in warnings[0]
    assert marker.is_file()
