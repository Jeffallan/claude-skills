"""API breaking changes: schema files found by name (or listed in config), each compared with its merge-base copy.

Each test runs the pinned real oasdiff 1.42.0, buf 1.76.0 and graphql-inspector 8.0.0
(scripts/install-rubric-tools.sh) on schemas whose head really changes.
"""

from __future__ import annotations

import json
from pathlib import Path
import shlex
import shutil

OPENAPI = "openapi: 3.0.3\ninfo:\n  title: Pets\n  version: 1.0.0\npaths: {}\n"
GET = '    get:\n      responses:\n        "200":\n          description: ok\n'
PETS = OPENAPI.replace("paths: {}\n", "paths:\n  /pets:\n" + GET)  # GET /pets
TWO = PETS + "  /pets/{id}:\n" + GET  # GET /pets and GET /pets/{id}
PROTO = 'syntax = "proto3";\n\npackage pets.v1;\n\nmessage Pet {\n  string name = 1;\n  int32 age = 2;\n}\n'
NO_AGE = PROTO.replace("  int32 age = 2;\n", "")


def _schemas(git_repo, files: dict[str, str], head: dict[str, str] | None = None):
    """The files at the base; at head, `head`'s text for each file it names, else the file with a comment added."""
    for rel, text in files.items():
        git_repo.write(rel, text)
    base = git_repo.commit("schemas")
    for rel, text in files.items():
        git_repo.write(rel, (head or {}).get(rel, text + "\n# head\n"))
    git_repo.commit("change schemas")
    return base


def _runs(record) -> list[list[str]]:
    """Each tool run the record names, without the tool's own path (it depends on where the pin is installed)."""
    return [shlex.split(argv)[1:] for argv in record.command.split("; ")] if record.command != "no tool ran" else []


def _path_without(tmp_path, monkeypatch, *keep: str):
    """A PATH holding git, node and the named real tools only: no other tool, uvx or npx can be found."""
    only = tmp_path / "only-some-tools"
    only.mkdir()
    for name in ("git", "node", *keep):
        (only / name).symlink_to(shutil.which(name))
    monkeypatch.setenv("PATH", str(only))


def test_discovery_finds_the_usual_names_and_skips_a_decoy(git_repo):
    from rubric import api

    for rel in (
        "openapi.yaml",
        "api/swagger.json",
        "proto/buf.yaml",
        "proto/a.proto",
        "web/schema.graphql",
        "web/extra.graphqls",
        "docs/openapi-notes.md",
        "src/openapi.py",
    ):
        git_repo.write(rel, "x\n")
    git_repo.commit("files")
    (git_repo.root / ".git" / "openapi.yaml").write_text("not tracked\n")
    assert api.discover(git_repo.root) == [
        ("openapi", "api/swagger.json"),
        ("openapi", "openapi.yaml"),
        ("buf", "proto"),
        ("graphql", "web/extra.graphqls"),
        ("graphql", "web/schema.graphql"),
    ]


def test_the_config_list_replaces_the_search(git_repo):
    from rubric import api

    git_repo.write("openapi.yaml", OPENAPI)
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"apiSchemas": ["spec/v2.yml", "proto"]}}))
    git_repo.commit("config")
    assert api.discover(git_repo.root) == [("openapi", "spec/v2.yml"), ("buf", "proto")]


def test_no_schema_is_not_applicable_and_calls_no_tool(git_repo):
    from rubric import api, result

    record = api.check(git_repo.root, git_repo.head())
    assert record.status == "not applicable"
    assert record.command == ""
    assert result.overall([record]) == "passed"


