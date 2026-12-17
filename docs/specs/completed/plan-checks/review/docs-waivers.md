# Docs waivers

The docs reviewer rules on each row in its own file, in a `## Waivers` table: `| W<n> | holds | - |`, or
`| W<n> | wrong | <finding id> |` with that finding raised as blocking. `guard gate` refuses until every row has a ruling.

| ID | Ticket | Doc | Kind | Reason |
|----|--------|-----|------|--------|
| W1 | 524 | architecture/data-model.md | checked, no change | cites add_parser or status_rows only as the place subcommands are registered or the plan tables are read; plan-check changes neither claim and the doc states no operation count |
| W2 | 524 | architecture/external-integrations.md | checked, no change | listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create] |
| W3 | 524 | architecture/file-tree.md | checked, no change | cites add_parser or status_rows only as the place subcommands are registered or the plan tables are read; plan-check changes neither claim and the doc states no operation count |
| W4 | 524 | domain/features.md | checked, no change | no statement in it became false: it names no operation count and none of its feature paragraphs describes plan parsing; it has no row for plan checks, recorded as a proposed tracker change |
| W5 | 524 | domain/glossary.md | checked, no change | cites add_parser or status_rows only as the place subcommands are registered or the plan tables are read; plan-check changes neither claim and the doc states no operation count |
| W6 | 524 | domain/user-model.md | checked, no change | listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create] |
| W7 | 524 | flows/user-flow.md | checked, no change | listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create] |
| W8 | 524 | operations/analytics-events.md | checked, no change | listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create] |
| W9 | 524 | operations/configuration.md | checked, no change | listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create] |
| W10 | 524 | security/security.md | checked, no change | listed only through a related: link; it states no operation or subcommand count and says nothing about plan checks or spec:create Step 6 (grep for 31, 27, subcommands, plan.py, spec:create] |
| W11 | 526 | architecture/data-model.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries |
| W12 | 526 | domain/features.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries |
| W13 | 526 | domain/user-model.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries |
| W14 | 526 | flows/user-flow.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries |
| W15 | 526 | security/authorization.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries |
| W16 | 526 | security/security.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries |
| W17 | 526 | system-description.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries |
| W18 | 525 | architecture/data-model.md | checked, no change | says nothing about execution order or dependency checks; status_rows is unchanged |
| W19 | 525 | domain/features.md | checked, no change | says nothing about execution order or dependency checks; status_rows is unchanged |
| W20 | 525 | domain/glossary.md | checked, no change | says nothing about execution order or dependency checks; status_rows is unchanged |
| W21 | 525 | domain/user-model.md | checked, no change | says nothing about execution order or dependency checks; status_rows is unchanged |
| W22 | 525 | flows/user-flow.md | checked, no change | says nothing about execution order or dependency checks; status_rows is unchanged |
| W23 | 525 | security/authorization.md | checked, no change | says nothing about execution order or dependency checks; status_rows is unchanged |
| W24 | 525 | security/security.md | checked, no change | says nothing about execution order or dependency checks; status_rows is unchanged |
| W25 | 525 | system-description.md | checked, no change | says nothing about execution order or dependency checks; status_rows is unchanged |
| W26 | 527 | architecture/data-model.md | checked, no change | says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve |
| W27 | 527 | domain/features.md | checked, no change | says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve |
| W28 | 527 | domain/glossary.md | checked, no change | says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve |
| W29 | 527 | domain/user-model.md | checked, no change | says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve |
| W30 | 527 | flows/user-flow.md | checked, no change | says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve |
| W31 | 527 | security/authorization.md | checked, no change | says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve |
| W32 | 527 | security/security.md | checked, no change | says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve |
| W33 | 527 | system-description.md | checked, no change | says nothing about the goal prompt check or the batch kickoff wording; its kickoff and status_rows citations still resolve |
| W34 | 531 | architecture/data-model.md | checked, no change | its one cli.py::add_parser citation is about the marker mode choices, which guard launch does not touch |
| W35 | 531 | architecture/external-integrations.md | checked, no change | run_batches still holds the claude call and its --claude default; guard launch prints a command and starts no program |
| W36 | 531 | architecture/file-tree.md | checked, no change | the row on one module per concern wired in cli.py::add_parser still holds; launch lives in the existing batches.py |
| W37 | 531 | domain/user-model.md | checked, no change | it names operations only in the marker state table (OP-001, OP-003, OP-006, OP-027 to OP-030]; guard launch reads no marker and is in none of them |
| W38 | 531 | flows/user-flow.md | checked, no change | it covers the docs site only and points to features.md and api-reference.md for the guard's commands; it states nothing about them itself |
| W39 | 531 | intake-findings.md | checked, no change | it cites cli.py::run for unreadable guard state and batches.py::DENY for the deny list; guard launch changes neither |
| W40 | 531 | operations/analytics-events.md | checked, no change | it says nothing about guard commands, launch commands or operation counts |
| W41 | 532 | domain/user-model.md | checked, no change | its statements on RED still hold: the name-match rule F-007 describes is unchanged and the new refusal only adds to it |
| W42 | 532 | flows/user-flow.md | checked, no change | its statements on RED still hold: the name-match rule F-007 describes is unchanged and the new refusal only adds to it |
| W43 | 532 | intake-findings.md | checked, no change | its statements on RED still hold: the name-match rule F-007 describes is unchanged and the new refusal only adds to it |
| W44 | 532 | security/security.md | checked, no change | its statements on RED still hold: the name-match rule F-007 describes is unchanged and the new refusal only adds to it |
| W45 | 532 | system-description.md | checked, no change | its statements on RED still hold: the name-match rule F-007 describes is unchanged and the new refusal only adds to it |
| W46 | 528 | architecture/external-integrations.md | checked, no change | says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds |
| W47 | 528 | architecture/file-tree.md | checked, no change | says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds |
| W48 | 528 | domain/glossary.md | checked, no change | says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds |
| W49 | 528 | domain/user-model.md | checked, no change | says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds |
| W50 | 528 | flows/user-flow.md | checked, no change | says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds |
| W51 | 528 | operations/analytics-events.md | checked, no change | says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds |
| W52 | 528 | security/security.md | checked, no change | says nothing about listing test files or writing guard.testPatterns; its statement on settings.py::load still holds |
| W53 | 529 | architecture/external-integrations.md | checked, no change | its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed |
| W54 | 529 | architecture/file-tree.md | checked, no change | its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed |
| W55 | 529 | domain/features.md | checked, no change | its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed |
| W56 | 529 | domain/glossary.md | checked, no change | its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed |
| W57 | 529 | domain/user-model.md | checked, no change | its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed |
| W58 | 529 | flows/user-flow.md | checked, no change | its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed |
| W59 | 529 | intake-findings.md | checked, no change | its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed |
| W60 | 529 | security/authorization.md | checked, no change | its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed |
| W61 | 529 | security/security.md | checked, no change | its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed |
| W62 | 529 | system-description.md | checked, no change | its statements on execute, DEFAULTS and rerun still hold; it lists no run fields, config keys or rerun output that changed |
| W63 | 530 | architecture/data-model.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests |
| W64 | 530 | domain/features.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests |
| W65 | 530 | domain/user-model.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests |
| W66 | 530 | flows/user-flow.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests |
| W67 | 530 | security/authorization.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests |
| W68 | 530 | security/security.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests |
| W69 | 530 | system-description.md | checked, no change | listed through a related: link only; says nothing about the lines a plan section carries or how spec:create plans tests |
| W70 | plan-checks-rv-2 | domain/user-model.md | checked, no change | listed as related only; it says nothing about RED, the failed-test check or the summary line |
| W71 | plan-checks-rv-2 | flows/user-flow.md | checked, no change | listed as related only; it says nothing about RED, the failed-test check or the summary line |
| W72 | plan-checks-rv-2 | intake-findings.md | checked, no change | F-007 cites runs.py::red for the test-link rule, which this ticket leaves as it is; the not-checked caveat belongs to the later unrelated-failure check |
| W73 | plan-checks-rv-2 | security/security.md | checked, no change | names boundary.py::summary only as a mechanism ticket:complete runs; the new summary part changes nothing it states |
| W74 | plan-checks-rv-2 | system-description.md | checked, no change | listed as related only; its one RED mention is the guard's component row, which still holds |
| W75 | plan-checks-rv-3 | architecture/data-model.md | checked, no change | says nothing about which tickets plan-check selects or which statuses and types it accepts |
| W76 | plan-checks-rv-3 | domain/features.md | checked, no change | says nothing about which tickets plan-check selects or which statuses and types it accepts |
| W77 | plan-checks-rv-3 | domain/glossary.md | checked, no change | says nothing about which tickets plan-check selects or which statuses and types it accepts |
| W78 | plan-checks-rv-3 | domain/user-model.md | checked, no change | says nothing about which tickets plan-check selects or which statuses and types it accepts |
| W79 | plan-checks-rv-3 | flows/user-flow.md | checked, no change | says nothing about which tickets plan-check selects or which statuses and types it accepts |
| W80 | plan-checks-rv-3 | security/authorization.md | checked, no change | says nothing about which tickets plan-check selects or which statuses and types it accepts |
| W81 | plan-checks-rv-3 | security/security.md | checked, no change | says nothing about which tickets plan-check selects or which statuses and types it accepts |
| W82 | plan-checks-rv-3 | system-description.md | checked, no change | says nothing about which tickets plan-check selects or which statuses and types it accepts |
| W83 | plan-checks-rv-5 | architecture/data-model.md | checked, no change | does not describe which goal settings are refused or warned about |
| W84 | plan-checks-rv-5 | architecture/external-integrations.md | checked, no change | does not describe which goal settings are refused or warned about |
| W85 | plan-checks-rv-5 | architecture/file-tree.md | checked, no change | does not describe which goal settings are refused or warned about |
| W86 | plan-checks-rv-5 | domain/features.md | checked, no change | does not describe which goal settings are refused or warned about |
| W87 | plan-checks-rv-5 | domain/glossary.md | checked, no change | does not describe which goal settings are refused or warned about |
| W88 | plan-checks-rv-5 | domain/user-model.md | checked, no change | does not describe which goal settings are refused or warned about |
| W89 | plan-checks-rv-5 | flows/user-flow.md | checked, no change | does not describe which goal settings are refused or warned about |
| W90 | plan-checks-rv-5 | intake-findings.md | checked, no change | does not describe which goal settings are refused or warned about |
| W91 | plan-checks-rv-5 | security/authorization.md | checked, no change | does not describe which goal settings are refused or warned about |
| W92 | plan-checks-rv-5 | system-description.md | checked, no change | does not describe which goal settings are refused or warned about |
| W93 | plan-checks-rv-4 | architecture/data-model.md | checked, no change | does not list the command shapes for which the failed-test check is skipped |
| W94 | plan-checks-rv-4 | domain/features.md | checked, no change | does not list the command shapes for which the failed-test check is skipped |
| W95 | plan-checks-rv-4 | domain/glossary.md | checked, no change | does not list the command shapes for which the failed-test check is skipped |
| W96 | plan-checks-rv-4 | domain/user-model.md | checked, no change | does not list the command shapes for which the failed-test check is skipped |
| W97 | plan-checks-rv-4 | flows/user-flow.md | checked, no change | does not list the command shapes for which the failed-test check is skipped |
| W98 | plan-checks-rv-4 | intake-findings.md | checked, no change | does not list the command shapes for which the failed-test check is skipped |
| W99 | plan-checks-rv-4 | security/authorization.md | checked, no change | does not list the command shapes for which the failed-test check is skipped |
| W100 | plan-checks-rv-4 | security/security.md | checked, no change | does not list the command shapes for which the failed-test check is skipped |
| W101 | plan-checks-rv-4 | system-description.md | checked, no change | does not list the command shapes for which the failed-test check is skipped |
| W102 | plan-checks-rv-6 | architecture/external-integrations.md | checked, no change | read every line that mentions RED or failed tests: it has none about which RED runs are checked |
| W103 | plan-checks-rv-6 | domain/user-model.md | checked, no change | read every line that mentions RED: it names RED evidence only in a list, with nothing about which runs are checked |
| W104 | plan-checks-rv-6 | flows/user-flow.md | checked, no change | read every line that mentions RED or failed tests: it has none about which RED runs are checked |
| W105 | plan-checks-rv-6 | operations/configuration.md | checked, no change | read every line that mentions RED or failed tests: it has none about which RED runs are checked |
| W106 | plan-checks-rv-6 | system-description.md | checked, no change | read every line that mentions RED: it names RED evidence only in a list, with nothing about which runs are checked |
| W107 | plan-checks-rv-7 | architecture/data-model.md | checked, no change | read its sentence on the check: it says a plain pytest or unittest command without listing the forms or naming uv run, so it stays true |
| W108 | plan-checks-rv-7 | architecture/external-integrations.md | checked, no change | read every line that mentions RED for rv-6: it has nothing about which RED commands are checked |
| W109 | plan-checks-rv-7 | domain/features.md | checked, no change | read its sentence on the check: it says a plain pytest or unittest command without listing the forms or naming uv run, so it stays true |
| W110 | plan-checks-rv-7 | domain/user-model.md | checked, no change | read every line that mentions RED for rv-6: it has nothing about which RED commands are checked |
| W111 | plan-checks-rv-7 | flows/user-flow.md | checked, no change | read every line that mentions RED for rv-6: it has nothing about which RED commands are checked |
| W112 | plan-checks-rv-7 | operations/configuration.md | checked, no change | read every line that mentions RED for rv-6: it has nothing about which RED commands are checked |
| W113 | plan-checks-rv-7 | system-description.md | checked, no change | read every line that mentions RED for rv-6: it has nothing about which RED commands are checked |
| W114 | plan-checks-rv-8 | architecture/data-model.md | checked, no change | read its sentence on the check: it says plain pytest or unittest commands and names no characters, so it stays true |
| W115 | plan-checks-rv-8 | domain/features.md | checked, no change | read its sentence on the check: it says plain pytest or unittest commands and names no characters, so it stays true |
| W116 | plan-checks-rv-8 | domain/user-model.md | checked, no change | read every line that mentions RED for rv-6: it has nothing about which RED commands are checked |
| W117 | plan-checks-rv-8 | flows/user-flow.md | checked, no change | read every line that mentions RED for rv-6: it has nothing about which RED commands are checked |
| W118 | plan-checks-rv-8 | security/authorization.md | checked, no change | read its sentence on the check: it says plain pytest or unittest commands and names no characters, so it stays true |
| W119 | plan-checks-rv-8 | security/security.md | checked, no change | read its sentence on the check: it says plain pytest or unittest commands and names no characters, so it stays true |
| W120 | plan-checks-rv-8 | system-description.md | checked, no change | read every line that mentions RED for rv-6: it has nothing about which RED commands are checked |
| W121 | plan-checks-rv-9 | domain/features.md | checked, no change | Read end to end by the independent reviewer: line 46 already says a goal run refuses an unverified RED and line 84 that --set is refused while a ticket runs in goal mode; it has no key table, lists no run record fields and says nothing on subagent briefs |
| W122 | plan-checks-rv-9 | domain/glossary.md | checked, no change | Its term rows were read in full: Mode (line 19] says only that the mode is attended or goal and stored in the marker, Evidence and RED define the terms without listing record fields, and it sends field lists to data-model.md; no row names config keys or subagent briefs |
| W123 | plan-checks-rv-9 | flows/user-flow.md | checked, no change | Read end to end by the independent reviewer: it covers the docs site only and sends the guard's commands to features.md and api-reference.md; no sentence on run records, the mode, config keys or briefs |
| W124 | plan-checks-rv-9 | security/security.md | checked, no change | Read end to end by the independent reviewer: its defense-layers table claims no complete list (its audit entry says it leaves mechanisms out], line 96 on settings read live holds for guard.verifyWarnSeconds, and nothing states run record fields or briefs |
| W125 | plan-checks-rv-9 | system-description.md | checked, no change | Read end to end by the independent reviewer: line 77 already says guard test-files --set is refused while a goal-mode ticket is open; it names the config file and no keys, and lists no run record fields |
| W126 | plan-checks-rv-10 | architecture/data-model.md | checked, no change | Its lines on the settings file (13, 65] name only guard.testPatterns; no line names goal.deny or goal.allow or says what values a goal setting takes. Read for every mention of goal settings, deny and allow lists, launch and batches |
| W127 | plan-checks-rv-10 | architecture/external-integrations.md | checked, no change | Read end to end by the independent reviewer: it names the claude CLI as a program the guard starts (lines 65, 110, 111] and has no sentence on the goal settings or a refused setting |
| W128 | plan-checks-rv-10 | architecture/file-tree.md | checked, no change | Read end to end by the independent reviewer: its only settings statement is line 124 on the default specsRoot |
| W129 | plan-checks-rv-10 | domain/features.md | checked, no change | Lines 75 and 78 say run-batches uses a fixed list of denied tools and that guard launch prints the flags run-batches passes; neither states what values goal.deny or goal.allow accept or when a setting is refused |
| W130 | plan-checks-rv-10 | domain/user-model.md | checked, no change | No line names a goal setting, a deny or allow list, guard launch or run-batches; the doc is about who the caller is, which this ticket does not change |
| W131 | plan-checks-rv-10 | flows/user-flow.md | checked, no change | It covers the docs site only and sends the guard's commands to features.md and api-reference.md, as the independent reviewer found reading it end to end for the previous ticket |
| W132 | plan-checks-rv-10 | security/authorization.md | checked, no change | The OP-033 and OP-034 rows and lines 167 to 168 name the built-in deny rules and the launch command; none states what values goal.deny or goal.allow accept, and the ticket adds no mode check |
| W133 | plan-checks-rv-10 | system-description.md | checked, no change | Read end to end by the independent reviewer: line 77 says the two commands refuse a broken goal setting and line 129 cites claude_args; neither lists accepted values, and an empty value is not a broken one |
| W134 | - | workflow/spec-phase.md | small update (3 words) | - |
