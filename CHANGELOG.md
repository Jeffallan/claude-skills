# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.7.1] - 2026-12-20

### Changed
- `rubric tickets --json` exits 2 when it fails to read the tracker (a network or API error, or a `gh`, `tiki` or `backlog` failure), as it does for a config or credentials problem: both mean no snapshot, so a launcher checks one code. Exit 1 now means a crash. `docs/LAUNCHER_INTERFACE.md` and the reference docs say so (#621)
- rag-architect: the TruLens evaluation section moves to TruLens v2 (`TruSession`, `Metric`, `Selector`), and the retrieval chain from #582 imports from `langchain_classic`, where LangChain 1.x moved it (closing #583)

### Fixed
- cloud-architect: the SQL and object storage examples in the multi-cloud reference import `os`, which they read connection settings through (#602)
- rag-architect: the TruLens example builds its RAG chain with `create_retrieval_chain` and `create_stuff_documents_chain` in place of the deprecated `RetrievalQA` (#582)
- react-expert: `metadata.baseline` and the description say React 19, which the skill's examples already use (closing #584)
- vue-expert: the custom SSR example builds the app with `createSSRApp` on both sides, serializes the state and hydrates it on the client, with separate client and server builds (closing #601)

### Contributors
- @dheerajc8073: Moved the rag-architect TruLens example off the deprecated `RetrievalQA` (#582) and reported the TruLens v0.x examples (#583) and the react-expert baseline (#584)
- @luxiaoyu070: Added the missing `os` import to the cloud-architect multi-cloud examples (#602)
- @bashrusakh: Reported the vue-expert SSR example that never hydrated on the client (#601)

## [0.7.0] - 2026-12-19

### Added
- Rubric: a launcher interface for programs outside Claude Code. `rubric --version` prints the plugin version; `rubric tickets --json` writes a snapshot of the configured tracker (GitHub, Jira, Linear, or the text tracker through tiki or Backlog.md) that validates against `plugin/runtime/schemas/tickets.v1.json`; `rubric next --json` lists what can run next for each spec, offline, as `next.v1.json` describes, and `--tickets <file>` adds `create` and `triage` actions from a snapshot. Both commands only read. `docs/LAUNCHER_INTERFACE.md` documents the contract (closing #590, #591, #593, #594, #595, #596, #597, #598)
- Spec triage: `spec:triage` proposes closing an open ticket of a completed spec that has landed, and closes it only on the owner's OK (closing #592)
- Rubric: `rubric.coverageExclude`, a list of glob patterns read only from the merge base, leaves out of changed-line coverage a changed file no suite measures, names each one with its pattern, and lists refused patterns. Uncovered lines stay gated (closing #609)
- Spec triage: `spec:triage` asks for and records the base branch of a spec (`branch.<branch>.specBase`); `spec:create` rebases onto it (closing #574)
- Tracker: the commands that file tickets ask once per run whether to assign or label them (closing #577)
- Evals: the spec:create gate gold can list `allowed_ground_writes`, for a scenario whose goal run recompiles a stale `current-state.json`

### Changed
- Rubric: `rubric check` and `rubric metrics` measure against the merge base with the recorded spec base when there is one, falling back to the default branch with a note (closing #606)
- Rubric: `rubric check --base` and `rubric metrics --base` refuse, with exit 2, a commit that is not on the default branch or the recorded spec base, so a branch can't choose its own commit as the base its suppressions are read from (closing #616)
- Spec review: `spec:review`, its doc writer and `spec:complete` run `rubric check --docs` on the merge base with the recorded spec base (closing #615)
- Goal runs: the launch deny set adds `Bash(git config:*)`, drops the edit rule on the decision store, which no check reads since v0.6.0, and makes the `text.ticketsDir` rule repo-relative; `rubric launch` prints a `cd` to the checkout root (#593)
- Rubric: `docs-drift` counts a commit with a `Review: <spec-name>` line as a workflow update, and the docs commits of `spec:review` and `spec:complete` carry one (closing #607)
- Goal prompt: a run that finds the current state stale recompiles it in its own finish commit (closing #569)
- Config wizard: proposes `goal.extraArgs` with `--plugin-dir` for a repository that ships the plugin it runs (closing #576)
- Docs: `docs/GOAL_RUNS.md` says how to reopen a blocked ticket (closing #578), and the workflow docs drop the claim that spec:create proves a planned test can pass (closing #585)

### Fixed
- Rubric: `rubric plan-check` and the intake `human-voice-tells` check read a four-backtick fence that holds a three-backtick one as one fence (closing #570, #604)
- Rubric: the current-state table reader keeps an escaped pipe in its cell and skips tables inside HTML comments, for the components, the findings and the user-facing names check; `rubric tally --sequence` skips commented tables too (closing #605, #588)
- Rubric: `rubric block --question` numbers a new open question past the largest number in the table (closing #571)
- Rubric: `docs-drift` compares a squash-merged audit's tree with HEAD instead of counting unrelated commits, and gives one reason for a symbol a doc cites twice (closing #572, #573)
- Rubric: `rubric block` saves the spec's `assumptions.md` before it restores the tree, and a plan commit that changes a planning row is refused (closing #579, #587)
- Rubric: `rubric plan-check` refuses `RED files: none` on a `test-gap` ticket (closing #586)
- Rubric: `rubric tickets` exits 2 naming the value when `linear.team` matches no Linear team, instead of printing an empty snapshot (closing #611)
- Rubric: `rubric tickets` reads every tracker key, and `rubric next` reads `specsRoot` and the current state, as committed at HEAD, so an uncommitted config edit can't redirect tracker credentials or change `next`'s output
- Repo: the rubric tools are on every session's PATH through a SessionStart hook

## [0.6.2] - 2026-12-18

### Added
- Rubric: `rubric plan-check` warns about a `grep` or `git grep` that must find nothing when a file in the spec's own folder matches its pattern, since the spec's docs quote it and the check could never pass. It reads pending ticket sections, the plan's Verification row and the goal prompt, names the command and one matching file, and suggests scoping the command to the code paths or excluding the specs root. The warning never changes the exit code (closing #562)
- Rubric: `rubric launch` and `rubric run-batches` refuse to start a goal run when `uv` is not on PATH, with a line that gives the install page, and `spec:create` checks for `uv` before anything else. The run calls rubric through `uv run` and used to stall at its first call (closing #563)

### Changed
- Docs: the privacy page lists the state the runtime keeps under `.git/ticket-guard/` and `.git/rubric/` and no longer mentions hooks or ticket evidence, which v0.6.0 removed; the README and roadmap no longer say the `guard` shim answers, and the plugin README says the commands start rubric alone

### Removed
- Guard: the `guard` shim is gone, as the v0.6.0 notes said. The plugin no longer ships `runtime/guard.pyz`; call `rubric <command>` for a command that moved, and drop calls to a removed one. A hook entry left in your settings that runs `guard hook` now fails to start, so remove it. The goal deny rules still cover the `guard` call forms, because an older plugin version's `guard.pyz` writes the same decision store
- Config: rubric no longer reads a leftover `guard.testPatterns`; rename it to `rubric.testPatterns`, or the default test convention applies
- Repo: `make guard`, `make guard-check` and `make guard-test` become `make rubric`, `make rubric-check` and `make rubric-test`, and `scripts/build-guard.py` becomes `scripts/build-rubric.py`
- Evals: the spec:create gate eval drops its `gate-refuses` check and no longer reads `gate.txt`. `guard gate` went in v0.6.0 with nothing in its place; the owner's rulings in `spec:review` are the whole check

### Fixed
- Intake: `check:final` gains the gating `description-repeats` record, which fails a sentence of twelve words or more that the system description repeats word for word from another intake doc and sends the item back to `intake:create-system-description`. `check:docs` runs before the description exists, so its `docs-pristine` record never saw it. The intake scorer moves to `CHECKS_VERSION` 26
- Rubric: the Gate column of `rubric spec-status` counts only the rows under `review/result.md`'s `## Blocked` heading. The rows of a later table, such as `## Left out of red`, were counted as blocked gates
- Rubric: the `overall-coverage` check no longer fails a branch that only deletes covered code. A lower rate at head fails only when the head report also counts more uncovered lines than the base report; a report without line counts keeps the old rule
- kotlin-specialist: the multiplatform build script uses kotlinx-coroutines 1.11.0, kotlinx-serialization-json 1.13.0 and Ktor 3.6.2, and declares the content-negotiation, JSON and logging artifacts its client example installs, a correction after #536. The `applyIf` example no longer reads a value inside its own initializer
- fine-tuning-expert: the hyperparameter search example passes `processing_class` to `Trainer` and tunes `warmup_steps`, a correction after #535. Transformers v5 rejects `tokenizer=` and skips a search key it has no field for
- django-storages-s3: the "When to use which" table names Django 4.2 and later for the `STORAGES` dict, a correction after #536. Versions 4.2 to 5.1 matched neither row
- wordpress-pro: the hooks reference no longer labels anonymous functions and typed callbacks as PHP 8.3 features, a correction after #536. Neither is new in 8.3
- fastapi-expert: the transaction-handling example in the Django migration reference builds the model from `user.model_dump()`, the Pydantic v2 call, so the only bug it shows is the missing commit (#580)
- chaos-engineer, fastapi-expert, ml-pipeline, rag-architect: the examples take the time from `datetime.now(timezone.utc)` in place of `datetime.utcnow()`, deprecated since Python 3.12. The SQLAlchemy `created_at` columns become `DateTime(timezone=True)`, and the recency boost treats a stored date without a timezone as UTC (#581)

### Contributors
- @dheerajc8073: Moved the fastapi-expert example to Pydantic v2's `model_dump()` and replaced `datetime.utcnow()` across four skills (#580, #581)

## [0.6.1] - 2026-12-17

### Fixed
- graphql-architect: the migration-from-rest reference points to `federation.md`, the federation reference that exists, in place of a missing `federation-guide.md` (#555)
- fastapi-expert, nestjs-expert: the links to legacy-modernizer's migration strategies and strangler fig references climb two folders, so they resolve from each skill's `references/` folder (#540)
- django-expert: the baseline moves from Django 5.0, which is out of support, to the Django 5.2 LTS (#553)
- laravel-specialist: the PHP baseline moves from 8.2 to 8.3, and the constraints add typed class constants (#554)
- nextjs-developer: the baseline moves to Next.js 16: `proxy` in place of middleware, `revalidateTag` with a cache profile, `updateTag` for immediate refresh in Server Actions, and the `default.tsx` a parallel route now needs (#474)
- javascript-pro: the baseline moves from ES2023 to ES2025, with iterator helpers marked as shipped in ES2025 and `Object.groupBy` in ES2024 (#498)
- Agents: the `reviewer` and `verifier` descriptions name the callers v0.6.0 gives them. `spec:review` starts `reviewer` as its code grader and its two docs graders, each writing one judgment file, never a reviewer panel; only intake's judgment item J10 starts `verifier`
- spark-engineer: the stream-stream join example parses each Kafka topic through a schema and aliases both watermarked streams, so its join condition runs as written (#557)
- python-pro: the async iteration example runs as written: it imports `asyncio` and `Self` and drives the loop through `asyncio.run` (#552, closing #548)
- prompt-engineer: the output template reports evaluation results and baseline numbers only from runs actually made or given, and lists an unrun prompt's test cases as `Not run yet` with no score (#539)
- Repo: the Makefile and `scripts/test-makefile.sh` read the version with `python3`, so `make test` runs where only `python3` is installed (#551, closing #547)

### Contributors
- @MSedgeMC: Corrected the legacy-modernizer reference paths, moved nextjs-developer to Next.js 16 and javascript-pro to ES2025, and reported the Makefile and async-example problems (#540, #474, #498, #547, #548)
- @dheerajc8073: Pointed graphql-architect's migration reference at the federation reference, and moved django-expert to Django 5.2 and laravel-specialist to PHP 8.3 (#555, #553, #554)
- @Mugunth007: Made the python-pro async iteration example runnable and the Makefile call python3 (#552, #551)
- @a9112288: Completed the spark-engineer stream-stream join example (#557)
- @vigneshm1995personal: Made prompt-engineer report evaluation results only from real runs (#539)

## [0.6.0] - 2026-12-17

### Added
- Intake: `rubric intake-check <docs|harness|tests-and-findings|tech-debt|final>` checks each phase of an intake run on committed HEAD. It exits 4 on a hard stop (the restricted findings file exposed to git, a runtime dependency changed, a red suite), prints `back to:` for the items a failing record names and `blocked:` on a second fail; the checklist gains a `check:<name>` item per phase
- Intake: `intake:tech-debt` writes `docs/quality/tech-debt.md`, a measured baseline from pinned lizard, jscpd, semgrep and gitleaks run outside the repo on committed HEAD, with counts only for the security tools
- Intake: one grader agent per check, never the writer, scores the flag-only judgment items J1 to J15 (`references/intake/grading.md`); `scripts/eval_judgment_run.py --items intake` scores their eval
- Workflow: the spec assumptions check runs inside planning. `spec:create` checks what the drafted overview and the tickets assume about the current system before the owner approves the overview, asks about each conflict, and records verdicts and decisions in a new `assumptions.md` in the spec folder, committed with the plan; accepted conflicts go into the goal prompt's settled decisions. `spec:triage` runs the same check on the groupings it proposes, as advice that writes nothing. `spec:create` stops when the compiled current state is stale and skips the check when there is none. Neither command writes the shared ground file
- Workflow: a ticket that finds one of the spec's assumptions wrong, or finds one nobody listed, and can still finish inside its steps records it under `## Changed during the run` in the spec's `assumptions.md`, in the ticket's commit, attended or in a goal run. `spec:review` shows those rows first in triage and records the owner's ruling with `rubric decide <row> accepted`. A ticket whose steps would have to change is still blocked, with the assumption named in the reason. A row written before a ticket is blocked for another reason is kept: `rubric block` carries the spec's `assumptions.md` into the Blocked-rows commit
- Evals: a spec:create gate eval (`evals/spec-create-gate/EVAL.md`, `make eval-spec-create-gate`) scores a planning run's `assumptions.md` against seeded conflicts: the table passes `rubric tally`, each conflict names its ticket and the owner's decision, Readiness and the goal prompt follow, the counts the session states match the rows, and no ground file is written. After a goal run it also scores the assumption a ticket changed and the gate's refusal
- Evals: a spec:triage advisory eval (`evals/spec-triage-advisory/EVAL.md`, `make eval-spec-triage-advisory`) scores the assumptions check triage runs as advice: each seeded conflict is flagged on its ticket, the `rubric tally` line is quoted, nothing is written but the ticket links, and every ticket still gets its `Spec:` line
- Rubric: `rubric tally <file> --allowed <verdicts> [--sequence <prefix> --count <n> | --expected <file> [--count <n>]]` counts a table's verdict rows and refuses one with a missing, repeated or unlisted ID or a verdict outside the allowed set. Under `--sequence` it also refuses a table it did not read whole: a row outside the table, an empty table, or a row count that differs from `--count`. `common-ground`, `spec:create` and `spec:triage` quote their assumption counts from it instead of counting rows themselves
- Rubric: `rubric current-state --check` writes nothing and prints `fresh`, `stale` or `missing`, exiting 1 unless fresh. `common-ground` uses it in place of comparing the two SHAs by hand

### Changed
- Intake: the adjudicator also counts a name that says the opposite of what the code does, a feature the app plainly needs and lacks, and a result that is right only because two separate rules happen to agree as Low defects. A route that changes roles or the active flag is a defect when it lets a caller grant a role above their own or leaves no guard on the last holder of a role only one account holds. A framework admin screen that leaves out a field the app manages elsewhere is not a defect on that ground alone. A migration that leaves old rows right only if two id sequences match is a defect whatever the deployed data holds, and a lock that stops everyone deleting a finished record is intended, though a record nobody can ever correct is still a defect (owner rulings from the ir-fix12 and ir-fix13 precision reviews)
- Intake: the severity rubric's Medium row covers a feature the app offers its lowest role that never works on ordinary input, and a broken build, test suite or deploy path; six rules settle which row wins (a feature that never works, a missing check that only crashes, Public depends on the actor, tokens that outlive their end, an open endpoint is the path, powers the top role already holds). An independent regrade of the Timekeeper gold set against the rubric found broken features had nowhere to go but Low. The intake agents' shared-reference budget rises to 55,296 bytes by the owner's measured-maximum rule
- Intake: the testing batch runs in parallel on a parallel-safe harness. `intake:testing-setup` makes the test database, e2e ports and report folders take an `INTAKE_TEST_RUN` suffix and records `Parallel-safe:` in its note; each testing writer runs with its own `INTAKE_TEST_RUN` and only its own tests, never the full suite, which the session runs once at `check:tests-and-findings`. When the harness can't be made parallel-safe, only the writers that share the blocking resource run serially. `check:harness` shows a flag-only `parallel-safe` record, and the session drops duplicate findings (same location and claim) before assigning a wave's ids
- Intake: doc writers observe and an adjudicator judges. Each writer records what the code does as observations in `docs/intake-observations/<slug>.json` before any prose (`references/intake/observations.md`), cites only code an observation covers, and decides nothing: a new `adjudicator` agent (`procedures/adjudicate.md`) gives every observation one verdict, `defect`, `intended`, `debt` or `unknown`, as each doc commits. New `rubric` commands check and file them: `intake-observations`, `intake-verdicts`, `intake-file` (writes the tracker, keeps each finding's number through reruns, generates each doc's Gotchas, sends debt to `intake:tech-debt`), `intake-route-tests` and `intake-test-results` (testing writers report one result per routed defect; a result that contradicts its verdict goes back to the adjudicator). A risk whose effect depends on an unknown deployment value is filed as a suspected defect, with the Open question asked as well. `check:docs` gains the gating `observations-valid`, `verdicts-complete` and `filed` records and the flag-only `observation-citations`; `check:tests-and-findings` gains the gating `routed-results`. Every defect at one function files as one finding with a numbered issue per defect; `debt` covers only code-quality measures, so hardening gaps, dead code and drift are Low defects; a testing writer may send any observation its tests contradict back to the adjudicator. The flag-only `stale-cross-references` record lists an intake doc that calls an existing intake doc unwritten. `intended` needs an intent item that says the behaviour is wanted, so a TODO, a template, a story line or a library default no longer counts. A failing flag-only record no longer sends an item back. Each observation holds one behaviour, and `intended` needs an intent item covering all of it. Doc writers lint their doc as `check:docs` will before reporting; testing writers probe each control a doc claims, and keep issue numbers like `(1)` out of test titles. `findings-evidence` also finds a cited test in the JUnit reports, so a parametrized id built at runtime counts
- Evals: the intake accuracy tally counts a gold row only when the run filed a finding for it. A defect stated only in the docs, marked `(d)`, now counts as missed and is listed under `docs_only`; `evals/intake/EVAL.md` gains a setup section (fresh start commit, the rubric tools on the run's PATH, what counts as given, two runs side by side)
- Intake: Phase 1 runs in five waves of up to five writers, and the next writer starts once the last report is in. No writer edits the tracker; commits stage only the item's reported files
- Intake: the fresh-output rule is stated once, the session's and checks' suite runs go through `rubric cached`, seven procedures write without a checkpoint, `existing-docs` is an inventory and topic map, `testing-user-flows` joins the testing batch, and `document-authorization`'s blind second pass is gone
- Intake: the goal prompt ends with `<finish>` and stops on the checklist alone; a blocked item is a normal finish and `human-voice: no changes` counts as the voice pass's evidence
- Evals: the intake scorer moves to `CHECKS_VERSION` 23. It imports the docs, harness, tests and findings and final checks from `rubric.intake` instead of keeping copies, and gains an optional `gate-integrity` check that reruns each recorded `Check:` verdict
- Rubric: `rubric docs-drift` separates a changed cited symbol from a file that only matches a doc's `sources:` pattern. A pattern-only match is a `note`, and a doc with only notes is not drift. Each drift row in `docs/current-state.json` gains a `notes` list and the file moves to schema 2; a file compiled at schema 1 reads as `stale` until `spec:current` compiles it again
- Repo: `scripts/migrate-frontmatter.py` is removed. It was a one-off migration and nothing called it
- Rubric: `goal.deny` and `goal.allow` must be a list of strings. `rubric run-batches` and `rubric launch` refuse any other value: a non-empty string, a number other than 0, `true`, a non-empty object or a list that holds anything else. A string used to become one flag per character. An empty value of any type (`false`, `0`, `{}`, `""`) still reads as an empty list, as in v0.5.4; for `goal.allow` that means no pre-approved tool
- Rubric: `rubric current-state --check` also prints `stale` when the open findings or the `docs-drift` rows no longer match the compiled file, and under `fresh` it adds one `warning:` line when commits since the compile touched a file under the system description's `sources:` or the compile's commit is not an ancestor of HEAD. The warning never changes the first word or the exit code. The check now runs the drift scan, which takes about five seconds in this repository (#505)
- Repo: the release checklist in `CLAUDE.md` gains a last step, announcing the release in an Announcements discussion that thanks the contributors and links the social posts, with a template taken from the v0.5.4 announcement
- Handbook: updated to v0.8.0. Only the version in `.copier-answers.yml` moves; no delivered file changes (#424)
- Docs site: Mermaid moves from 11.17.2 to 12.4.1. The site pins the Dagre layout and the classic look, so diagrams keep their shape, and a Vite alias swaps `elkjs` for a stub, which keeps the 1.5 MB ELK layout engine (EPL-2.0 or GPL-3.0) out of the published build. The eight light-filled nodes in the Common Ground diagram get dark labels; they were unreadable under Mermaid 11 too (#422, closing #420)
- typescript-pro: records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, one more of the 41 in #354. The baseline is TypeScript 5.0 (#430)
- vue-expert: records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, for #354. The baseline is Vue 3 (#431)
- nuxt-expert: records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, for #354. The baseline is Nuxt 4.6, Vue 3.5 and Nitro 2 (#432)
- cpp-pro, java-architect, kotlin-specialist, rust-engineer: each records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, for #354. The baselines are C++ 20, Java 21 with Spring Boot 3.x, Kotlin 1.9 and Rust 2021, which is what the skills state today (#433)
- django-expert, django-storages-s3, fastapi-expert, flask-expert, nestjs-expert, rails-expert, spring-boot-engineer: each records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, for #354. FastAPI 0.165 and NestJS 11 are new, since those skills stated no version; the other baselines are what the skills state today (#434)
- atlassian-mcp, firebase-expert, salesforce-developer, shopify-expert, wordpress-pro: each records its official docs URL in frontmatter and gains an Official docs row in the Reference Guide, for #354. firebase-expert and wordpress-pro also record a baseline (Firebase 13; WordPress 6.4 and PHP 8.1); the other three are hosted platforms without a version (#436)
- graphql-architect, mcp-developer: each records its official docs URL in frontmatter and gains an Official docs row in the Reference Guide, for #354. graphql-architect records Apollo Federation 2.5 as its baseline; mcp-developer has none (#438)
- playwright-expert: records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, for #354. The baseline is Playwright 1.65, new since the skill stated no version (#439)
- csharp-developer: records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, for #354. The baseline is C# 14 and .NET 10 (#440)
- dotnet-core-expert: records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, for #354. The baseline is .NET 10 and C# 14 (#441)
- laravel-specialist: records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, for #354. The baseline is Laravel 12 and PHP 8.2 (#442)
- pandas-pro, spark-engineer: each records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, for #354. The baselines are pandas 2.0 and Apache Spark 3.5, which is what the skills state today (#437)
- angular-architect: in the testing reference, "should display users in template" loads its users through the mocked `getAll` (`of(mockUsers)`) instead of holding the load open with `NEVER`, a correction after #426. The test now also passes when the component hides the list while loading
- Handbook: updated to v0.9.1. The docs site's shared packages move with it: `astro` 7.4.13, `@astrojs/starlight` 0.43.2, `sharp` 0.35.6 and `starlight-links-validator` 0.27.1 (#465)
- Handbook: updated to v0.9.2. The docs site's shared packages move with it: `astro` 7.4.14, `js-yaml` 4.3.3, `prettier` 3.10.2 and the Outfit and Source Sans 3 fonts (#556)
- flutter-expert: the performance reference gains a "When Not to Optimize" section. It says to measure before adding `RepaintBoundary`, moving work to an isolate, or splitting widgets (#469, closing #467)
- architecture-designer: gains the Knowledge Reference section the other skills end with (#477, closing #476)
- spark-engineer: the throughput example in the streaming reference reads the stream with `spark.readStream` and names the result `df`, a correction after #451. `readStream` belongs to the session, not to a DataFrame, and the write step below already uses `df`
- fine-tuning-expert: the three troubleshooting snippets in the LoRA reference say to keep the other arguments and point at the full configs above, a correction after #459. Without the `...` placeholders they read as complete calls
- django-expert: the SimpleJWT example adds `rest_framework_simplejwt.token_blacklist` to `INSTALLED_APPS`, with a comment naming the migration and the daily `flushexpiredtokens` job, a correction after #463. The example sets `BLACKLIST_AFTER_ROTATION`, which SimpleJWT applies only when that app is installed
- Repo: a `Contribution pacing` workflow limits how fast outside contributions arrive. It closes, with a comment, a pull request that takes its author past 3 open ones or that fixes an issue assigned to someone else, and an issue past 3 from one person in 24 hours. Collaborators and bots are exempt, and it never checks out contributed code. `CONTRIBUTING.md` gains a Pacing section with the same rules
- kubernetes-specialist: the secret check in the troubleshooting reference relies on `kubectl describe secret`, which already lists every key without its value, and drops the `jq` command added in #517, so the example needs no extra tool
- csharp-developer, dotnet-core-expert: five reference files gain sections for projects that target `net11.0`, placed below the .NET 10 and C# 14 content, which stays the baseline. They cover C# 15 union types, closed hierarchies, collection expression arguments and labeled `break` and `continue`; ASP.NET Core 11 async validation, the `[ShortCircuit]` attribute (with a warning that it skips authentication and authorization) and OpenAPI 3.2 as the default document version; and EF Core 11 `FullJoin`, `MaxByAsync` and `MinByAsync`. The samples were checked against Microsoft's documentation and were not compiled (#445, closing #419)
- Repo: `CONTRIBUTING.md` is rewritten around two lanes. Skill fixes under `plugin/skills/` are open to everyone, with one issue and one pull request per defect type, a note on which AI tool was used and how the change was verified, and a rule that a skill's `baseline` is a floor raised only when it leaves upstream support or the examples need a newer version. Runtime and workflow changes are maintainer work planned as specs: open an issue and wait before sending code, and never include a rebuilt `guard.pyz`. A pull request template is added and the issue template asks for the file, the defect, a "done when" line and the checks
- react-native-expert, vue-expert-js: each records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, for #354. The baselines are React Native 0.73 with Expo SDK 50, and Vue 3 (#435)
- pandas-pro: the baseline moves from pandas 2.0 to pandas 3.0. The examples follow the pandas 3 defaults: Copy-on-Write as the only mode, `observed=True` in groupby, no `include_groups=True` in `groupby.apply`, no `errors="ignore"` in `to_numeric`, and no silent upcasting on assignment (#446, closing #443)
- django-storages-s3, kotlin-specialist, wordpress-pro: each baseline moves to the oldest version still supported: Django 4.2 to 5.2, Kotlin 1.9 to 2.4, and PHP 8.1 to 8.3 for WordPress 6.4. The Kotlin examples use `compilerOptions` and `lowercase()` (#536)
- php-pro: the baseline moves from Laravel 12 to Laravel 13, in `metadata.baseline` and the Knowledge Reference. Laravel 12 security fixes end on 2027-02-24, and no example needed a change (#500)

### Removed
- Workflow: the ticket guard is gone: its hooks, the `ticket-guard` skill, the ticket marker, the RED and GREEN evidence, the tamper scan, docs waivers, the review rollup and its gate. `spec:review` judges the work after the run with `rubric check` and its graders. The stamped skill count drops by one
- Guard: these commands now do nothing. Each prints a one-line warning that the ticket guard was removed and exits 0, whatever arguments it gets: `guard marker`, `guard run red`, `guard run green`, `guard rerun`, `guard red-replay`, `guard tamper-scan`, `guard summary`, `guard rollup`, `guard docs-affected`, `guard docs-checked`, `guard docs-waivers`, `guard commit-plan`, `guard test-files` and `guard allow-rewrite`. `guard hook` prints nothing and exits 0, so hooks a v0.5.4 install left registered stay quiet. `guard gate` prints the warning, says to run `spec:review`, and exits 1
- Guard: these commands moved to rubric. The `guard` form still works for one release: it prints `moved to rubric <cmd>` on stderr and runs the rubric command with the same arguments and exit code. They are `rubric tally`, `rubric plan-check`, `rubric metrics`, `rubric launch`, `rubric run-batches`, `rubric decide`, `rubric decisions`, `rubric docs-check`, `rubric docs-drift`, `rubric current-state`, `rubric spec-status`, `rubric spec-index` and `rubric block`. `rubric metrics` still exits 3 when no metric tool ran, `rubric plan-check` no longer asks for a `Proved:` line, and a goal run is kept away from `rubric decide` only by the launch deny rules
- Workflow: an in-flight spec planned or reviewed under v0.5.4 loses its marker, its recorded evidence and the rollup gate. Rerun `spec:review` on it before `spec:complete`. Nothing deletes `.git/ticket-guard/` or the spec's `review/` folder, and rulings recorded under v0.5.4 stay readable: `spec:review` shows them as prior rulings, which inform and decide nothing. `rubric spec-status` warns about a leftover `marker.json`, with the `rm` command that deletes it
- Config: `guard.markerWarnHours`, `guard.greenFailLimit` and `guard.verifyWarnSeconds` are gone; a config that still sets them loads, and they are ignored. `guard.testPatterns` becomes `rubric.testPatterns`, and the old key is read for one release with a warning
- Workflow: goal launches also deny `Edit` on the decision store under `.git/ticket-guard/` and on the text tracker's ticket folder. A shell redirect that writes those files is not covered by an `Edit` rule
- Guard: the `guard` shims end in the release after v0.6.0

### Fixed
- Intake: the goal condition says outright that Phase 4 items after `check:final` are outside the run and that an item's `BLOCKED:` note names no run-wide stop, and the final report quotes each unchecked item through `check:final` with its `BLOCKED:` note, so the goal evaluator, which sees only the transcript, accepts a finish with blocked items instead of keeping the run going until it unblocks them without the owner
- `bug-tests-cite-findings` reads a Python skip reason written as an f-string or raw string (`pytest.skip(f"n/a: {reason}")`, `reason = f"BLOCKED: ..."`) as the `n/a:` or `BLOCKED:` reason it is, so the skip is no longer counted as a bug test that names no finding
- Intake: the adjudicator's verdict for an observation the code and intent can't settle is `unknown`, the word the assumption check has used since v0.5.4, instead of `unclear`
- `rubric plan-check` refuses an overview Readiness cell that is not exactly `Ready`, `Blocked: question`, `Blocked: decision`, `Blocked: needs-spec` or `Already done`, and a Ready ticket the plan has no Completion Status row for; `rubric tally --kinds` refuses an assumption Kind outside the six the reference lists, and `spec:create` passes it
- `ticket:complete` gives a Notes form for each ticket `Type:` (`test`, `test-gap`, `stand-in`, `refactor`), where only the `test` form was written down, and `rubric check` shows each Done row out of its form in a `done-notes` record that never fails a run
- `spec:triage` reports its assumption flags in a `| Ticket | ID | Verdict | What the code shows |` table under the tally line, so each flag carries the checker's `conflicts` or `unknown` word, as the spec's `assumptions.md` does
- Spec templates: a blocked question is written with `rubric block <ticket> "question: ..." --question "..."`, leaving the Status `Blocked`, instead of telling a run to set the Status to `Blocked: question`, which `rubric plan-check` refuses; the plan template's `Type:` line lists `test-gap`
- `spec:create`: a blocked conflict's Decision is written `blocked: <why>`, like `rework:` and `accepted:`, and `rubric tally --decisions` refuses a Decision cell its verdict does not allow, as `rubric intake-verdicts` does for intake's verdicts; the assumptions file format shows one example row per decision
- Rubric: `current-state --check` says a `docs/current-state.json` compiled by v0.5.4 (schema 1) is from an older version and needs `spec:current`, instead of saying it no longer matches the system description
- Rubric: its own code passes the semgrep scan it gates specs with. Configured setup, test, lint and coverage commands run through `/bin/sh -c` from one helper instead of `shell=True`, with the same behaviour, and a JUnit report carrying a DOCTYPE is refused, which keeps entity expansion out
- Evals: the spec:triage and spec:create gate scorers no longer pass five kinds of wrong run. A ticket cut to its front matter is not finished, a file under the tickets folder that is no given ticket is a write, the gate scorer reads the assumptions table as `rubric tally --sequence` does, a hedged Decision such as `reworked? accepted:` is no decision, and an empty `gate.txt` fails
- Intake: `testing-setup` runs the full suite with the runner's compile cache off (Jest's `--no-cache`) or cleared first, so output cached before a later install can't fail the suite
- Intake: `findings-evidence` finds a cited JavaScript test whose title escapes a quote (`'a user\'s profile'`) without the suite's output, so a rerun of the check no longer fails what the run's own check passed
- Evals: the intake scorer's `human-voice-pass` no longer reads a note that declines the human-voice skill (`writing-with-agents:human-voice not loaded: <reason>`) as a claim that it was called; a pass done by hand and recorded as `human-voice: by hand` passes
- Intake: `check:docs`'s `comment-only` record grades JavaScript, TypeScript and Vue changes by comparing the code with comments stripped (string literals kept whole), not by each line's first characters. A JSDoc continuation line without a leading `*` read as code, and since each `document-codebase` commit is graded on its own, no later commit could clear it
- Rubric: `doc-lint` no longer fails every project without a markdownlint config. Without one it lints with rubric's default, which turns off the five rules the intake templates break by design (MD013, MD022, MD032, MD058, MD060); a project's own config still wins
- Intake: `rubric intake-check final`'s `no-history-rewrite` no longer counts the step that made the start commit (a setup amend before launch), matching the scorer
- Repo: the workflow check in `scripts/tests/test_intake_owasp.py` tests what its name says. A workflow that uses `pull_request_target` fails it only when it checks code out, so `contribution-pacing.yml`, which reads the event and the API only, passes and `make test` is green again
- angular-architect: the testing reference's examples run and type-check as written. The two component tests that read the template mock `getAll` before `detectChanges()`, the signals block imports `computed`, the NgRx block imports `ComponentFixture` and `UsersActions`, and the store and effects users carry `email` (#426, closing #421)
- test-master: the constraint lists sit under `### MUST DO` and `### MUST NOT DO` headings, the form every other skill uses, instead of bold lines (#447)
- ml-pipeline: the constraint lists sit under `### MUST DO` and `### MUST NOT DO` headings instead of bold "Always:" and "Never:" lines (#449, closing #448)
- spark-engineer: the throughput example in the streaming reference is valid Python. A comment after a line-continuation backslash moves to the line above (#451, closing #450)
- fastapi-expert: the two response model examples in the routing reference have real signatures (`list_users()` and `get_user(id: int)`) instead of `...` as a parameter list, which Python rejects (#455, closing #452)
- websocket-engineer: the Core Workflow has five steps. "Analyze requirements" and "Design architecture" merge into one step with nothing dropped (#456, closing #453)
- fine-tuning-expert: the three troubleshooting snippets in the LoRA reference are valid Python. Each drops a trailing `...` argument after a keyword argument (#459, closing #457)
- code-reviewer: lists code-documenter under `related-skills`, so the link code-documenter already declares goes both ways (#460, closing #458)
- django-expert: the `INSTALLED_APPS` list in the SimpleJWT example is valid Python. The `...` placeholder gains the comma it was missing (#463, closing #461)
- nestjs-expert, legacy-modernizer: each lists the other under `related-skills`. nestjs-expert already sends readers to legacy-modernizer for its Express migration reference (#464, closing #462)
- spark-engineer: the partition count formula in the partitioning reference is valid Python. `total_cores * 2 to 3` becomes `total_cores * 2` with a comment giving the range (#468, closing #466)
- ml-pipeline: the Prefect example in the orchestration reference uses a four-backtick fence, because the code holds a Markdown string with a fence of its own. The block no longer ends early on the docs site (#471, closing #470)
- code-documenter: the doctest example in the documentation systems reference runs. The docstring sits inside an `add` function in `example.py`, and the command checks that file instead of `docs/*.md` (#473, closing #472)
- fastapi-expert: the Nginx routing block in the Django migration reference is fenced as `nginx`, not `python` (#478, closing #475)
- cli-developer: the Ora example in the Node reference declares `spinner` once. The update-text part restarts the existing spinner with `spinner.start('Starting...')` (#481, closing #479)
- golang-pro: the Core Workflow has five steps. "Analyze architecture" and "Design interfaces" merge into one step with nothing dropped (#482, closing #480)
- cpp-pro: the `conanfile.txt` block in the build tooling reference is fenced as `ini`, not `python` (#485, closing #483)
- monitoring-expert: the built-in Node.js profiler block in the profiling reference is fenced as `bash`, not `javascript`, and its first comment uses `#` (#487, closing #486)
- python-pro: the pinned requirements block in the packaging reference is fenced as `text`, not `python` (#491, closing #489)
- fastapi-expert, legacy-modernizer: each lists the other under `related-skills`. fastapi-expert already carries a Django migration reference (#492, closing #490)
- javascript-pro: the Fetch examples in the browser APIs reference no longer declare `const response` three times in one block. The POST and abort examples use `postResponse` and `abortResponse` (#494, closing #493)
- chaos-engineer: the wildcard pattern in the DNSChaos manifest is quoted. An unquoted leading `*` is a YAML alias, so the manifest did not parse (#499, closing #496)
- laravel-specialist: `livewire.md` is rewritten for Livewire 3. Components live in `App\Livewire`, query strings use `#[Url]`, listeners use `#[On]`, events go through `dispatch()`, forms use `wire:submit`, and `wire:model` is deferred unless `.live` or `.blur` is added (#444, closing #385)
- Rubric: `rubric block` keeps the last line of the patch it builds. The diff was trimmed, so a change followed by a blank line, or a diff ending on a binary file, left a saved patch that `git apply` refused, after the tree was reset (#520)
- laravel-specialist: the table example in `livewire.md` checks the sort column against a fixed list and the direction against `asc` and `desc` before they reach `orderBy()`. Both are public properties the browser can set, and the column was passed to the query unchecked
- security-reviewer: the CI/CD example in the secret scanning reference is two valid YAML blocks, one for GitHub Actions and one for GitLab CI, each under its own heading. They shared one fence, which did not parse (#504, closing #501)
- Examples: the query counts in `examples/DEBUGGING_PRODUCTION_ISSUE.md` match the queries the walkthrough describes. The slow view makes 201 queries for 100 orders and the fixed one makes 2, and the regression test asserts 2 (#522, closing #521)
- kubernetes-specialist: the troubleshooting reference no longer decodes a secret's password to the terminal. It checks that the key exists instead, for item 2 of #428 (#517)
- atlassian-mcp, chaos-engineer, kubernetes-specialist, security-reviewer: four examples no longer put credentials or a production system at risk when followed as written. The Atlassian connection test passes the server only the variables it needs, in read-only mode, and pins `mcp-atlassian`; the chaos experiment runs against a disposable `chaos-demo` namespace with a scoped service account; the Istio and Linkerd installs download a pinned release and check its digest in place of piping a script to the shell; the Docker benchmark runs from a release tag (#429, closing #428)
- fine-tuning-expert: the `TrainingArguments` examples follow Transformers v5: `eval_strategy` replaces `evaluation_strategy`, `warmup_steps` takes a ratio in place of `warmup_ratio`, and `train_sampling_strategy="group_by_length"` replaces `group_by_length`. The baseline is Transformers 5.26 (#535, closing #502)
- security-reviewer: the SAST tools reference no longer installs `pyupio-safety`. The name never belonged to the Safety CLI, which is `safety` on PyPI; an unrelated account registered it as an empty placeholder in 2026 and PyPI has quarantined it. A comment in the Python block now warns against it (#560, closing #559)
- code-documenter: the user-guide and API-docs templates no longer install or import `@myapi/sdk`, `myapi` or `github.com/myapi/sdk-go`. The `@myapi` npm scope and the `myapi` PyPI project belong to unrelated accounts; the examples now use placeholders such as `<your-sdk-package>`, which no registry accepts as a name (#560)
- devops-engineer: the LaunchDarkly example in the release automation reference uses the current server SDK (`ldclient` with a `Config` read from `LAUNCHDARKLY_SDK_KEY`) in place of a `launchdarkly` module the SDK does not provide (#537)

### Contributors
- @MSedgeMC: Fixed examples, constraint headings, workflow steps and skill relationships, and reported most of them (#447, #449, #451, #455, #456, #459, #460, #463, #464, #468, #469, #471, #473, #477, #478, #481, #482, #485, #487, #491, #492, #494, #499, #504, #517, #522)
- @MSedgeMC: Recorded upstream docs and baselines for typescript-pro, vue-expert, nuxt-expert, csharp-developer, dotnet-core-expert and laravel-specialist, and moved php-pro to Laravel 13 (#430, #431, #432, #440, #441, #442, #500)
- @dheerajc8073: Recorded upstream docs and baselines for many skills, moved three out-of-support baselines and updated fine-tuning-expert for Transformers v5 (#433, #434, #435, #436, #437, #438, #439, #535, #536)
- @NginxL: Hardened documentation examples that could expose credentials or touch production, and added .NET 11 and C# 15 guidance (#429, #445)
- @SajjadPSavoji: Rewrote the laravel-specialist Livewire reference for Livewire 3 (#444)
- @MannXo: Moved pandas-pro to the pandas 3 baseline (#446)
- @ADAMAMZAR: Fixed the angular-architect testing examples (#426)
- @maoji-y: Upgraded the docs site to Mermaid 12 (#422)
- @adembilge: Corrected the devops-engineer LaunchDarkly Python example (#537)
- @chemouvski: Reported the laravel-specialist Livewire 2 reference (#385)
- @gkatrasnik: Reported the missing .NET 11 and C# 15 guidance (#419)
- @mayhem58008: Reported the examples that could expose credentials or affect production (#428)
- @sga95: Reported the typosquatted `pyupio-safety` install line (#559)

## [0.5.4] - 2026-12-04

### Added
- Repo: docs for this repository's own code, written by running `/intake` on it and indexed in `docs/README.md`: a system description, the guard's command inventory and data model, an authorization matrix, security notes, configuration, integrations and a glossary. `docs/intake-findings.md` tracks the 13 findings of that run; all are fixed on `main`, two with a stated limit. Regression tests for the findings and for the access matrix sit in `runtime/tests/test_intake_*.py` and `scripts/tests/test_intake_*.py`. None of this ships in the plugin
- playwright-recording-processor: a new quality skill that turns raw Playwright codegen recordings into tests. It trims a recording at a marker URL, sorts it into a happy-path or bug-reproduction flow, swaps in the project's auth fixture and adds assertions; bug reproductions attach a `diagnostic-report` and a failure screenshot. Brings the pack to 72 skills and 396 reference files (#372, closing #175)

### Changed
- Repo: the release checklist in `CLAUDE.md` gains a step to update the GitHub repository description when the skill count changes, since `stamp` cannot reach it. The social preview command sets `NODE_PATH`, because the script could not find puppeteer under npx on current Node
- angular-architect: the testing reference uses Vitest, the test runner Angular 21 sets up by default, instead of Jasmine. Spies are `vi.fn()` and `vi.spyOn()`, and the `delay(20)` marble test expects `22ms a 2ms (b|)`, the frames RxJS 7 emits. The examples in #421 still fail as written (#414, closing #410)
- Docs site: the privacy page no longer says jsDelivr loads the Mermaid library on every page, a correction after #417. Mermaid is bundled with the site; jsDelivr still serves one icon image on pages that show the README
- Handbook: updated to v0.7.0. The lite note schema accepts `informs`, `depends_on` and `constrained_by` as lists of record ids, which may be empty (#413)
- Ticket guard: git output that is not valid UTF-8 stops the command with an error again, a correction after #418. With the bytes replaced, `guard block` on a diff holding such text reset the files and saved a patch that could not be applied, so the ticket's uncommitted work was lost. The test of a quoted shell string with `&&` is back for systems that have `sh`
- CI: a new job runs `make test` on every pull request: the guard archive check, the guard's and the scripts' pytest suites and the shell suites. Before, no workflow ran them, so a stale `guard.pyz` or a broken guard test could reach `main` (#415, closing #388)
- laravel-specialist: the baseline moves from Laravel 10+ to Laravel 12+, the oldest major still getting security fixes. The Post model template uses the `#[Scope]` attribute (Laravel 12.4) and the `casts()` method, and the job template uses the single `Illuminate\Foundation\Queue\Queueable` trait (#374, closing #351)
- laravel-specialist: a comment on the Post model's local scope says the `#[Scope]` attribute needs Laravel 12.4 or later, a correction after #374. The baseline wording stays "Laravel 12+"
- CI: lint and stamp run on skill-linter 0.5.1. When `claude plugin validate` fails locally (rule `P15`), the message names the installed Claude Code version and the oldest one known to pass, 2.1.145; older versions reject the `documentationUrl`, `supportUrl` and `privacyPolicyUrl` keys in `plugin.json`
- playwright-recording-processor: `metadata.author` names the contributor, and the maintainer company and credit line are gone, as for other contributed skills. The fixture file is `e2e/fixtures.ts` throughout, and the bug-reproduction example in `integration/` imports it by its real relative path, a correction after #372
- Repo: four stale generated Astro files in a root `.astro/` folder are no longer tracked, `.astro/` is ignored at any depth, and `CLAUDE.md` lists `agents/` among the folders the plugin ships
- kubernetes-specialist, postgres-pro, terraform-engineer: each records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, three more of the 41 in #354. The PostgreSQL 12 and Terraform 1.14 baselines are what the skills state today and are past end of support (#396)
- Ticket guard: on unreadable guard state the stop hook blocks once per fault and then lets the stop through with a warning that GREEN was not checked, a correction after #405. Blocking every stop left a session looping until Claude Code's own limit ended it with an empty result. Goal Runs explains the message
- Tooling: the prettier commit hook asks for Node LTS, a correction after #411. On a machine with no system-wide npm, pre-commit installs Node itself and picked the newest listed build, a pre-release whose version string crashes its installer, so no commit could pass the hook
- Ticket guard: `guard decide` and `guard decisions import` read the goal history of every worktree, a correction after #407. With the store shared, a goal session could have recorded a decision by running the command from another worktree, where no evidence named it. The refusal is recorded with the goal ticket, in the worktree that ran it. An attended session in another worktree can still decide while a goal run is active
- Ticket guard: decisions moved from a worktree's own file go into the shared store in time order, a correction after #407. Appended at the end, an old worktree decision could override a newer one for the same row. Goal Runs and the spec:complete page now say where decisions live
- Workflow: a goal run whose guard hooks can't find uv ends with `BLOCKED: guard could not run` and the hook's message. Before, the goal check accepted no stop for it and the run repeated itself until its turn limit. The `/goal` lines and the batch kickoff now accept a stop for any guard hook that reports it could not run, and the goal prompt template and the unattended rules list it
- Workflow, upgrade note: a `/goal` line copied before this release accepts neither of the two guard stops, so a run launched with it loops when guard state is unreadable or uv is missing. Copy the current line from the plugin's `references/specs/launch.md` before the next launch. Both hook messages now say so
- Workflow: a goal run that meets unreadable guard state ends with `BLOCKED: guard state unreadable` and the file's name. The hook message says so, the `/goal` lines in `launch.md` and `guard run-batches` accept that stop, and the goal prompt template and the unattended rules list it. Without it the goal condition had no exit and a run looped until Claude Code's limit ended it with an empty result

### Fixed
- Ticket guard: in a goal run, an error inside a guard hook blocks the call instead of letting it through. Edits and Bash calls are denied with a message that quotes the error, a stop is blocked once, and the session is told to end with `BLOCKED: guard could not run`. A marker that cannot be read counts as a goal run. Before, any error other than unreadable guard state printed `ticket-guard hook error` and allowed the call, so a frozen test was unprotected for as long as the error lasted. An attended session keeps the old behaviour, so a guard bug cannot lock the owner out of their edits. The `/goal` lines in `launch.md` and `guard run-batches` now name a hook error among the stops they accept; a line copied earlier rejects it and the run repeats until Claude Code's limit, so copy the current line before the next launch
- Ticket guard: a session that ran a ticket in goal mode can no longer lift that mode itself. `guard marker start --mode attended` on its own ticket is refused, and so is `guard marker clear` until a commit since the ticket started carries its `Ticket:` trailer, which is when `ticket:complete` clears it. Each refusal is recorded in the ticket's evidence as `marker_refused`. The owner resumes or clears from another session or a terminal, and `guard block` is unchanged. The session is told apart by the id in its environment, the same limit the decision commands have
- angular-architect: two reference examples compile. The `UserDetailComponent` template in `routing.md` calls its signal input (`@if (user(); as user)`) and the block imports `Component` and `input`; the first example in `components.md` imports `ChangeDetectionStrategy` (#412, closing #409)
- Docs site: mermaid is bundled with the site at an exact version, 11.17.2, instead of loaded from a CDN by major version only. Diagrams look the same, and a page without a diagram no longer downloads mermaid (#417, closing #390)
- Ticket guard: a `.claude/workflow-config.json` that does not parse no longer makes the hooks stand down while a ticket is in progress. They treat it as unreadable guard state: edits are denied and a stop is blocked once, with a message naming the file. Before, the hook printed an error and let the call through, so a frozen test was unprotected for as long as the file stayed broken
- Ticket guard: in goal mode the edit hook denies writes to the guard's own files, the worktree's `ticket-guard/` folder and the shared one that holds owner decisions. Only guard commands write them. The hook covers edit tools only; a shell write to those files is outside the guard
- Ticket guard: the guard and its test suite work on Windows. Git and `claude` output is decoded as UTF-8 instead of the system code page, paths go to `git check-ignore` separated by NUL bytes (a path with a space was split in two before), and `guard current-state` prints its path with forward slashes (#418)
- Ticket guard: a refused `guard decide` or `guard decisions import` is appended to the ticket's evidence as a `decision_refused` record, with the row and status asked for, the spec, the reason and the caller's session ids
- Ticket guard: `guard run red` for a `test` ticket counts only when the command or its output names a changed test file. A run whose output reports a failure and names no file is still recorded, with `test_link: unverified` in the evidence and a note in the summary line, and a goal run refuses it; a failing command that shows no sign of a test run is refused. `stand-in` and `refactor` are unchanged
- game-developer: in `references/performance-optimization.md`, `OcclusionCheck` caches its `Renderer` in `Start`, the Memory Optimization block declares the fields it uses and no longer calls a `Vector3` subtraction an allocation, and `DistanceBasedUpdate` takes `_player` as a serialized field (#380, closing #375)
- game-developer: `NetworkTransform` in `references/multiplayer-networking.md` derives from `MonoBehaviour`, picks the two states around the render time by walking back from the newest entry, so it stays correct after the circular buffer wraps, and no longer treats a timestamp of 0 as an empty slot (#381, closing #376)
- game-developer: in `references/ecs-patterns.md`, `Player` declares the `_health` field it uses and `PhysicsSimulation` creates its `_stateBuffer`, so the first `Update` no longer hits a null buffer. `PhysicsState` and `ComputeNextState` are still not defined in the file (#382, closing #378)
- game-developer: `references/ecs-patterns.md` defines the `PhysicsState` class and the `ComputeNextState` method that `PhysicsSimulation` calls, the two pieces #382 left open. `PhysicsState` is a class so the writes reach the next buffer (#383)
- game-developer: in `references/multiplayer-networking.md`, `PredictivePlayer` declares `_moveSpeed`, `NetworkWriter` and `NetworkReader` gain a smallest-three `WriteQuaternionCompressed` and `ReadQuaternionCompressed` pair, and `DeltaCompressor` keeps a copy of the values it last sent, updating only the fields it sends, so later calls produce deltas. `SerializeFullState` is still not defined in the file (#379, closing #377; see #386)
- game-developer: `references/multiplayer-networking.md` defines the `SerializeFullState` method that `DeltaCompressor` calls for its first send, the piece #379 left open. It writes position, rotation and health behind a flags byte with all three bits set, the same layout as a delta (#394, closing #386)
- CI: `scripts/eol_check.py` reports a baseline whose end-of-support date from endoflife.date is malformed as not checked, and goes on to list the other products, where it used to stop with an error (#402, closing #389)
- php-pro: the baseline moves from Laravel 11 and Symfony 7 to Laravel 12 and Symfony 7.4, in `metadata.baseline` and the Knowledge Reference (#403, closing #401)
- golang-pro: the baseline moves from Go 1.21 to Go 1.26, and the reference examples use the current forms: range over an integer, `sync.WaitGroup.Go`, `b.Loop` in benchmarks, and `maps.Keys`, `maps.Values` and `slices.Contains` in place of hand-written helpers (#404, closing #399)
- nextjs-developer: the baseline moves from Next.js 14 to Next.js 15. The examples await `params` and `cookies()`, treat `fetch` as uncached unless it opts in, and use `useActionState` and the stable `useOptimistic` (#406, closing #400)
- Tooling: `make guard-check` compares the files inside `guard.pyz` with the source, not the archive's bytes. The compressed bytes depend on the machine's zlib, so a correct archive was reported stale on some contributors' machines. A new `.gitattributes` keeps the guard sources on LF line endings for Windows checkouts
- Tooling: the prettier commit hook installs the prettier version `site/package-lock.json` resolves (3.10.1, was 3.5.3), so the hook and CI format alike. `scripts/test-prettier-pin.sh`, run by `make test` and the lint job, fails when the two differ (#411, closing #392)
- angular-architect: the baseline moves from Angular 17 to Angular 21, the oldest major that still gets security fixes. The examples drop `standalone: true` (the default since Angular 19) and three unneeded `CommonModule` imports, and the service test uses `provideHttpClient()` with `provideHttpClientTesting()` in place of the deprecated `HttpClientTestingModule` (#408, closing #398)
- Ticket guard: owner decisions are stored in the common git directory, so a decision recorded in one worktree counts in every worktree of the repository. The marker and the evidence stay per worktree. A worktree's earlier decisions file is moved into the shared store the first time the guard reads decisions there (#407, closing #391)
- Ticket guard: spec and ticket names with a path separator, `.`, `..`, an empty value or a drive prefix are refused before they are joined into a path. An unreadable `marker.json` or evidence file gives a one-line error naming the file, and the hooks fail closed on it: edits and Bash calls are denied and a stop is blocked (#405, closing #393)
- laravel-specialist: `references/eloquent.md` uses the `casts()` method and `#[Scope]` local scopes, `references/queues.md` uses the single `Illuminate\Foundation\Queue\Queueable` trait, and `references/routing.md` registers the middleware alias in `bootstrap/app.php`, the Laravel 12 forms that `SKILL.md` took in #374 (#387, closing #384)
- Docs site: the Guides group in the sidebar listed Tracker Setup, Intake and Goal Runs twice
- Ticket guard: `guard decide` and `guard decisions import` stay refused for a session that held a goal-mode marker in the clone, after that marker is cleared, blocked or resumed as attended. The evidence records the calling session on `marker_start` and `marker_resume`, and each decision records where its session id came from (`session_source`). Once a clone has run in goal mode, a caller with no session id is refused; outside Claude Code the owner passes `guard decide --session`

### Contributors
- @chemouvski: Moved laravel-specialist to the Laravel 12+ baseline and its current template forms (#374)
- @s1reyash: Fixed the game-developer performance examples and the `NetworkTransform` interpolation (#380, #381)
- @sk-nayaz: Declared `_health` and created the state buffer in the game-developer ecs-patterns examples (#382)
- @sgxcoffeecat: Added the `PhysicsState` class and `ComputeNextState` method to the game-developer ecs-patterns example (#383)
- @OrkenSab: Fixed the game-developer `DeltaCompressor`, quaternion compression and `PredictivePlayer` examples (#379)
- @MannXo: Recorded official docs and version baselines for kubernetes-specialist, postgres-pro and terraform-engineer (#396)
- @dheerajc8073: Wrote the playwright-recording-processor skill (#372)
- @agenticsymphony-tech: Moved three laravel-specialist reference files to the Laravel 12 forms (#387)
- @Apocalypse10110: Added the `SerializeFullState` method to the game-developer `DeltaCompressor` example (#394)
- @sanketpatel32: Made the baseline end-of-support check survive a malformed date (#402)
- @openagents-bot: Moved the php-pro baseline to Laravel 12 and Symfony 7.4 (#403)
- @ADAMAMZAR: Moved golang-pro to the Go 1.26 baseline and current forms (#404)
- @ChitkulLakshya: Moved nextjs-developer to the Next.js 15 baseline and its async request APIs (#406)
- @sanketpatel32: Added path checks for spec and ticket names and one-line errors for corrupt guard state (#405)
- @chemouvski: Reported the older forms left in the laravel-specialist reference files (#384, #385)
- @aloneangel45: Moved the ticket guard's owner decisions to a store shared across worktrees (#407)
- @ADAMAMZAR: Moved angular-architect to the Angular 21 baseline and its current forms (#408)
- @ADAMAMZAR: Pinned the prettier commit hook to the site's prettier version and added a check that keeps them in step (#411)
- @ADAMAMZAR: Added the CI job that runs `make test` (#415)
- @dheerajc8073: Made the ticket guard and its tests work on Windows (#418)
- @Beehtrix: Fixed the two angular-architect examples that did not compile (#412)
- @ADAMAMZAR: Bundled mermaid with the docs site at a pinned version (#417)
- @dheerajc8073: Also sent a fix for the mermaid CDN import (#416)
- @ADAMAMZAR: Converted the angular-architect testing reference from Jasmine to Vitest (#414)

## [0.5.3] - 2026-11-28

### Added
- Workflow: each of the 13 command files ends with a Documentation link to its page on the docs site, in the same form as the skills' backlink. `scripts/test-command-docs.sh` checks the link and the blank line before it (#356, closing #353)
- CI: a scheduled workflow (`baseline-eol.yml`, Mondays and on demand) checks each skill's `metadata.baseline` against endoflife.date and keeps one tracking issue listing the baselines past or within 90 days of end of support. It never edits skills (#367, closing #357)

### Changed
- python-pro: records its official docs URL and version baseline in frontmatter (`metadata.upstream-docs`, `metadata.baseline: "Python 3.11"`) and gains an Official docs row in the Reference Guide, the first skill of the 41 in #354 (#355)
- Handbook v0.6.4: the delivered `handbook-update.yml` and `notes-check.yml` workflows move `astral-sh/setup-uv` from v7.6.0 to v10.4.0 (#359)
- CI: Dependabot skips `notes-check.yml`, which the handbook delivers and bumps (#341)
- CI: lint runs on skill-linter 0.5.0 with its experimental `upstream-docs` and `baseline` rules on; they warn and cannot fail the run (#358)
- golang-pro, javascript-pro, php-pro, swift-expert: each records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, four more of the 41 in #354 (#360)
- angular-architect, flutter-expert, nextjs-developer, react-expert: each records its official docs URL and version baseline in frontmatter and gains an Official docs row in the Reference Guide, bringing #354 to nine skills (#371)
- csharp-developer, dotnet-core-expert: the baseline moves from .NET 8 and C# 12 to .NET 10 (LTS) and C# 14; `.NET 8` stays as a trigger keyword in dotnet-core-expert (#363, closing #343)
- game-developer: the pooling example uses Unity's built-in `UnityEngine.Pool.ObjectPool<T>` (2021.1+), and two reference files point to it above their hand-rolled pools (#366, closing #345)
- spark-engineer: partition guidance follows the Spark tuning guide (2-3 tasks per core in the cluster, AQE left on), with 128-256MB labelled as a rule of thumb (#369, closing #349)
- kotlin-specialist: uses the official term "inline value class" (#352, closing #350)
- embedded-systems: the blink example's comment states the 0.5 Hz blink rate and no longer points F401 readers to the 168 MHz clock setup, which the reference now labels as F405/F407 (correction to #364)
- game-developer: the pooling example names the `Bullet` type, and serialized fields in the `SKILL.md` examples take the underscore (`_prefab`, `_speed`) like the other private fields (correction to #366 and #368)
- game-developer: private fields in the four C# reference files take the underscore (`_camelCase`), so the skill's examples follow one naming style, the one the other C# skills use
- CI: the baseline check reports a failed lookup as not checked and leaves the tracking issue open during an outage; its tests run in `make test` (follow-up to #367)

### Fixed
- dotnet-core-expert: notes that MediatR v13.0.0 and later are no longer Apache-2.0, and tells the agent to ask the user before adding it (#362, closing #342)
- angular-architect: the MUST DO rule steers loops to `@for` with `track`, keeping `trackBy` for legacy `*ngFor` code (#361, closing #348)
- embedded-systems: the TIM2 blink example runs from the 16 MHz reset clock with matching prescaler values, clears the mode field before setting it and clears the update flag with a plain write (#364, closing #346)
- laravel-specialist: adds the `PostStatus` enum template the other templates use, types the test closure parameter and adds `declare(strict_types=1);` to the migration and test templates (#365, closing #347)
- game-developer: the `PlayerController` example compiles: it reads movement through the Input System and declares `speed` (#368, closing #344)
- rust-engineer: `preview()` and `truncate_to()` no longer panic on short or non-ASCII strings (#340)
- typescript-pro: the constraint names type predicates in place of an `Annotated` pattern that TypeScript does not have (#340)
- angular-architect: the `takeUntilDestroyed` example imports `DestroyRef` (#340)
- embedded-systems: drops ESP32 from the description and triggers, since the skill has no ESP32 content (#340)
- csharp-developer: drops the CQRS and MediatR claims it did not cover and links `dotnet-core-expert`, which does (#340)
- laravel-specialist: the templates import `Builder` and `Queue`, and the job's `$post` is public so the test can read it (#340)

### Contributors
- @chemouvski: Defined the Laravel `PostStatus` enum, moved the Unity pooling example to the built-in pool, fixed the `PlayerController` example, aligned the Spark partition guidance with the Apache docs and built the scheduled end-of-support check (#365, #366, #368, #369, #367)
- @dheerajc8073: Recorded official docs and version baselines for nine skills (#355, #360, #371)
- @milddrunker: Found and fixed example and description errors across nine skills (#340)
- @harsha-1009: Added the Documentation link to every workflow command file (#356)
- @sgxcoffeecat: Corrected kotlin-specialist to the official "inline value class" term (#352)
- @hussain-alsaibai: Moved the angular-architect loop rule to `@for` with `track` (#361)
- @MannXo: Added the MediatR licence note to dotnet-core-expert (#362)
- @Kiddo4993: Moved csharp-developer and dotnet-core-expert to the .NET 10 baseline (#363)
- @MSedgeMC: Fixed the embedded-systems TIM2 blink example (#364)

## [0.5.2] - 2026-11-23

### Changed
- Intake: v0.5.0 kept reproduction detail out of git only for Critical and High security findings in public repos or repos of unknown visibility. Now every security finding, at any severity and in every repo, keeps its reproduction detail in the git-excluded `docs/intake-findings-restricted.md`, and its tests are committed with neutral names

### Fixed
- A Stop hook that can't find uv while a ticket is in progress blocks one stop per ticket, then lets the next stop through. A session can't install uv, so blocking every stop kept an unattended goal run going until Claude Code's continuation cap cut it off. The hook records the block in a flag file beside the ticket marker, keyed to the marker's content, so a new ticket is blocked once again. A stop it lets through shows the uv message and says the guard did not run, so GREEN was not checked. When the flag can't be written, the hook blocks every stop as before. The other hooks are unchanged

## [0.5.1] - 2026-11-23

### Fixed
- Guard hooks fail closed when uv can't be found while a ticket is in progress. Each hook ran `uv` from the PATH Claude Code starts with, which can lack the shell profile that adds `~/.local/bin` (Claude Code started from a desktop app or an IDE). The hook then exited 127, which Claude Code treats as non-blocking, so edits to frozen RED tests and a goal run's stop check went through unchecked. The hooks now also look in `~/.local/bin` and `~/.cargo/bin`, and otherwise block with a message naming the cause. Without a ticket in progress nothing changes. Goal Runs explains the message
- CI: the Validate job installs uv, which the plugin tree tests need to run the hooks

## [0.5.0] - 2026-11-23

### Added
- Workflow: v0.5.0 workflow commands, `spec:triage` and `spec:review`, plus rewritten `discovery:create`, `discovery:approve`, `spec:create`, `spec:complete`, `ticket:execute` and `ticket:complete`. Specs live as markdown under `docs/specs/{todo,completed}/` with a generated `INDEX.md`; tickets stay in the tracker (#253)
- Workflow: tracker adapters for Jira, GitHub Issues, GitHub Projects, Linear and text tickets, and a GitHub code-host adapter, configured in `.claude/workflow-config.json` with a setup wizard (`references/adapters/`). The wizard recommends a tracker only from what the repo shows (an existing config, a tickets folder, a GitHub remote); a Jira or Linear MCP server connected to the session is offered, never recommended on its own (#62, #119)
- Workflow: the ticket guard (marker, hooks, RED and GREEN evidence, boundary checks, review rollup and gate, spec index, batch runner) ships inside the plugin as `runtime/guard.pyz`, run through `uv run`, which supplies Python 3.11 or later when needed. The guard itself is never fetched from PyPI, and the guard is versioned with the commands that call it. Moved from skill-linter 0.3.7, which keeps only the linter
- Workflow: `spec:status` lists every spec with its state, ticket counts, build order, live ticket, pull request and next command, read from each spec branch with git (`guard spec-status`). A spec that exists only in a folder on the current branch shows as `Unbranched (on <branch>)` and counts as outstanding for `spec:diff` and `common-ground`
- Workflow: unattended goal runs. `spec:create` prints whole-spec and next-batch launch commands that deny pushes, PR and issue writes, API writes, `AskUserQuestion` and `guard decide` for that session; a stuck ticket is blocked with `guard block` and the run continues. The shared "ask" rules `spec:create` proposes for attended sessions also cover `ScheduleWakeup`, `CronCreate` and `RemoteTrigger`, which no workflow command calls
- Workflow: `ticket-guard` companion skill carrying the ticket rules, plus marker-guarded plugin hooks (`hooks/hooks.json`) that freeze RED tests, re-run GREEN before a goal-mode stop and restore ticket context after a compaction, in every session including a resumed one
- Workflow: `spec:review` runs a reviewer panel over the spec diff, a blind verifier per finding, `guard rollup` and `guard gate` (`references/review/`). The verifiers start together and the review waits for their reports without scheduling a fallback. When a metric tool isn't installed, `guard metrics` says which checks did not run (exit 3 when none ran), the review warns you before the panel starts, and no refactor fix ticket relies on a missing tool. The docs reviewer also reads every doc the diff adds or changes, which `guard docs-affected` lists as `updated`. `guard decide <row> revoke` withdraws a recorded decision, and a row recorded as `wontfix` or `rejection-accepted` is revoked before it becomes a fix ticket
- Docs: Tracker Setup and Goal Runs guides, and fuller `docs/workflow/` pages for every command
- `make evidence` prints every verification check with its exit code in one run
- Workflow: `intake [procedure]` adopts an existing codebase by working its checklist, one procedure per item from `references/intake/procedures/`: `document-codebase` (docstrings, proven by the same test result before and after and a check that no executable line changed), twelve `document-*` reference docs with an accuracy audit each, `create-onboarding`, and the capture-behavior step as `testing-setup`, `-features`, `-authorization`, `-owasp` and `-user-flows`. Each procedure runs in an agent: attended, it stops at a checkpoint and writes when resumed; in a goal run it does the item in one pass and reports its checkpoint as a draft for the checklist note. Read-only `code-reader` fact passes for the next item run while the current one writes, and the main session reads only each procedure's skills list. The command reviews each diff and commits the item. It runs in a goal run without asking questions. Intake docs cite only the project's own code, never vendored or git-ignored code such as `node_modules/`, and `testing-owasp` rates a dependency advisory by the reach this app shows, not the advisory's own score (#120)
- Workflow: the findings tracker and "characterize, don't fix" (`references/intake/`): a bug gets an `F-NNN` id, a passing test that pins current behavior and a skipped or expected-fail twin for the intended one. A High security finding keeps its reproduction detail out of git unless the repo is known to be private; a repo with no git remote counts as unknown
- Workflow: the `create-system-description` procedure writes a baseline spec into `docs/specs/completed/baseline/` and `docs/system-description.md`; `spec:complete` proposes description updates once per spec, attended
- Workflow: an intake checklist and goal-prompt template, so intake runs as one goal with a commit per item (`references/intake/checklist.md`, `goal-prompt.md`). The findings-tracker item, which names no procedure, commits with the fixed trailer `Intake: intake:findings-tracker`
- Evals: `evals/intake/` and `make eval-intake` score a finished intake run (docs with audits, tests citing findings, a green suite, a diff limited to docs and tests, clean goal sessions), tested on synthetic runs in `make test`. Its checks (version 13) find a test in a runner's own listing, count skip and expected-fail markers only in code, follow a table-driven twin to the finding ids in its table, open an item's window at the first agent brief that names its procedure, and fail a citation into vendored code. `make eval-baseline` runs the `setup` commands from `eval.json` in each rebuilt run and lists a run with no accuracy mapping as "not mapped". The fair-run guidance denies other projects' transcripts by name and leaves the run's own project folder readable
- Docs: an Intake guide and an intake section in Workflow Commands
- Workflow: eight agents in `agents/`, each defined by the kind of work it does: `code-reader`, `doc-writer`, `test-writer`, `security-prober`, `architect`, `reviewer`, `verifier` and `assumption-checker`. Commands name the skills in each brief and rerun an agent whose report lacks one. Writing agents run one at a time and never commit; independent read-only agents start in one message so they run together; during ticket work no agent writes. When a goal-run brief says so, an agent whose procedure would stop to confirm reports a `Checkpoint draft:` and goes on
- Workflow: `spec:current` checks the system description against the code and completed specs, updates it through the `architect` agent, and compiles `docs/current-state.json` (components with status, open findings, docs drift) with the new `guard current-state`, which refuses a malformed table or unknown status and keeps inline code intact at a cell's edge
- Workflow: `spec:diff [spec ...]` prints what changes if the given specs land in order: current and target component diagrams, a table per spec, overlaps between specs, and each spec's assumptions (`references/specs/assumptions.md`)
- Evals: `evals/discovery/` and `evals/common-ground/` with `make eval-discovery` and `make eval-common-ground`, scoring discovery routing, decisions and created tickets, and common-ground conflict recall, false flags and spec attribution, tested on synthetic runs in `make test`
- Docs: a "What's New in v0.5.0" section at the top of the README, and a workflow diagram in its Project Workflow section
- Docs: Supported Agents is a per-agent install guide: a Skills Directory Locations table with each agent's project and user folders, one install section per agent, both cross-agent installers with their agent ids, manual copy and uninstall. Agent rows are corrected (Goose under the Agentic AI Foundation, Amp under Amp Frontier Corporation, OpenCode's current repo, Letta Code), and Roo Code moves to a Discontinued section
- Docs: `scripts/test-doc-links.sh` checks every relative link and anchor in the user docs, in `make test` and CI

### Changed
- common-ground: checks the assumptions outstanding specs make against `docs/current-state.json` through the `assumption-checker` agent, takes spec names (`[--list] [--check] [--graph] [spec ...]`), and keeps its ground file in the repository as `docs/COMMON-GROUND.md` and `docs/ground.index.json` instead of under `~/.claude/common-ground/`
- Plugin: ships from the `plugin/` folder on `main`, listed by the root marketplace entry with `"source": "./plugin"`. The `plugin` distribution branch, its build script and its publish workflow are gone
- Workflow: commands move to `commands/{discovery,spec,ticket}/` and are named `discovery:*`, `spec:*` and `ticket:*` (#123). "Spec" replaces "epic". Discovery takes topics or tickets instead of an epic key and creates tickets only; `spec:triage` forms groups. It keeps every ticket you name in a spec, flags contradictions for `spec:create` to settle instead of dropping a ticket, and offers a split only as a suggestion (#121, #122, #103)
- Workflow: ticket commands write the failing test first, never write to the tracker, and commit with a neutral `Ticket: <id>` trailer. Every script a RED or GREEN command runs lives in the repo, never a scratch path that a reboot deletes. Only `spec:complete` closes tickets, after the merge
- skill-linter 0.4.0 is pinned through one stamped value, `runtimePin`, which `stamp` writes into commands, references, docs, scripts, `Makefile`, `CLAUDE.md` and CI. CI's Validate job moves from skill-linter 0.2.0
- Privacy policy: describes what the v0.5.0 plugin and runtime keep locally and which tools reach the network (the GitHub CLI for pull request status, headless Claude sessions from `guard run-batches`, tracker APIs and MCP servers), that text tickets still reach a GitHub code host through the pushed branch and PR, and that the docs site loads Mermaid from jsDelivr and the star count from GitHub's API on every page
- Docs: paths, install commands and claims brought up to date with the `plugin/` layout and the v0.5.0 commands (QUICKSTART's plugin install command, the guard hooks belonging to the plugin, the workflow schema's output types and adapter operations), and a human-voice pass over the user docs

### Removed
- Workflow: `complete-sprint` and the `project:<phase>:<command>` names. `create-implementation-plan` folds into `spec:create`, `complete-epic` into `spec:complete`, and the retrospective phase is dropped

## [0.4.22] - 2026-11-23

### Added
- Workflow examples: `examples/` holds three step-by-step walkthroughs that chain skills on one task, a Go REST API from spec to Docker image, a slow Django endpoint debugged in production, and JWT authentication for a Spring Boot API, each giving the prompt, the skill it triggers and a short excerpt. The README links them (#317, closing #98)

### Changed
- Handbook v0.6.3: the handbook-update and notes-check workflows run on the runner labels in the `RUNNER_LABELS` variable (default `ubuntu-latest`) and pass the handbook token through the environment instead of `~/.gitconfig`; the docs site moves to Starlight 0.43.1, Astro 7.4.12 and Prettier 3.10.1 (#333)

### Fixed
- Docs site: the README's Workflow Examples link points at GitHub, since the site doesn't publish `examples/` and its link check failed the build after #317

### Contributors
- @CloudCorpRecords: multi-skill workflow examples (#317)

## [0.4.21] - 2026-11-20

### Added
- nuxt-expert: Nuxt 4.6 skill for full-stack Nuxt apps, with references on project structure and upgrades (Nuxt 3 to 4, the Nuxt 5 compatibility flag), data fetching, server routes with `nuxt/server`, rendering (route rules, islands, lazy hydration), security (runtime config secrets, nuxt-auth-utils, nuxt-security), deployment and testing. vue-expert's Nuxt 3 reference becomes `references/ssr.md`, limited to Vue SSR without Nuxt, and vue-expert and nextjs-developer link to the new skill (closing #316)
- firebase-expert: Firebase skill for the modular JS SDK 13, firebase-admin 14 and Cloud Functions 2nd gen, with references on Firestore, Security Rules and their emulator tests, Authentication and Identity Platform, Cloud Functions, Storage with App Check and AI Logic, the Emulator Suite, and Hosting and App Hosting deploys. cloud-architect, secure-code-guardian, nextjs-developer, react-expert, flutter-expert and react-native-expert link to it (closing #217)
- flask-expert: Flask 3.1 and SQLAlchemy 2 skill for JSON APIs and server-rendered apps, with references on app structure, the database layer, REST APIs, templates and forms, authentication, testing and deployment. django-expert and fastapi-expert link to it (#323)
- CI: `notes-check.yml` and the base schema under `.handbook/base-schema/` arrive with handbook v0.5.3 and check notes front matter. The default path, `notes/**/*.md`, matches nothing here, so it passes until the repo sets `notes_paths` (#324)
- Docs site: each deploy tells search engines that support IndexNow (Bing, Yandex and others) which pages changed, so they recrawl them sooner. Only the deploy build submits, and only pages whose HTML changed since the last deploy (the first deploy submits all). The key is served once for every site at `https://jeffallan.github.io/17c975f34bbe97c32cf68c4f58503478.txt`
- Docs site: the build fails on a broken internal link (`starlight-links-validator`)
- CI: `docs-site.yml` lints and builds the docs site on every pull request and push to `main`, so a broken link or lint error shows up in review instead of at release. The workflow is shared with the other docs sites and kept in step from the same private repo as the site code
- Docs site: every page has a 1200×630 preview image (`og:image`) for links shared on social sites: the site's name beside the monogram, the page title, and the page description cut to the whole sentences that fit in 260 characters. The cards are generated at build time (`site/src/pages/og/`) with astro-og-canvas
- Docs site: every page carries a JSON-LD graph naming its author. Skill and doc pages are a `TechArticle` and the home page a `WebPage` about the repo (`SoftwareSourceCode`), each pointing at one `Person` (`https://jeffallan.github.io/#person`) declared on the author's site. It is added through Starlight's route middleware (`site/src/routeData.ts`), so Starlight's own title, description and Open Graph tags stay as they are
- Docs site: the shared light and dark theme (`site/src/components/site-style/`), delivered from a private repo that keeps the docs sites in step: the teal palette and fonts (Outfit, Source Sans 3) from the author's site, a teal-based dark theme, and the monogram before the title, linking to that site. The purple palette is retired (#285)
- Docs site: a shared footer (About the Author and Contact, the docs sites, profile links, credit line, copyright, privacy link) and a Contact call to action that opens the contact form in a dialog: under the home page's buttons, and before the first heading on skill, workflow, guide, Getting Started and Skills Guide pages. README, Changelog, Contributing, Roadmap and Privacy have none. The privacy page lists Formspree (#285)
- Docs site: the header has a Sites menu linking the author's site and both docs sites, with the current one marked. The menu (`site/src/components/site-nav/`) is shared code from the same private repo, delivered with Copier (`.copier-answers.yml`), and `handbook-update.yml` opens a PR when it changes (#283)
- CI: skill-linter runs as a report-only job, configured in `pyproject.toml`, and `make skill-lint` runs it locally. It will replace `validate-skills.py`, `validate-markdown.py` and `update-docs.py` once its current findings are fixed (#279)

### Changed
- Docs site: handbook v0.6.1 lets a skill page carry its own search title and description (`seo-title`, `seo-description` in `SKILL.md` metadata) and an intro for people from a file outside `skills/` (`skillIntros` in `site/scripts/sync-content.mjs`) (#331)
- Docs site: the code-reviewer page answers "code review skill" searches. Its search title is "Code Review Agent Skill for Claude Code" with a description for people (the skill's new `seo-title` and `seo-description` metadata), and an intro from `docs/CODE_REVIEW_SKILL.md` above the skill reference says what it checks, how to install it in Claude Code, and shows an example review report. The intro comes from the handbook's `skillIntros` option and stays out of `SKILL.md` and the plugin (closing #313)
- Atlassian MCP guide: titled "Connect Jira and Confluence to Claude Code" with a description naming Claude Code, Jira and Confluence. It adds setup for Atlassian's remote MCP server (`claude mcp add` with the v2 URL and OAuth) and a section on a claude.ai connector that works in Claude chat or Cowork but doesn't appear in Claude Code. API token steps now include the expiry date Atlassian requires (closing #314)
- test-master: the E2E reference covers agentic and mobile E2E, naming Appium and Detox as the established mobile tools and e2e as an agent-driven option, with Playwright kept for deterministic flows (#322)
- CI: the ruff, ruff-format and pyright hooks skip `.handbook/`, which the handbook delivers in its own Python style (#325)
- terraform-engineer: current Terraform and provider practice across `SKILL.md` and all five references: provider majors (aws 6, azurerm 5, google 8, kubernetes 3, helm 3), `use_lockfile` instead of a DynamoDB lock table, `import`/`moved`/`removed` blocks instead of state commands, ephemeral and write-only attributes for secrets, `mock_provider` unit tests, and Trivy instead of tfsec (#318)
- CI: merged the Dependabot update for `softprops/action-gh-release` 3.0.3 → 3.0.4 (#319)
- Docs site: skill page titles lead with the skill's name, as "Game Developer Agent Skill for Claude Code | Claude Skills" (was "Agent Skills for Claude Code | Game Developer | Claude Skills"), so search results show what the page is about first
- Dependabot skips the workflows the handbook delivers (`handbook-update.yml`, `docs-site.yml`, `docs-deploy.yml`); the handbook bumps their actions and sends them with each release
- The shared site packages (Astro, Starlight and the others listed in `CLAUDE.md`) take their versions from the handbook, which sends them with each release. `handbook-update.yml` sets up Node and runs `copier update --trust` for that step
- CI: skill-linter is the blocking check. The Validate job runs `skill-linter release` and `skill-linter stamp --check`, and `make validate` runs the same two. `scripts/validate-skills.py`, `validate-markdown.py` and `update-docs.py` are removed, and `make skill-lint` with them. `CLAUDE.md` and `CONTRIBUTING.md` describe the skill-linter commands, which make a missing "Use when" clause or Reference Guide an error (closing #288)
- Plugin: `plugin.json` lists the ten commands in an object map instead of scanning `./commands/`, which Claude Code documents for flat command files only. The commands keep their names, including `project:<phase>:<command>` for the nested ones. The marketplace entry no longer lists `commands` (skill-linter P12)
- `CONTRIBUTING.md` and `CLAUDE.md` describe what the validator enforces: the description formula from `CLAUDE.md`, the section order, a five-step Core Workflow, the Reference Guide table, the Documentation backlink as the last line, and reference files without the old `> Reference for:` header (#277, closing #273)
- Plugin and marketplace descriptions: the language, backend and frontend counts are stamped by skill-linter, which corrected them to 8 backend frameworks and 7 frontend/mobile (they said 10 and 6) (#303)
- QUICKSTART: the language, backend and frontend counts are stamped by skill-linter (`SKILL_COUNT:<domain>` markers), so `stamp --check` reports a stale count (#302)
- Docs site: deploys on every push to `main` (`docs-deploy.yml`, shared with the other docs sites) instead of with each release, so site changes go live without a plugin release. `release.yml` now only creates the GitHub release
- Docs site: the content sync is shared code, delivered from a private repo that keeps the docs sites in step (`site/src/components/site-sync/`). `site/scripts/sync-content.mjs` keeps only this site's settings, and the skills folder, domains, docs URL and credit come from the [skill-linter](https://pypi.org/project/skill-linter/) settings in `pyproject.toml` (`[tool.skill-linter]`). `llms.txt` is now written by astro-seo-graph's `seoGraph()`, and lists `llms-full.txt` under Optional (#295)
- Docs site: skill page meta descriptions are the skill's description as written, without the "Claude Skills | <title> |" prefix. Workflow page descriptions end at a sentence instead of being cut at 160 characters (#295)
- Docs site: the Sites menu lists the Trust Center Directory (#295)
- CI: merged Dependabot updates for GitHub Actions: `actions/setup-python` 6.3.0 → 7.0.0 (#263) and `actions/configure-pages` 5.0.0 → 6.0.0 (#262). Neither breaking change applies here: the workflows never use setup-python's removed `pip-install` input, and configure-pages' move to Node 24 runs on GitHub-hosted runners that support it. `release.yml` runs only on tags, so configure-pages 6.0.0 is first exercised at the next release
- Docs site: moved to Astro 7.4 and Starlight 0.42, matching writing-with-agents. The README page keeps its body, which Astro 7 had read as frontmatter once the badge HTML was stripped, and the footer keeps the space before the Synergetic Solutions link (#278, closing #226)
- CI: `release.yml` builds the docs site on Node 24, since Astro 7.4 needs Node 22.23.4 or later (#280)

### Removed

- `.serena/`, the Serena project config and memories, which the repo no longer uses; `.gitignore` keeps it out

### Fixed
- `code-reviewer`, `security-reviewer`, `spec-miner`: `allowed-tools` is space-separated, as the Agent Skills spec requires. `game-developer`, `embedded-systems` and `swift-expert` set `related-skills: ""` instead of leaving it empty, which parsed as null (#289, closing #270)
- QUICKSTART: the backend count is 8 and lists Django Storages S3, and the frontend list names Vue (JavaScript). `complete-ticket.md`'s `argument-hint` matches its YAML (#287, closing #274)
- Docs site: `llms.txt` links left out the `/claude-skills` base path, so all 96 returned 404. They are now absolute and include it (#272, #295)
- Docs site: page titles are taken from the first heading outside code blocks. The README page had lost the `# Backend Development` comment from its install example, because the build took it for the page's H1 and removed it (#271, #295)
- Docs site: the home page's Markdown copy links Getting Started under `/claude-skills/` (#295)
- Docs site: code blocks keep their frame and horizontal scrolling on pages whose first code block is a Mermaid diagram. Expressive Code puts its stylesheet in the first block, and rendering the diagram removed it; long lines ran into the "On this page" column on Workflow Commands (#284)
- `common-ground` command: moved `commands/common-ground/COMMAND.md` to `commands/common-ground.md` (and its YAML beside it) so Claude Code registers it as `/fullstack-dev-skills:common-ground` instead of `/fullstack-dev-skills:common-ground:COMMAND`. Claude Code names plugin commands after their path under `commands/`; the `name` frontmatter added in #186 only adds a second label (#267, closing #264)
- `golang-pro`, `websocket-engineer`, `kubernetes-specialist`: corrected eight examples. A successful Go pipeline no longer waits for its timeout; fan-out/fan-in and pipeline stages stop on cancellation while idle; `generics.md` uses `cmp.Ordered` and `golang.org/x/exp/constraints` in place of a nonexistent `constraints` import; the WebSocket inactivity timer restarts on each message; presence, queue and scaling examples use the JWT-verified `socket.userId`; the CoreDNS `cluster2.local` server block is top-level; the helm-unittest replica example disables autoscaling and lists the templates it needs; NetworkPolicy troubleshooting no longer deletes every production policy (#268, closing #266)
- `atlassian-mcp`: documented the hosted Atlassian Rovo MCP Server (`https://mcp.atlassian.com/v2/mcp`) as the official option, with Claude Code, Claude Desktop, `mcp-remote` and API-token setup; kept sooperset `mcp-atlassian` for Server/Data Center. Removed the nonexistent `@anthropic/mcp-atlassian` and `@sooperset/mcp-atlassian` packages, corrected the xuanxt package to `@xuandev/atlassian-mcp`, and replaced invented environment variables with the ones sooperset reads (#269, closing #265)

### Contributors
- @uridium: Brought terraform-engineer up to current Terraform and provider practice (#318)
- @Saifullah1999Pk: Added the flask-expert skill (#323)
- @kacperkapusciak: Added agentic and mobile E2E to the test-master E2E reference (#322)
- @DomeT99: Requested the nuxt-expert skill (#316)
- @Whxuan0701: Proposed documentation backlink checks and a skill scaffold generator, now covered by skill-linter (#232, #233)
- @MannXo: Aligned `CONTRIBUTING.md` and `CLAUDE.md` with what the validator enforces (#277)
- @ShryukGrandhi: Made six SKILL.md frontmatter values spec-compliant (#289), corrected the QUICKSTART per-domain counts and the `complete-ticket` argument-hint (#287), and proposed the `llms.txt` base-path fix that #295 took over (#286)
- @s1ngh-code: Reported the `common-ground` command registering as `/fullstack-dev-skills:common-ground:COMMAND` (#264)
- @felipecrs: Reported that the official Atlassian Rovo MCP Server was missing from `atlassian-mcp` (#265)
- @CBEPX: Reported the Go, WebSocket and Kubernetes example bugs (#266)

## [0.4.20] - 2026-10-16

### Changed
- `execute-ticket`: Phase 2 and the Execution Checklist now run test-first. The agent writes a failing test for the ticket's acceptance criteria before touching production code, records that it fails for the reason the ticket describes (a test that passes early or fails for another reason is rewritten), makes it pass, then refactors with tests green. Tests live in the repo and run in CI; ad hoc scripts count only as extra evidence. Tickets with no code name a stand-in check (validator, grep, fixture run) and record its RED result too. The completion summary lists each test's RED result, and `docs/WORKFLOW_COMMANDS.md` and `docs/workflow/execution-execute-ticket.md` match the new order, closing #252

### Fixed
- Skill references: replaced 15 remaining value stand-ins with angle-bracket placeholders, since the Claude plugin directory still blocked `kubernetes-specialist/references/configuration.md` after 0.4.19. Covers SealedSecret ciphertext stubs in `kubernetes-specialist` (`<sealed-ciphertext>`), the dummy vLLM `api_key`, mock password encodings and hashes in `spring-boot-engineer` and `php-pro`, a mock Shopify webhook HMAC, base64 pagination cursors in `api-designer`, and a sample SHA-256 in `legacy-modernizer`. The detection regexes in `security-reviewer/references/secret-scanning.md` are unchanged

## [0.4.19] - 2026-10-15

### Added
- `.github/dependabot.yml`: weekly Dependabot updates for GitHub Actions, which keep the SHA pins and their version comments current

### Changed
- CI: third-party GitHub Actions in `validate.yml`, `release.yml`, and `publish-plugin.yml` are pinned to full commit SHAs, with the release tag in a trailing comment, instead of mutable tags like `actions/checkout@v6`. Each pin resolves to the commit its tag pointed to, so workflow behavior is unchanged
- CI: merged the first Dependabot updates for GitHub Actions: `actions/checkout` 6.1.0 → 7.0.1 (#255), `actions/setup-node` 6.5.0 → 7.1.0 (#258), `actions/upload-pages-artifact` 4.0.0 → 5.0.0 (#256), `actions/deploy-pages` 4.0.5 → 5.0.1 (#254), and `softprops/action-gh-release` 2.6.2 → 3.0.3 (#257). None of their breaking changes apply here: the workflows never check out fork PRs under `pull_request_target`, never publish to npm, and run on GitHub-hosted runners that support the Node 24 runtime

### Fixed
- `kubernetes-specialist`: `references/configuration.md` Secret examples used realistic-looking literals (`sk-1234567890abcdef`, PEM and OpenSSH private-key blocks, a registry `auth` string, sample passwords), which the Claude plugin directory blocked as "Secret in a shipped file". They are now obvious placeholders such as `<db-password>` and `<PEM-encoded private key>`
- Skill references: replaced 149 credential-like literals across 63 files in 31 skills with angle-bracket placeholders, so example code cannot be mistaken for real secrets. This covers connection strings with embedded passwords (`postgres://user:pass@`), sample secrets such as `YourStrong@Passw0rd`, AWS's documented example keys and `ghp_`/`xoxb-`/`sk_live_` samples in `security-reviewer`, CLI flags with literal credentials, test-fixture passwords (`'Test1234'`, `'SecurePass123!'`), and older placeholder styles (`"your-api-key"`, `YOUR_API_KEY`). Paired values, such as a fixture password and the login that uses it, share one placeholder. Spring `${VAR:default}` fallbacks for the database password and JWT secret now have no default

## [0.4.18] - 2026-10-03

### Changed
- `MODELCLAUDE.md`: ported the Subagent Briefs, Writing Style Constraints, and Change Discipline sections from the maintainer's global CLAUDE.md, synced the 1% Rule wording, added the new attributions, and replaced personal examples with generic ones, closing #239
- Maintainer credit in skills authored by @jeffallan: the bare `[Synergetic Solutions](https://synergetic.solutions)` line above the Documentation backlink now reads "Maintained by [@jeffallan](https://github.com/jeffallan), Principal Consultant at [Synergetic Solutions](https://synergetic.solutions)", matching the docs site footer. `syncSkillPages` strips the new line; CLAUDE.md's "Company Backlink" section is now "Maintainer Credit"

### Fixed
- `legacy-modernizer`: `metadata.output-format` was `code+analysis`, which the validator rejects; now `analysis-and-code`. Removed `code+analysis` from the allowed values listed in CLAUDE.md so the docs match the validator
- `code-documenter`: "When to Use This Skill" was a prose sentence instead of the bullet list every other skill uses; rewritten as bullets drawn from its description
- ROADMAP header showed "Released January 2026" and "Last updated: February 2026" next to v0.4.17; dates corrected (`update-docs.py` updates the version marker only)

## [0.4.17] - 2026-10-03

### Added
- Docs site footer: every page now ends with "Maintained by @jeffallan, Principal Consultant at Synergetic Solutions", linking to the GitHub profile and https://synergetic.solutions, via a Starlight `Footer` override that wraps the default footer
- `plugin` distribution branch: `scripts/build-plugin-dist.sh` assembles only what the plugin ships (`.claude-plugin/plugin.json`, `skills/`, `commands/`, `references/`, `README.md`, `LICENSE`) from committed HEAD, and `.github/workflows/publish-plugin.yml` rebuilds the `plugin` branch from it on release tags. The repo root previously shipped as the plugin, including the docs site, scripts, research, and contributor files, which the Claude plugin directory held for review. `main` keeps its layout so external links into `skills/` keep working. Covered by `scripts/test-build-plugin-dist.sh`, now run in CI and `make test` (#242)
- `CLAUDE.md`: "When Accepting Contributions" section documenting the maintainer procedure for external issues and PRs (the `gratitude` label on every contribution, fit discussion before merge, squash-merge subject format, separate changelog commit under `[Unreleased]`, count sync in the same push, and the `### Contributors` credit format at release). Previously this lived only in git history

### Changed
- Skill metadata: added `metadata.company: https://synergetic.solutions` to the 66 skills authored by @jeffallan (contributed skills unchanged), and documented the optional `company` field in CLAUDE.md. Those skills also end with a `[Synergetic Solutions](https://synergetic.solutions)` line directly above the Documentation backlink, so aggregators that render `SKILL.md` (skills.sh, etc.) show a company link; `syncSkillPages` strips it from the docs site build like the Documentation backlink
- `marketplace.json`: the plugin entry now installs from the `plugin` branch (`{"source": "github", "repo": "jeffallan/claude-skills", "ref": "plugin"}`) instead of the repo root, so `/plugin install` fetches only the shipped files (467 files, down from the full repository). The marketplace name and install command are unchanged (#242)
- `common-ground` command: moved its three reference files from `commands/common-ground/references/` to `references/common-ground/` and pointed `COMMAND.md` at them via `${CLAUDE_PLUGIN_ROOT}`. Files under `commands/` are treated as commands (the plugin directory flagged them for missing frontmatter), and a bare relative `references/` path in a command body has no documented base directory to resolve against, closing #244
- `security-reviewer` and `spec-miner`: removed `Bash` from `allowed-tools`. An unscoped `Bash` entry pre-approves every shell command while the skill is active, which the Claude plugin directory holds for policy review. spec-miner never runs shell commands; security-reviewer's scanners (and active tools such as nmap and sqlmap) now go through normal per-command user approval, closing #243

### Fixed
- Plugin metadata: `marketplace.json` listed `author.email` as `github@jeffallan`, which is not a valid address; replaced with a real contact address plus `author.url`. `plugin.json` now sets the same `author.email` and `author.url`, plus `homepage`, and both manifests point `homepage` at the docs site. `plugin.json` also sets the Claude plugin directory listing fields `documentationUrl`, `supportUrl` (GitHub issues), and `privacyPolicyUrl` (#246)
- `flutter-expert/SKILL.md`: the Riverpod provider example used `StateNotifierProvider`/`StateNotifier`, legacy since Riverpod 2.0 and contradicting the skill's own `references/riverpod-state.md`; replaced with the equivalent `NotifierProvider`/`Notifier` pattern and updated the troubleshooting table to match (#237)
- Plugin install commands in README, QUICKSTART, the docs site landing page, and generated `llms.txt` used `fullstack-dev-skills@jeffallan`, which fails because the marketplace is declared as `fullstack-dev-skills`; corrected to `fullstack-dev-skills@fullstack-dev-skills`, including the QUICKSTART uninstall troubleshooting step, closing #234 (#236)
- README banner (capsule-render URL) still displayed 66 skills after the v0.4.16 release; the counts are URL-encoded inside the image URL where no `<!-- SKILL_COUNT -->` marker can live, so `update-docs.py` never touched them. The script now rewrites the banner's `desc=` parameter from computed counts

### Contributors
- @shijian0-eng: Corrected the marketplace name in plugin install commands across the README, QUICKSTART, and docs site (#236)
- @johnjehiel: Reported the failing plugin install command (#234)
- @KoreaMango: Replaced the legacy Riverpod `StateNotifier` example in `flutter-expert` with the modern `Notifier` pattern (#237)

## [0.4.16] - 2026-08-07

### Added
- New skill: `django-storages-s3` — production AWS S3 file storage for Django with `django-storages` and `boto3`. Covers the Django 4.2+ `STORAGES` dict, public/private custom backends, presigned GET/POST URLs, CloudFront integration, a least-privilege IAM policy, and S3 mocking (`InMemoryStorage`/`moto`). Cross-referenced with `django-expert` (#218)
- `ReferencePathChecker` in `scripts/validate-skills.py`: validates that file paths cited in skill markdown (backtick paths and markdown links) resolve relative to the containing file or the skill root. Broken paths previously failed silently when an agent tried to load deferred reference content; this class of bug has now recurred across several releases and is guarded automatically in CI and `make validate`
- `devops-engineer`: new `references/gitlab-ci.md` covering GitLab CI/CD best practices (pipeline dedup via `workflow:rules`, `needs:` DAG, cache vs artifacts, CI/CD components, environments, OIDC secrets, runner isolation, MR-widget reporting) plus a routing-table row; the GitLab counterpart to the existing GitHub Actions reference (#219)

### Changed
- `devops-engineer/references/gitlab-ci.md`: post-merge patch replacing the kaniko build example with BuildKit rootless (`moby/buildkit:rootless` + `buildctl-daemonless.sh` with registry cache) and noting kaniko's archived status in the core principles; kaniko is unmaintained and should not be the recommended build path

### Fixed
- `vue-expert-js/SKILL.md`: three shared-Vue reference paths pointed at `vue-expert/references/*.md`, which does not resolve from the skill directory; corrected to `../vue-expert/references/*.md` (#225)
- `react-expert/references/migration-class-to-modern.md`: self-referencing path `react-expert/references/server-components.md` corrected to `references/server-components.md` (#225)
- `fastapi-expert/references/migration-from-django.md`: cross-reference to legacy-modernizer used an absolute-style path (`/skills/legacy-modernizer/...`) that resolves nowhere; corrected to `../legacy-modernizer/references/migration-strategies.md`. Found by the new `ReferencePathChecker` audit
- `nestjs-expert/references/migration-from-express.md`: cross-reference to legacy-modernizer's strangler-fig reference was a hardcoded contributor-machine absolute path (`/Users/.../claude-skills/skills/...`); corrected to `../legacy-modernizer/references/strangler-fig-pattern.md`. Caught by `ReferencePathChecker` on CI's clean runner; the checker now rejects absolute paths unconditionally so a stale local clone can never mask one
- `site/package-lock.json`: applied `npm audit fix` to clear docs-site dependency vulnerabilities (14 findings down to 9; the remainder stem from advisories published after the fix was cut). Verified via clean `npm ci`, `npm audit`, and a successful 98-page site build before merge (#220)
- `site/package-lock.json`: follow-up fresh `npm audit fix` clearing post-July advisories (9 findings down to 5). The remaining 5 require a semver-major Astro 7 upgrade (cascading @astrojs/starlight and @astrojs/mdx majors) and are dev-server/SSR-context advisories with low exposure for a statically built site; tracked as separate upgrade work
- `rag-architect/SKILL.md`: reranking example instantiated the Cohere client with a hard-coded `"YOUR_API_KEY"` placeholder; now reads `COHERE_API_KEY` from the environment with a note on secrets handling, closing #210 (#216)
- `terraform-engineer/SKILL.md`: core workflow allowed proceeding from `terraform plan` straight to `terraform apply`; now requires presenting a plan summary (highlighting destructive actions) and receiving explicit user approval before apply, refusing when approval is withheld, closing #211 (#213)
- `devops-engineer/SKILL.md`: the "never deploy to production without explicit approval" constraint was not operationalized in the core workflow; the deploy step now determines the target environment and, for production or customer-facing targets, presents the deployment summary and rollback plan and requires explicit user approval before running deployment commands, closing #196 and #212

### Contributors
- @vasugarg09: Fixed broken relative reference paths in `vue-expert-js` and `react-expert` (#225)
- @chgreer1070: Patched docs-site dependency vulnerabilities via `npm audit fix` (#220)
- @kasymovpost: GitLab CI/CD best-practices reference for devops-engineer (#219)
- @awais786: New `django-storages-s3` skill: production S3 file storage for Django (#218)
- @snvtac: Replaced hard-coded Cohere API key placeholder in `rag-architect` with environment lookup (#216)
- @SergiuLupaiescu: Added user-approval gate between `terraform plan` and `apply` in `terraform-engineer` (#213)
- @specterslient95-lgtm: Reported the missing plan/apply approval gate (#211) and the non-operationalized production-deploy constraint (#196, #212)

## [0.4.15] - 2026-05-20

### Fixed
- `commands/project/execution/complete-ticket.md`: corrected YAML frontmatter that failed strict parsing in oh-my-pi and the GitHub renderer. Two issues: unquoted double quotes around `"In Review"` were interpreted as a quoted-string opener with trailing junk, and `argument-hint: [ticket-key] (optional...)` led with `[` which opens a flow-style sequence and then failed on the prose tail. Wrapped both values in matching outer quotes (#193)

### Added
- `CommandFrontmatterChecker` in `scripts/validate-skills.py`: strict-parses YAML frontmatter on every `commands/**/*.md` with PyYAML (no fallback to the lenient simple parser, which had been masking these bugs). Runs as part of the workflow validation pass.

### Contributors
- @rlex: Reported broken YAML frontmatter in `complete-ticket.md` after the `0.4.14` release surfaced the parse error in oh-my-pi (#193)

## [0.4.14] - 2026-05-01

### Fixed
- `postgres-pro` reference docs: corrected invalid column references in `pg_stat_user_tables` and `pg_stat_user_indexes` query examples (`tablename` → `relname`, `indexname` → `indexrelname`) so the snippets actually run. Hardened identifier assembly with `format('%I.%I', schemaname, relname)` for safety against quoted/case-sensitive identifiers. Clarified the `VACUUM FREEZE` comment to note it operates on the current database, not the entire cluster (#191)

### Contributors
- @sobstel: Fix invalid `pg_stat_*` column references and `VACUUM FREEZE` scope comment in `postgres-pro` references (#191)

## [0.4.13] - 2026-04-28

### Added
- Canonical Documentation backlink at the bottom of every `SKILL.md` linking to the docs site (`[Documentation](https://jeffallan.github.io/claude-skills/skills/{domain}/{skill-name}/)`), so skill aggregators (skills.sh, etc.) that consume raw source markdown render a real `<a href>` backlink to the docs site for SEO. The docs build pipeline (`syncSkillPages` in `site/scripts/sync-content.mjs`) strips this line at build time, so the docs site, public markdown mirrors, `llms.txt`, and `llms-full.txt` render cleanly without self-references. Documented the convention in CLAUDE.md.

## [0.4.12] - 2026-04-21

### Added
- Curated cross-references for 7 hub skills: 22 back-references added for agent routing quality (closes #68)
  - `devops-engineer`: terraform-engineer, kubernetes-specialist, sre-engineer, monitoring-expert, security-reviewer
  - `fullstack-guardian`: secure-code-guardian, architecture-designer, react-expert, typescript-pro
  - `test-master`: debugging-wizard, code-reviewer, feature-forge
  - `database-optimizer`: postgres-pro, graphql-architect
  - `security-reviewer`: api-designer, mcp-developer
  - `architecture-designer`: microservices-architect, code-reviewer
  - `kubernetes-specialist`: terraform-engineer, security-reviewer, chaos-engineer

### Changed
- Bumped 7 hub skills from v1.1.0 → v1.1.1 (cross-reference updates)
- Added Prettier markdown formatting to pre-commit hooks, CI, and Makefile — covers `skills/`, `docs/`, and root `.md` files; excludes `commands/` (prompt templates) (#158)
- Documented linting and formatting conventions in CONTRIBUTING.md with Make targets (#158)
- Added explicit `name:` frontmatter to 9 workflow commands across `retrospectives/`, `discovery/`, `planning/`, and `execution/` directories — documents intent and protects against filename renames (filename-derived fallback was already working correctly) (#182, #183, #184, #185)

### Fixed
- README: restored the broken link to the Workflow Commands Reference docs. The paragraph began with `<!-- WORKFLOW_COUNT -->`, which CommonMark parses as an HTML block and disables inline markdown, causing the embedded link to render as literal text (#180)
- `commands/common-ground/COMMAND.md`: added explicit `name: common-ground` so the slash command registers as `/common-ground`. Without it, Claude Code derived the name from the filename (`COMMAND.md`) and registered it as `/COMMAND` (#186)

### Contributors
- @modir: Fix broken Workflow Commands docs link in README (#180)
- @xiaolai: Add missing `name:` frontmatter fields across workflow commands (#182, #183, #184, #185, #186)

## [0.4.11] - 2026-03-23

### Added
- Context management reference (`prompt-engineer/references/context-management.md`) covering attention budgets, lost-in-the-middle mitigation, four-bucket context tiering, KV-cache optimization, observation masking, and degradation metrics (#168)

### Changed
- Updated `prompt-engineer` skill (v1.1.0 → v1.2.0): added context management routing, expanded triggers, added `rag-architect` and `debugging-wizard` to related skills
- Total reference files: 365 → 366

### Contributors
- @Genius-apple: Context management content adapted from the context-engineer skill submission (#168)

## [0.4.10] - 2026-03-06

### Changed
- Improved skill quality across 65 skills via Tessl review optimization (#172)
  - Expanded descriptions with capability verbs (what it does + when to use it)
  - Removed redundant "Role Definition" and "When to Use This Skill" sections
  - Added structured workflow validation checkpoints with failure recovery loops
  - Added inline code examples demonstrating key patterns per technology
  - Tightened MUST DO / MUST NOT DO constraints with rationale
  - Removed "Knowledge Reference" keyword lists (absorbed into descriptions and triggers)
- Narrowed Description Trap from "trigger-only" to "no process steps" — capability verbs now permitted in descriptions per AgentSkills.io spec
- Updated description format to `[Brief capability statement]. Use when [triggering conditions].`
- Validator now checks `"Use when" in description` instead of `startswith("Use when")`
- Standardized README links from HTML to Markdown, improved Quick Start readability (#166)

### Fixed
- Fixed stale counts on docs site landing page (65 → 66 skills, 357 → 365 references)
- Added Astro site files to `update-docs.py` release automation so counts stay in sync

### Contributors
- @popey: Improve skill quality across 65 skills via Tessl review (#172)
- @hasan613: Standardize README links and improve Quick Start section (#166)

## [0.4.9] - 2026-02-24

### Added
- Issue linking documentation in `atlassian-mcp/references/jira-queries.md` with parameter semantics, code examples, and anti-patterns (#163)

### Changed
- Updated `php-pro` Symfony console command example to use framework's built-in exception handling (#164)
- Added Framework Idiom Principle to CLAUDE.md reference file standards
- Added inline `jira_create_issue_link` parameter hints to `approve-synthesis` and `create-implementation-plan` commands (#163)

### Fixed
- Fixed reversed Jira "Blocks" link parameters — `inward_issue_key` is the blocker, `outward_issue_key` is the blocked issue (#163)
- Fixed nested code block rendering in `prompt-engineer` skill's CoT example (#160)

### Contributors
- @wiretail: Report and document reversed Jira issue link semantics (#163)
- @Big-Shark: Update console example in symfony-patterns (#164)
- @fiberproduct: Fix nested code block formatting in prompt-patterns.md (#160)

## [0.4.8] - 2026-02-17

### Added
- 🎉 **Milestone:** Appeared on [GitHub Weekly Trending](https://github.com/Jeffallan/claude-skills/discussions/148) repos (#8 overall)

### Changed
- Added Agent Skills CLI as alternative installation method in QUICKSTART.md (#151)
- Upgraded GitHub Actions for Node 24 compatibility (#146)
  - `actions/checkout` v4 → v6
  - `actions/setup-node` v4 → v6
  - `actions/setup-python` v5 → v6
- Upgraded `actions/upload-pages-artifact` v3 → v4 (#147)

### Fixed
- Removed incorrect Python/Pydantic V1 reference from `php-pro` skill MUST NOT DO section (#154)

### Contributors
- @salmanmkc: Upgrade GitHub Actions for Node 24 compatibility (#146)
- @salmanmkc: Upgrade GitHub Actions to latest versions (#147)
- @Karanjot786: Add Agent Skills CLI installation method (#151)
- @Aivanaso: Remove copy-paste error from php-pro skill (#154)

## [0.4.7] - 2026-02-08

### Added
- Bidirectional cross-reference validation in `validate-skills.py` (closes #100)
  - `CrossRefChecker` class: warns when skill A references B but B doesn't reference A
  - Orphan detection: warns about skills with no incoming or outgoing references
  - New `--check crossrefs` CLI option for isolated cross-reference validation
  - All issues are WARNING severity (advisory, won't fail CI)

### Changed
- Upgraded Code of Conduct to Contributor Covenant v2.1 (closes #131)
- Refactored `CrossRefChecker._build_graph()` to reuse `BaseChecker._extract_frontmatter()`

## [0.4.6] - 2026-02-08

### Added
- `the-fool` — domain-agnostic critical reasoning skill with 5 modes (Socratic questioning, dialectic synthesis, pre-mortem, red team, evidence audit)
  - Two-step `AskUserQuestion` mode selection for 5 modes within 4-option constraint
  - 6 reference files: mode-selection-guide, socratic-questioning, dialectic-synthesis, pre-mortem-analysis, red-team-adversarial, evidence-audit
  - Added to Workflow category in SKILLS_GUIDE.md
  - Added Critical Thinking decision tree and Decision Validation workflow

### Fixed
- Fixed `sync-content.mjs` regex in `stripHtmlCommentTags` not stripping version markers (dots in `0.4.x` didn't match `\w+`)
- Fixed social preview generation command in CLAUDE.md release checklist (added `npm install --no-save puppeteer`)

## [0.4.5] - 2026-02-05

### Added
- Added "Mentioned in Awesome Claude Code" badge to README (closes #138)
- Added Awesome Claude Code stat to social preview
- Added `scripts/validate-markdown.py` for detecting markdown parsing errors
  - Checks for HTML comments breaking tables, unclosed code blocks, missing table separators, column count mismatches
  - Integrated into CI workflow and release checklist

### Fixed
- Fixed markdown bold formatting rendering as raw `**` in README.md (#139)
- Fixed minor syntax error in skill YAML frontmatter (#137)
- Fixed incorrect JQL syntax in epic planning workflows (`Parent =` → `"Epic Link" =`)
  - Affected: `create-epic-plan`, `create-epic-discovery`, `WORKFLOW_COMMANDS.md`
- Fixed markdown parsing errors across skill files:
  - Moved HTML comments above tables in `code-reviewer` and `debugging-wizard` skills
  - Added missing closing code fences in `incident-chaos`, `mysql-tuning`, `postgresql-tuning`
  - Escaped pipe character in `php-pro/modern-php-features.md` table

### Contributors
- @hesreallyhim: Featured in Awesome Claude Code (#138)
- @hesreallyhim: Fix formatting and links in README.md (#139)
- @hesreallyhim: fix: minor syntax error in .md yaml frontmatter (#137)

## [0.4.4] - 2026-02-03

### Fixed
- Replaced CONTRIBUTORS.md reference with GitHub contributors link in CONTRIBUTING.md (closes #130)

### Changed
- Refactored `validate-skills.py` with Python 3.11+ best practices (closes #133)
  - Extracted `FrontmatterResult` dataclass and `_extract_frontmatter()` helper to eliminate duplicate parsing
  - Created `MetadataEnumChecker` generic base class for enum field validators
  - Compiled regex patterns at module level for performance
  - Modernized type hints (`X | None` syntax) and added `DFSColor` IntEnum
- `update-docs.py` now auto-bumps version in ROADMAP "Last updated" line
- Added `__pycache__/` to `.gitignore`
- Added AdaL CLI (SylphAI) to supported agents table (#135)

### Contributors
- @liyin2015: docs: add AdaL CLI to supported agents (#135)

## [0.4.3] - 2026-02-03

### Added
- Documentation site built with Astro Starlight (`site/`) (closes #106)
  - Custom GitHub stars component with live API fetch
  - View as Markdown toggle for skill pages
  - SEO metadata improvements
- Automated release workflow `.github/workflows/release.yml` (closes #107)
  - Triggers on version tag push (`v*`)
  - Validates using reusable workflow
  - Extracts release notes from CHANGELOG.md
  - Builds and deploys docs site to GitHub Pages
  - Creates GitHub Release with extracted notes
- YAML workflow definitions and DAG manifest for project commands (`commands/`) (closes #124)
- `related-skills` field in skill frontmatter metadata (closes #69)
- `scripts/migrate-frontmatter.py` for bulk skill metadata updates
- Local skill development guide (`docs/local_skill_development.md`)

### Changed
- Restructured primary docs, workflow docs, and skill files
- Rewrote ROADMAP.md with re-triaged GitHub issues
- Extended `validate-skills.py` with related-skills validation
- Documentation tone consistency improvements (closes #132)
- Fixed broken links and missing references in cloud-architect skill
- Added links in SKILLS_GUIDE.md

## [0.4.2] - 2026-01-29

### Added
- 4 new reference files for vue-expert-js skill (closes #97):
  - composables-patterns.md: Custom composables, ref/reactive patterns, lifecycle hooks
  - component-architecture.md: Props, emits, slots, provide/inject, dynamic components
  - state-management.md: Pinia setup, store patterns, reactive state
  - testing-patterns.md: Vitest/Vue Test Utils, component mounting, mocking
- `version.json` for centralized version and count management
- `scripts/update-docs.py` for automated documentation updates with marker-based replacement
- `scripts/validate-skills.py` for skill YAML and reference file validation
- HTML comment markers in documentation files for explicit count replacement (fixes #99)
- `AskUserQuestions` tool integration in feature-forge skill for structured elicitation during discovery, interview, and validation phases (closes #102)
- Multi-agent pre-discovery pattern in feature-forge for launching parallel Task subagents with domain-specific skills before the specification workshop (closes #102)
- `discovery-for-feature-forge.md` example prompt for multi-agent discovery workflow
- Reusable GitHub Actions validation workflow `.github/workflows/validate.yml` (closes #105)
- CI workflow `.github/workflows/ci.yml` triggering on PRs and pushes to main (closes #105)
- CI status badge in README
- Bloc state management reference for flutter-expert skill (#117)

### Changed
- Total reference files: 351 → 356
- Clarified `npx add-skill` installation and slash command limitations in README (#96)
- `update-docs.py` now uses `<!-- MARKER -->...<!-- /MARKER -->` tags instead of broad regex patterns
- Documentation files (README.md, QUICKSTART.md, ROADMAP.md, social-preview.html) updated with markers
- feature-forge interview flow rewritten to alternate between structured `AskUserQuestions` and open-ended elicitation
- feature-forge constraints updated to require `AskUserQuestions` for structured choices
- Minor README tidying
- Non-standard headers (`Reference for:`, `Load when:`) removed from 337 reference files (closes #104)
- `non-standard-headers` validation promoted from warning to error in `validate-skills.py`

### Fixed
- Pattern matching in `update-docs.py` no longer incorrectly matches inline comments like `# 6 reference files` in project structure trees (fixes #99)
- Missing version comparison link for v0.4.1 in CHANGELOG (#116)

### Contributors
- @thomassamoul: feat: add bloc state management to flutter expert (#117)
- @Coopyrightdmin: fix: add missing version link for v0.4.1 (#116)
- @Chidwan3578: docs: clarify npx add-skill installation (#96)

## [0.4.1] - 2026-01-19

### Added
- 50 new reference files for 10 skills:
  - atlassian-mcp (5 files): MCP server setup, Jira queries, Confluence operations, authentication, workflows
  - fine-tuning-expert (5 files): LoRA/PEFT, dataset preparation, hyperparameters, evaluation, deployment
  - ml-pipeline (5 files): Feature engineering, training pipelines, experiment tracking, orchestration, validation
  - pandas-pro (5 files): DataFrame operations, data cleaning, aggregation, merging, performance
  - prompt-engineer (5 files): Prompt patterns, optimization, evaluation frameworks, structured outputs, system prompts
  - rag-architect (5 files): Vector databases, embedding models, chunking strategies, retrieval optimization, evaluation
  - salesforce-developer (5 files): Apex development, LWC, SOQL/SOSL, integrations, deployment
  - shopify-expert (5 files): Liquid templating, Storefront API, app development, checkout, performance
  - spark-engineer (5 files): Spark SQL/DataFrames, RDD operations, partitioning, performance tuning, streaming
  - wordpress-pro (5 files): Theme development, plugin architecture, Gutenberg blocks, hooks/filters, security
- Release checklist validation step in CLAUDE.md for YAML and reference integrity checks

### Fixed
- YAML parsing errors in 53 skills caused by unescaped `Keywords:` pattern in descriptions (fixes #93)
- Missing reference files for 10 skills that had routing tables but no actual reference files (fixes #92)

### Changed
- Total reference files: 304 → 351
- Skill descriptions now follow trigger-only format consistently

## [0.4.0] - 2026-01-18

### Added
- New `--graph` flag for `/common-ground` command
  - Generates mermaid flowchart diagrams visualizing Claude's reasoning structure
  - Decision points, chosen paths, alternatives, and uncertainties displayed visually
  - Node colors indicate confidence: green (chosen), yellow (decision point), orange (uncertain), gray (alternative)
- New `references/reasoning-graph.md` reference file (280 lines)
  - Mermaid diagram generation patterns and templates
  - Node types, styling rules, and edge label conventions
  - Complete examples with auth system reasoning tree
- README "Context Engineering" section featuring `/common-ground` command
- README Quick Start callout for `--graph` flag

### Changed
- Updated README header stats to include "Context Engineering"
- Enhanced README Author section with LinkedIn profile links
- Updated project structure documentation to show `commands/common-ground/`
- Total reference files: 301 → 304

## [0.3.2] - 2026-01-16

### Added
- New `/common-ground` command for surfacing Claude's hidden assumptions (#88)
  - Two-phase interactive flow (Surface & Select, Adjust Tiers)
  - Assumption classification by Type (stated/inferred/assumed/uncertain)
  - Confidence tiers (ESTABLISHED/WORKING/OPEN)
  - `--list` and `--check` flags for quick access
  - Ground file storage in ~/.claude/common-ground/
  - Introduced hybrid command pattern (COMMAND.md + references/) for complex commands
- New `/approve-synthesis` command for reviewing and approving synthesis documents (#87)
  - Reviews proposed tickets from synthesis
  - Resolves blocking decisions before ticket creation
  - Allows add/remove/modify of tickets before Jira creation
  - Creates approved tickets in Jira
- New `vue-expert-js` skill for JavaScript-only Vue development (#86)
  - JSDoc typing patterns for Vue components
  - Runtime prop validation

### Changed
- Split `/synthesize-discovery` workflow into two commands (#87)
  - `/synthesize-discovery` now creates synthesis document with proposed tickets
  - `/approve-synthesis` handles decision resolution and Jira ticket creation
- Enhanced `vue-expert` skill with mobile and build tooling (#86)
  - Quasar framework patterns for mobile-first development
  - Capacitor native plugin integration
  - PWA service workers and offline strategies
  - Vite build configuration and optimization
  - Updated Nuxt reference with Custom SSR + Fastify patterns
- Total skills: 64 → 65
- Total reference files: 298 → 301
- Total project commands: 8 → 9

## [0.3.1] - 2025-12-26

### Changed
- Moved legacy workflow commands from `.claude/commands/` to `.claude/old-commands/legacy/` to avoid polluting the user's command namespace when installing the plugin
- Workflow commands remain available via the plugin's `commands/project/` directory structure for programmatic use

## [0.3.0] - 2025-12-26

### Added
- **8 project workflow commands** organized into 4 phases:
  - **Discovery:** `create-epic-discovery`, `synthesize-discovery` - Research and validate requirements
  - **Planning:** `create-epic-plan`, `create-implementation-plan` - Analyze codebase and create execution plans
  - **Execution:** `execute-ticket`, `complete-ticket` - Implement and complete individual tickets
  - **Retrospectives:** `complete-epic`, `complete-sprint` - Generate reports and close work items
- New `commands/project/` directory structure with organized subfolders
- Comprehensive workflow documentation (`docs/WORKFLOW_COMMANDS.md`) with mermaid diagrams
- Atlassian MCP server setup guide (`docs/ATLASSIAN_MCP_SETUP.md`)
- Jira integration for ticket management (read tickets, update status, transitions)
- Confluence integration for document publishing across all workflow phases
- Mandatory checkpoint system with user approval gates at each phase
- 10 new skills bringing total to 64:
  - salesforce-developer, shopify-expert, wordpress-pro, atlassian-mcp
  - pandas-pro, spark-engineer, ml-pipeline, prompt-engineer, rag-architect, fine-tuning-expert

### Changed
- Updated `plugin.json` and `marketplace.json` with `commands` field
- Added project management keywords (jira, confluence, epic-planning, sprint, discovery, retrospectives)
- Updated README with project workflow commands section and updated project structure
- Total skills: 54 → 64 (19% increase)
- Total reference files: 284 → 298

## [0.2.0] - 2025-12-14

### Added
- **35 new skills** converted from agents:
  - **Languages (12):** python-pro, typescript-pro, javascript-pro, golang-pro, rust-engineer, sql-pro, cpp-pro, swift-expert, kotlin-specialist, csharp-developer, php-pro, java-architect
  - **Frameworks (7):** nextjs-developer, vue-expert, angular-architect, spring-boot-engineer, laravel-specialist, rails-expert, dotnet-core-expert
  - **Infrastructure (5):** kubernetes-specialist, terraform-engineer, postgres-pro, cloud-architect, database-optimizer
  - **API/Architecture (5):** graphql-architect, api-designer, websocket-engineer, microservices-architect, mcp-developer
  - **Operations (3):** sre-engineer, chaos-engineer, cli-developer
  - **Specialized (3):** legacy-modernizer, embedded-systems, game-developer
- **193 new reference files** across all new skills
- Comprehensive language-specific patterns for 12 programming languages
- Framework-specific best practices for 7 additional frameworks
- Infrastructure-as-code and cloud architecture patterns
- Modern API design and microservices architecture patterns

### Enhanced
- **test-master:** Added QA methodology, automation frameworks, performance testing, security testing
- **code-documenter:** Added documentation systems, API documentation patterns, technical writing standards
- **devops-engineer:** Added platform engineering, deployment strategies, incident response procedures
- **monitoring-expert:** Added performance testing, profiling techniques, capacity planning
- **security-reviewer:** Added penetration testing, infrastructure security, compliance scanning
- **fullstack-guardian:** Added API design standards, architecture decision records, comprehensive deliverables checklist

### Changed
- Total skills: 19 → 54 (184% increase)
- Total reference files: 91 → 284 (212% increase)
- Expanded tech stack coverage to 25+ frameworks
- Added 12 programming languages with deep expertise
- Enhanced decision trees and skill routing

## [0.1.0] - 2025-12-14

### Added
- Progressive disclosure architecture for all 19 skills
- 91 reference files across all skills for contextual loading
- Routing tables in each SKILL.md pointing to domain-specific references

### Changed
- Refactored all SKILL.md files to lean format (~80-100 lines each)
- 50% token reduction on initial skill load
- Updated CONTRIBUTING.md with progressive disclosure guidelines
- Rewrote README.md with architecture documentation and improved structure

## [0.0.4] - 2025-12-14

### Changed
- Optimized all 19 skills with modern patterns
- Framework version updates (React 19, Pydantic V2, Django 5.0, Flutter 3+)
- ~42% token efficiency improvements across all skills
- Standardized frontmatter schema (triggers, role, scope, output-format)

## [0.0.3] - 2025-10-20

### Changed
- Updated plugin.json marketplace schema
- Set release version for plugin distribution

## [0.0.2] - 2025-10-20

### Fixed
- Restructured to correct Claude Code plugin format
- Fixed plugin directory structure

## [0.0.1] - 2025-10-20

### Added
- Initial release with 19 comprehensive skills
- **Original Development Skills** (6): DevOps Engineer, Feature Forge, Fullstack Guardian, Spec Miner, Test Master, Code Documenter
- **Testing & E2E** (1): Playwright Expert
- **Backend Framework Skills** (3): NestJS Expert, Django Expert, FastAPI Expert
- **Frontend & Mobile Skills** (3): React Expert, React Native Expert, Flutter Expert
- **Workflow Skills** (4): Debugging Wizard, Monitoring Expert, Architecture Designer, Code Reviewer
- **Security Skills** (2): Secure Code Guardian, Security Reviewer
- Comprehensive documentation (README, SKILLS_GUIDE, CONTRIBUTING)
- MIT License

### Tech Stack Coverage
- Languages: TypeScript, JavaScript, Python, Dart, Go
- Backend: NestJS, Django, FastAPI, Express
- Frontend: React, React Native, Flutter
- Testing: Jest, Playwright, Pytest, React Testing Library
- DevOps: Docker, Kubernetes, CI/CD
- Monitoring: Prometheus, Grafana, ELK, DataDog
- Security: OWASP Top 10, SAST tools

[Unreleased]: https://github.com/jeffallan/claude-skills/compare/v0.7.1...HEAD
[0.7.1]: https://github.com/jeffallan/claude-skills/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/jeffallan/claude-skills/compare/v0.6.2...v0.7.0
[0.6.2]: https://github.com/jeffallan/claude-skills/compare/v0.6.1...v0.6.2
[0.6.1]: https://github.com/jeffallan/claude-skills/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/jeffallan/claude-skills/compare/v0.5.4...v0.6.0
[0.5.4]: https://github.com/jeffallan/claude-skills/compare/v0.5.3...v0.5.4
[0.5.3]: https://github.com/jeffallan/claude-skills/compare/v0.5.2...v0.5.3
[0.5.2]: https://github.com/jeffallan/claude-skills/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/jeffallan/claude-skills/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/jeffallan/claude-skills/compare/v0.4.22...v0.5.0
[0.4.22]: https://github.com/jeffallan/claude-skills/compare/v0.4.21...v0.4.22
[0.4.21]: https://github.com/jeffallan/claude-skills/compare/v0.4.20...v0.4.21
[0.4.20]: https://github.com/jeffallan/claude-skills/compare/v0.4.19...v0.4.20
[0.4.19]: https://github.com/jeffallan/claude-skills/compare/v0.4.18...v0.4.19
[0.4.18]: https://github.com/jeffallan/claude-skills/compare/v0.4.17...v0.4.18
[0.4.17]: https://github.com/jeffallan/claude-skills/compare/v0.4.16...v0.4.17
[0.4.16]: https://github.com/jeffallan/claude-skills/compare/v0.4.15...v0.4.16
[0.4.15]: https://github.com/jeffallan/claude-skills/compare/v0.4.14...v0.4.15
[0.4.14]: https://github.com/jeffallan/claude-skills/compare/v0.4.13...v0.4.14
[0.4.13]: https://github.com/jeffallan/claude-skills/compare/v0.4.12...v0.4.13
[0.4.12]: https://github.com/jeffallan/claude-skills/compare/v0.4.11...v0.4.12
[0.4.11]: https://github.com/jeffallan/claude-skills/compare/v0.4.10...v0.4.11
[0.4.10]: https://github.com/jeffallan/claude-skills/compare/v0.4.9...v0.4.10
[0.4.9]: https://github.com/jeffallan/claude-skills/compare/v0.4.8...v0.4.9
[0.4.8]: https://github.com/jeffallan/claude-skills/compare/v0.4.7...v0.4.8
[0.4.7]: https://github.com/jeffallan/claude-skills/compare/v0.4.6...v0.4.7
[0.4.6]: https://github.com/jeffallan/claude-skills/compare/v0.4.5...v0.4.6
[0.4.5]: https://github.com/jeffallan/claude-skills/compare/v0.4.4...v0.4.5
[0.4.4]: https://github.com/jeffallan/claude-skills/compare/v0.4.3...v0.4.4
[0.4.3]: https://github.com/jeffallan/claude-skills/compare/v0.4.2...v0.4.3
[0.4.2]: https://github.com/jeffallan/claude-skills/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/jeffallan/claude-skills/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/jeffallan/claude-skills/compare/v0.3.2...v0.4.0
[0.3.2]: https://github.com/jeffallan/claude-skills/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/jeffallan/claude-skills/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/jeffallan/claude-skills/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/jeffallan/claude-skills/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/jeffallan/claude-skills/compare/v0.0.4...v0.1.0
[0.0.4]: https://github.com/jeffallan/claude-skills/compare/v0.0.3...v0.0.4
[0.0.3]: https://github.com/jeffallan/claude-skills/compare/v0.0.2...v0.0.3
[0.0.2]: https://github.com/jeffallan/claude-skills/compare/v0.0.1...v0.0.2
[0.0.1]: https://github.com/jeffallan/claude-skills/releases/tag/v0.0.1