def test_a_removed_openapi_path_fails_naming_it_and_lists_the_file(git_repo):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": PETS}, {"openapi.yaml": OPENAPI})
    before = git_repo.git("status", "--porcelain")
    record = api.check(git_repo.root, base)
    assert (record.status, record.gating) == ("failed", True)
    assert record.items == ["openapi.yaml: GET /pets: API path removed without deprecation"]
    assert "compared: openapi.yaml" in record.reason
    (argv,) = _runs(record)
    # the break shows oasdiff read the merge-base copy (from git show), as head no longer has GET /pets
    assert argv[:3] == ["breaking", "--fail-on", "ERR"] and argv[4] == "openapi.yaml"
    assert Path(argv[3]).name == "openapi.yaml" and not Path(argv[3]).is_relative_to(git_repo.root)
    assert git_repo.git("status", "--porcelain") == before


def test_an_added_path_passes(git_repo):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": OPENAPI}, {"openapi.yaml": PETS})
    record = api.check(git_repo.root, base)
    assert record.status == "passed", (record.reason, record.items)


def test_an_allowed_break_passes_with_a_note(git_repo):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": PETS}, {"openapi.yaml": OPENAPI})
    record = api.check(git_repo.root, base, allow=["GET /pets"])
    assert record.status == "passed"
    assert "allowed: openapi.yaml: GET /pets" in record.reason


def _buf(git_repo, head_proto: str):
    files = {"proto/buf.yaml": "version: v2\n", "proto/pets/v1/pet.proto": PROTO}
    return _schemas(git_repo, files, {"proto/pets/v1/pet.proto": head_proto})


def test_a_buf_break_fails_whatever_the_exit_code(git_repo):
    """The parsed break lines decide, never the exit code (buf 1.76.0 exits 100 on a break)."""
    from rubric import api

    base = _buf(git_repo, NO_AGE)
    record = api.check(git_repo.root, base)
    assert record.status == "failed"
    assert record.items == [
        'proto/pets/v1/pet.proto:5: FIELD_NO_DELETE: Previously present field "2" with name "age" on message "Pet" was deleted.'
    ]
    assert _runs(record) == [
        ["breaking", "proto", "--against", f".git#ref={base},subdir=proto", "--error-format", "json"]
    ]


def test_a_buf_break_with_its_real_exit_code_fails_and_a_clean_run_passes(git_repo):
    from rubric import api

    base = _buf(git_repo, NO_AGE)
    assert api.check(git_repo.root, base).status == "failed"
    git_repo.write("proto/pets/v1/pet.proto", PROTO + "\nmessage Owner {\n  string name = 1;\n}\n")
    git_repo.commit("age back, and a new message")
    record = api.check(git_repo.root, base)
    assert record.status == "passed", (record.reason, record.items)


def test_a_graphql_removal_fails(git_repo):
    from rubric import api

    schema = "type Query {\n  pets: [String!]!\n  owners: [String!]!\n}\n"
    base = _schemas(
        git_repo, {"schema.graphql": schema}, {"schema.graphql": schema.replace("  owners: [String!]!\n", "")}
    )
    record = api.check(git_repo.root, base)
    assert record.status == "failed"
    assert record.items == ["schema.graphql: Object field Query.owners was removed"]
    (argv,) = _runs(record)
    assert argv[0] == "diff" and argv[2] == "schema.graphql"


def test_a_schema_added_on_the_branch_is_listed_and_not_compared(git_repo):
    from rubric import api

    base = git_repo.head()
    git_repo.write("openapi.yaml", OPENAPI)
    git_repo.commit("new api")
    record = api.check(git_repo.root, base)
    assert record.status == "passed"
    assert "openapi.yaml (added, not compared)" in record.reason
    assert record.command == "no tool ran"


def test_each_tool_missing_is_not_measured_with_the_file_still_listed(git_repo, tmp_path, monkeypatch):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": OPENAPI, "schema.graphql": "type Query {\n  a: Int\n}\n"})
    _path_without(tmp_path, monkeypatch, "graphql-inspector")
    record = api.check(git_repo.root, base)
    assert record.status == "not measured"
    assert "oasdiff is not installed" in record.reason
    assert "openapi.yaml" in record.reason and "schema.graphql" in record.reason
    assert [argv[0] for argv in _runs(record)] == ["diff"]  # graphql-inspector ran once


