"""Docs-site journeys from intake:testing-user-flows.

The two journeys of docs/flows/user-flow.md need a browser, which this run did not install, so their UI tests are
scaffolds that skip as BLOCKED. What can be checked from the files is checked here: the sidebar's entries.
"""

from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[2]
BLOCKED = "BLOCKED: no browser driver or site/node_modules installed in this run; the docs site was not built"


def _guides_links() -> list[str]:
    config = (ROOT / "site" / "astro.config.mjs").read_text(encoding="utf-8")
    guides = config[config.index("label: 'Guides'") : config.index("label: 'Workflows'")]
    return re.findall(r"link:\s*'([^']+)'", guides)


def test_F010_guides_group_lists_each_link_once() -> None:
    links = _guides_links()
    assert len(links) == len(set(links))


def test_every_guide_in_the_sidebar_is_a_page_the_sync_step_creates() -> None:
    sync = (ROOT / "site" / "scripts" / "sync-content.mjs").read_text(encoding="utf-8")
    for link in set(_guides_links()):
        slug = link.strip("/").split("/")[-1]
        assert slug in sync, link


@pytest.mark.skip(reason=BLOCKED)
def test_journey_reading_the_docs_sidebar_reaches_each_group() -> None:
    raise AssertionError("scaffold: open the home page, follow one sidebar link per group, assert each page renders")


@pytest.mark.skip(reason=BLOCKED)
def test_journey_contact_dialog_opens_from_the_call_to_action_and_the_footer() -> None:
    raise AssertionError(
        "scaffold: open a guide, press the call to action, assert the one dialog opens; same from the footer"
    )
