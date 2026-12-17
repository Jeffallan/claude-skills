import pytest
from rubric import settings
from rubric.errors import GuardError
from ticket_guard.__main__ import main


def test_spec_dir_rejects_path_parts(git_repo):
    for spec in ("../outside", "one/two", "one\\two", "..", ".", "", "C:outside"):
        with pytest.raises(GuardError, match=r"spec.*single path segment"):
            settings.spec_dir(git_repo.root, spec)


def test_block_rejects_names_with_path_parts_before_changing_anything(git_repo, capsys):
    assert main(["block", "../outside", "stuck"]) == 1
    assert "ticket" in capsys.readouterr().err
    assert main(["block", "T1", "stuck", "--spec", "../outside"]) == 1
    assert "spec" in capsys.readouterr().err
    assert not (git_repo.guard / "blocked").exists()