def test_rubric_check_runs_it_with_allowed_breaks(git_repo, capsys):
    from rubric.__main__ import main

    base = _schemas(git_repo, {"openapi.yaml": PETS}, {"openapi.yaml": OPENAPI})
    main(["check", "--json", "--base", base, "--spec", "demo", "--allow-break", "GET /pets"])
    records = {r["check"]: r for r in json.loads(capsys.readouterr().out)["records"]}
    assert records["api-breaks"]["status"] == "passed"


# split schemas, operation documents and load errors (review F3) ---------------------------------------

TYPES = "type User {\n  id: ID!\n  name: String\n}\n"
QUERY = "type Query {\n  user: User\n}\n"


def _split(git_repo, types_head: str):
    git_repo.write("graph/types.graphql", TYPES)
    git_repo.write("graph/query.graphql", QUERY)
    base = git_repo.commit("split schema")
    git_repo.write("graph/types.graphql", types_head)
    git_repo.commit("change split schema")
    return base


def test_an_additive_change_to_a_split_schema_passes(git_repo):
    """One file of a split schema alone cannot load in graphql-inspector; the files together can."""
    from rubric import api

    base = _split(git_repo, TYPES.replace("  name: String\n", "  name: String\n  email: String\n"))
    record = api.check(git_repo.root, base)
    assert record.status == "passed", (record.reason, record.items)
    (argv,) = _runs(record)
    assert "graph/query.graphql" in argv[2] and "graph/types.graphql" in argv[2]


def test_a_removed_field_in_a_split_schema_still_fails(git_repo):
    from rubric import api

    base = _split(git_repo, "type User {\n  id: ID!\n}\n")
    record = api.check(git_repo.root, base)
    assert record.status == "failed"
    assert any(item.endswith("Object field User.name was removed") for item in record.items), record.items


def test_a_load_error_is_not_measured_with_the_tools_message(git_repo):
    from rubric import api, result

    base = _schemas(git_repo, {"schema.graphql": QUERY})  # type User is used and never defined
    record = api.check(git_repo.root, base)
    assert record.status == "not measured"
    assert 'Unknown type "User"' in record.reason
    assert record.items == []
    assert result.overall([record]) == "flagged"


def test_an_operation_document_is_not_a_schema(git_repo):
    from rubric import api

    git_repo.write("web/schema.graphql", QUERY + TYPES)
    git_repo.write("web/queries.graphql", "query GetUser {\n  user {\n    id\n  }\n}\n")
    git_repo.write("web/fragments.graphql", "fragment UserId on User {\n  id\n}\n")
    git_repo.commit("schema and client documents")
    assert api.discover(git_repo.root) == [("graphql", "web/schema.graphql")]


# a schema gone at head (review F11) -----------------------------------------------------------------


def _gone(git_repo, rename_to: str | None):
    git_repo.write("openapi.yaml", OPENAPI)
    base = git_repo.commit("api")
    if rename_to:
        git_repo.git("mv", "openapi.yaml", rename_to)
    else:
        git_repo.git("rm", "-q", "openapi.yaml")
    git_repo.commit("drop the api")
    return base


def test_a_schema_deleted_on_the_branch_fails_naming_it(git_repo):
    from rubric import api

    base = _gone(git_repo, None)
    record = api.check(git_repo.root, base)
    assert (record.status, record.gating) == ("failed", True)
    assert record.items and all(item.startswith("openapi.yaml") for item in record.items), record.items


def test_a_schema_renamed_on_the_branch_fails_naming_it(git_repo):
    from rubric import api

    base = _gone(git_repo, "api.yaml")
    record = api.check(git_repo.root, base)
    assert record.status == "failed"
    assert any(item.startswith("openapi.yaml") for item in record.items), record.items


