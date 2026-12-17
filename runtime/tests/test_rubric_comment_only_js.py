"""comment-only reads JS, TS and Vue changes with comments stripped, not by a line's first characters."""

from __future__ import annotations

VUE = """<template>
  <!-- the form -->
  <div>{{ msg }}</div>
</template>
<script>
import axios from "axios"
const URL = "http://localhost/api"

export default {
    methods: {
        onSubmit() {
            axios.post(URL, {})
        }
    }
}
</script>
"""

DOCUMENTED = VUE.replace(
    "        onSubmit() {",
    "        /**\n         * POST the form to the API.\n        That continuation line has no leading star.\n         */\n        onSubmit() {",
)


def _graded(git_repo, before: str, after: str) -> bool:
    from rubric.intake import comment_only

    git_repo.write("frontend/src/views/Page.vue", before)
    git_repo.commit("base")
    git_repo.write("frontend/src/views/Page.vue", after)
    sha = git_repo.commit("change")
    return comment_only(git_repo.root, f"{sha}^", "frontend/src/views/Page.vue", sha)


def test_a_comment_line_without_a_leading_star_is_still_a_comment(git_repo):
    assert _graded(git_repo, VUE, DOCUMENTED) is True


def test_removing_that_line_is_comment_only_too(git_repo):
    fixed = DOCUMENTED.replace("        That continuation line has no leading star.\n", "")
    assert _graded(git_repo, DOCUMENTED, fixed) is True


def test_a_code_change_is_not_comment_only(git_repo):
    assert _graded(git_repo, VUE, VUE.replace("axios.post(URL, {})", "axios.get(URL)")) is False


def test_a_change_inside_a_string_holding_slashes_is_not_comment_only(git_repo):
    assert _graded(git_repo, VUE, VUE.replace('"http://localhost/api"', '"http://localhost/v2"')) is False


def test_an_html_comment_change_in_a_template_is_comment_only(git_repo):
    assert _graded(git_repo, VUE, VUE.replace("<!-- the form -->", "<!-- the sign-in form -->")) is True


def test_an_escaped_quote_keeps_the_string_open():
    from rubric.intake import _strip_js

    src = 'const a = "say \\"hi\\" // not a comment"  // a comment\nconst b = 1'
    assert _strip_js(src) == 'const a = "say \\"hi\\" // not a comment"  \nconst b = 1'


def test_a_script_block_with_no_closing_tag_runs_to_the_end_of_the_file(git_repo):
    unclosed = VUE.replace("</script>\n", "")
    documented = unclosed.replace("        onSubmit() {", "        /** Post the form. */\n        onSubmit() {")
    assert _graded(git_repo, unclosed, documented) is True
