"""The guard-era config keys are gone from the defaults, and a config that still sets them loads (AC18)."""

from __future__ import annotations

import json

DROPPED = ("guard.markerWarnHours", "guard.greenFailLimit", "guard.verifyWarnSeconds")


def test_dropped_guard_keys_are_ignored(git_repo):
    from rubric import settings

    for key in DROPPED:
        assert key not in settings.DEFAULTS, f"{key} is still a default"

    config = {
        "guard": {"markerWarnHours": 1, "greenFailLimit": 9, "verifyWarnSeconds": 5},
        "someUnknownKey": {"nested": True},
        "rubric": {"ccn": 7},
    }
    git_repo.write(settings.CONFIG, json.dumps(config))
    git_repo.commit("config with dropped and unknown keys")

    assert settings.get(git_repo.root, "rubric.ccn") == 7
    assert settings.get(git_repo.root, "specsRoot") == "docs/specs"