def test_a_listed_schema_deleted_on_the_branch_fails(git_repo):
    from rubric import api

    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"apiSchemas": ["spec/v2.yml"]}}))
    git_repo.write("spec/v2.yml", OPENAPI)
    base = git_repo.commit("listed api")
    git_repo.git("rm", "-q", "spec/v2.yml")
    git_repo.commit("drop it")
    record = api.check(git_repo.root, base)
    assert record.status == "failed"
    assert any(item.startswith("spec/v2.yml") for item in record.items), record.items


# allowed breaks match exactly (review F13) --------------------------------------------------------------


def test_an_allowed_operation_does_not_allow_a_longer_path(git_repo):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": TWO}, {"openapi.yaml": OPENAPI})
    record = api.check(git_repo.root, base, allow=["GET /pets"])
    assert record.status == "failed"
    assert record.items == ["openapi.yaml: GET /pets/{id}: API path removed without deprecation"]
    assert "allowed: openapi.yaml: GET /pets: API path removed without deprecation" in record.reason


def test_a_whole_item_can_be_allowed(git_repo):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": TWO}, {"openapi.yaml": OPENAPI})
    record = api.check(
        git_repo.root,
        base,
        allow=["GET /pets", "openapi.yaml: GET /pets/{id}: API path removed without deprecation"],
    )
    assert record.status == "passed"


def test_part_of_an_item_allows_nothing(git_repo):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": TWO}, {"openapi.yaml": OPENAPI})
    record = api.check(git_repo.root, base, allow=["pets", "API path removed"])
    assert record.status == "failed" and len(record.items) == 2


def test_an_empty_allowed_break_is_a_usage_error(git_repo, capsys):
    from rubric.__main__ import main

    base = _schemas(git_repo, {"openapi.yaml": TWO}, {"openapi.yaml": OPENAPI})
    try:
        code = main(["check", "--json", "--base", base, "--spec", "demo", "--allow-break", ""])
    except SystemExit as exc:
        code = exc.code
    assert code == 2
    assert "records" not in capsys.readouterr().out  # no check, so no oasdiff, ran


# the record names the commands run and only compared schemas (review F14, F15) ---------------------------


def _compared(reason: str) -> str:
    return next((part for part in reason.split("; ") if part.startswith("compared:")), "")


def test_the_record_command_is_the_argv_that_ran(git_repo):
    from rubric import api

    base = _buf(git_repo, NO_AGE)
    record = api.check(git_repo.root, base)
    assert record.status == "failed"
    assert "buf breaking proto --against" in record.command
    assert "oasdiff, buf and graphql-inspector" not in record.command


def test_a_schema_whose_tool_is_missing_is_not_listed_as_compared(git_repo, tmp_path, monkeypatch):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": OPENAPI, "schema.graphql": "type Query {\n  a: Int\n}\n"})
    _path_without(tmp_path, monkeypatch, "graphql-inspector")
    record = api.check(git_repo.root, base)
    assert record.status == "not measured"
    assert "openapi.yaml" not in _compared(record.reason)
    assert "schema.graphql" in _compared(record.reason)
    assert "graphql-inspector diff" in record.command and "oasdiff" not in record.command


# an OpenAPI spec with an external $ref (review F12) --------------------------------------------------

REF_SPEC = (
    "openapi: 3.0.3\ninfo:\n  title: Pets\n  version: 1.0.0\npaths:\n  /pets:\n    get:\n      responses:\n"
    '        "200":\n          description: ok\n          content:\n            application/json:\n'
    '              schema:\n                $ref: "./schemas/pet.yaml"\n'
)
PET = "type: object\nproperties:\n  name:\n    type: string\n"


def _with_ref(git_repo, head_spec: str = REF_SPEC):
    """oasdiff 1.42.0 exits 102 when the base copy's $ref has no file beside it."""
    git_repo.write("api/openapi.yaml", REF_SPEC)
    git_repo.write("api/schemas/pet.yaml", PET)
    base = git_repo.commit("spec with a $ref")
    git_repo.write("api/schemas/pet.yaml", PET + "  age:\n    type: integer\n")
    git_repo.write("api/openapi.yaml", head_spec)
    git_repo.commit("optional age")
    return base


def test_a_spec_with_an_external_ref_is_compared_at_the_base(git_repo):
    from rubric import api

    base = _with_ref(git_repo)
    record = api.check(git_repo.root, base)
    assert record.status == "passed", record.reason
    (argv,) = _runs(record)
    assert Path(argv[3]).name == "openapi.yaml" and argv[4] == "api/openapi.yaml"


def test_a_removed_path_in_a_spec_with_an_external_ref_still_fails(git_repo):
    from rubric import api

    base = _with_ref(git_repo, OPENAPI)
    record = api.check(git_repo.root, base)
    assert record.status == "failed"
    assert record.items == ["api/openapi.yaml: GET /pets: API path removed without deprecation"]


# a listed entry names one GraphQL schema (open question 2, option a) -----------------------------------


def _listed(git_repo, entries, files, head_change):
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"apiSchemas": entries}}))
    for rel, text in files.items():
        git_repo.write(rel, text)
    base = git_repo.commit("listed schemas")
    for rel, text in head_change.items():
        git_repo.write(rel, text)
    git_repo.commit("head")
    return base


def test_a_listed_glob_compares_files_across_subfolders_as_one_schema(git_repo):
    from rubric import api

    base = _listed(
        git_repo,
        ["graph/**/*.graphql"],
        {"graph/types/user.graphql": TYPES, "graph/query.graphql": QUERY},
        {"graph/types/user.graphql": TYPES.replace("  name: String\n", "  name: String\n  email: String\n")},
    )
    record = api.check(git_repo.root, base)
    assert record.status == "passed", record.reason
    (argv,) = _runs(record)
    assert "graph/query.graphql" in argv[2] and "graph/types/user.graphql" in argv[2]


def test_two_listed_files_in_one_folder_are_two_schemas(git_repo):
    from rubric import api

    one, two = "type Query {\n  a: Int\n}\n", "type Query {\n  b: Int\n}\n"
    base = _listed(
        git_repo,
        ["web/a.graphql", "web/b.graphql"],
        {"web/a.graphql": one, "web/b.graphql": two},
        {"web/a.graphql": one + "# head\n", "web/b.graphql": two + "# head\n"},
    )
    record = api.check(git_repo.root, base)
    assert record.status == "passed", record.reason
    assert [argv[2] for argv in _runs(record)] == ["web/a.graphql", "web/b.graphql"]


# a listed glob's members deleted on the branch (review F68) ---------------------------------------------------

GLOB_A = "type Query {\n  a: Int\n}\n"
GLOB_B = "extend type Query {\n  b: Int\n}\n"


def _glob_deleted(git_repo, deleted: list[str]):
    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"apiSchemas": ["graph/**/*.graphql"]}}))
    git_repo.write("graph/a.graphql", GLOB_A)
    git_repo.write("graph/b.graphql", GLOB_B)
    base = git_repo.commit("a schema split over a listed glob")
    for rel in deleted:
        git_repo.git("rm", "-q", rel)
    git_repo.commit("delete members")
    return base


def test_a_member_of_a_listed_glob_deleted_on_the_branch_is_compared(git_repo):
    from rubric import api

    base = _glob_deleted(git_repo, ["graph/b.graphql"])
    record = api.check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert record.items == ["graph/a.graphql: Object field Query.b was removed"]


def test_every_member_of_a_listed_glob_deleted_is_a_removed_schema(git_repo):
    from rubric import api

    base = _glob_deleted(git_repo, ["graph/a.graphql", "graph/b.graphql"])
    record = api.check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert any(
        item.startswith("graph/**/*.graphql") and "schema removed on the branch" in item for item in record.items
    ), record.items


# the record keeps the tools' real exit code (review F14, round 2) -------------------------------------------------


def test_a_buf_break_records_bufs_own_exit_code(git_repo):
    from rubric import api

    base = _buf(git_repo, NO_AGE)
    record = api.check(git_repo.root, base)
    assert (record.status, record.exit_code) == ("failed", 100)


def test_several_tools_record_the_first_non_zero_exit_code_in_run_order(git_repo):
    from rubric import api

    files = {"openapi.yaml": PETS, "proto/buf.yaml": "version: v2\n", "proto/pets/v1/pet.proto": PROTO}
    base = _schemas(git_repo, files, {"openapi.yaml": OPENAPI, "proto/pets/v1/pet.proto": NO_AGE})
    record = api.check(git_repo.root, base)
    assert record.status == "failed"
    assert [argv[0] for argv in _runs(record)] == ["breaking", "breaking"]
    assert record.exit_code == 1  # oasdiff ran first and exited 1; buf's 100 came second


def test_clean_runs_record_0_and_no_tool_run_records_none(git_repo):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": OPENAPI}, {"openapi.yaml": PETS})
    record = api.check(git_repo.root, base)
    assert (record.status, record.exit_code) == ("passed", 0)
    gone = _gone(git_repo, None)
    record = api.check(git_repo.root, gone)
    assert (record.status, record.command, record.exit_code) == ("failed", "no tool ran", None)


# a valid SDL schema is never a client document (review F70) --------------------------------------------------

BRACE_ALONE = "type Query\n{\n  users: [String]\n  count: Int\n}\n"
DESCRIBED = '"""\nquery the users\n"""\ntype Query {\n  users: [String]\n  count: Int\n}\n'


def test_a_schema_with_its_brace_on_its_own_line_is_compared(git_repo):
    from rubric import api

    base = _schemas(
        git_repo, {"web/schema.graphql": BRACE_ALONE}, {"web/schema.graphql": BRACE_ALONE.replace("  count: Int\n", "")}
    )
    record = api.check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert record.items == ["web/schema.graphql: Object field Query.count was removed"]


def test_a_schema_with_a_description_starting_with_query_is_compared(git_repo):
    from rubric import api

    base = _schemas(
        git_repo, {"web/schema.graphql": DESCRIBED}, {"web/schema.graphql": DESCRIBED.replace("  count: Int\n", "")}
    )
    record = api.check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert record.items == ["web/schema.graphql: Object field Query.count was removed"]


def test_a_plain_operation_file_is_still_left_out(git_repo):
    from rubric import api

    git_repo.write("web/schema.graphql", BRACE_ALONE)
    git_repo.write("web/queries.graphql", "# the users\nquery Users {\n  users\n}\n")
    git_repo.write("web/anonymous.graphql", "{\n  count\n}\n")
    git_repo.commit("schema and operations")
    assert api.discover(git_repo.root) == [("graphql", "web/schema.graphql")]


# a listed glob that is not a GraphQL glob is refused, never passed without a tool run (review F84) -----------------

import pytest  # noqa: E402

GRAPH_B = "type B {\n  x: Int\n}\n\nextend type Query {\n  b: B\n}\n"


@pytest.mark.parametrize(
    ("entry", "files", "head", "deleted"),
    [
        ("api/*.yaml", {"api/one.yaml": PETS, "api/two.yaml": PETS}, {}, ["api/one.yaml"]),
        ("api/*.yaml", {"api/one.yaml": PETS}, {"api/one.yaml": OPENAPI}, []),
        ("graph/**", {"graph/a.graphql": GLOB_A, "graph/b.graphql": GRAPH_B}, {}, ["graph/b.graphql"]),
    ],
    ids=["openapi-glob-member-deleted", "openapi-glob-path-removed", "folder-glob-member-deleted"],
)
def test_a_listed_glob_that_is_not_a_graphql_glob_is_refused(git_repo, entry, files, head, deleted):
    from rubric import api

    git_repo.write(".claude/workflow-config.json", json.dumps({"rubric": {"apiSchemas": [entry]}}))
    for rel, text in files.items():
        git_repo.write(rel, text)
    base = git_repo.commit("listed schemas")
    for rel, text in head.items():
        git_repo.write(rel, text)
    for rel in deleted:
        git_repo.git("rm", "-q", rel)
    git_repo.commit("head")
    record = api.check(git_repo.root, base)
    assert record.status == "not measured", (record.status, record.reason)
    assert entry in record.reason and "rubric.apiSchemas" in record.reason, record.reason


def test_a_listed_plain_openapi_path_still_fails_on_a_removed_path(git_repo):
    from rubric import api

    base = _listed(git_repo, ["api/one.yaml"], {"api/one.yaml": PETS}, {"api/one.yaml": OPENAPI})
    record = api.check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)


# The gate reads HEAD under the base's rules: the branch's tool config never applies (review F100, F101) ------------

BUF_IGNORE = "version: v2\nbreaking:\n  ignore:\n    - pets/v1/pets.proto\n"
PROTO_FILES = {"proto/buf.yaml": "version: v2\n", "proto/pets/v1/pets.proto": PROTO}
ERR_IGNORE = {
    ".oasdiff.yaml": "err-ignore: ign.txt\n",
    "ign.txt": "GET /pets/{id} api path removed without deprecation\n",
}
SEVERITY = {
    ".oasdiff.yaml": "severity-levels: sev.txt\n",
    "sev.txt": "api-path-removed-without-deprecation INFO\n",
}


def _branch_files(git_repo, files: dict[str, str]):
    for rel, text in files.items():
        git_repo.write(rel, text)
    git_repo.commit("branch tool config")


def test_a_buf_ignore_the_branch_adds_does_not_hide_a_break(git_repo):
    from rubric import api

    base = _schemas(git_repo, PROTO_FILES, {"proto/pets/v1/pets.proto": NO_AGE})
    _branch_files(git_repo, {"proto/buf.yaml": BUF_IGNORE})
    record = api.check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert any("FIELD_NO_DELETE" in item for item in record.items), record.items


def test_a_buf_ignore_at_the_base_still_applies(git_repo):
    from rubric import api

    files = {**PROTO_FILES, "proto/buf.yaml": BUF_IGNORE}
    base = _schemas(git_repo, files, {"proto/pets/v1/pets.proto": NO_AGE, "proto/buf.yaml": BUF_IGNORE})
    record = api.check(git_repo.root, base)
    assert record.status == "passed", (record.reason, record.items)


@pytest.mark.parametrize("config", [ERR_IGNORE, SEVERITY], ids=["err-ignore", "severity-levels"])
def test_an_oasdiff_config_the_branch_adds_does_not_hide_a_break(git_repo, config):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": TWO}, {"openapi.yaml": PETS})
    _branch_files(git_repo, config)
    record = api.check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)


def test_an_oasdiff_config_in_the_environment_does_not_hide_a_break(git_repo, tmp_path, monkeypatch):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": TWO}, {"openapi.yaml": PETS})
    (tmp_path / "ign.txt").write_text(ERR_IGNORE["ign.txt"])
    (tmp_path / "oasdiff.yaml").write_text(f"err-ignore: {tmp_path / 'ign.txt'}\n")
    monkeypatch.setenv("OASDIFF_CONFIG", str(tmp_path / "oasdiff.yaml"))
    record = api.check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)


def test_an_uncommitted_revert_does_not_hide_a_committed_break(git_repo):
    from rubric import api

    base = _schemas(git_repo, {"openapi.yaml": TWO}, {"openapi.yaml": PETS})
    git_repo.write("openapi.yaml", TWO)  # the owner's tree puts the path back; HEAD still removes it
    record = api.check(git_repo.root, base)
    assert record.status == "failed", (record.reason, record.items)
    assert record.items == ["openapi.yaml: GET /pets/{id}: API path removed without deprecation"], record.items
