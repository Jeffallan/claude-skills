# Intake observations

Intake keeps observing and judging apart. A doc writer records what the code does as observations, before it writes any prose, and never decides whether a behaviour is a defect. An `adjudicator` agent judges every observation. `rubric` commands file the verdicts: defects into `docs/intake-findings.md`, debt into the tech-debt list, and each doc's Gotchas section. Nothing a writer records can be lost, because every observation gets a verdict and every verdict goes somewhere.

This file is the contract between the writers, the adjudicators, the testing writers and the `rubric` commands.

## Files

All under `docs/intake-observations/`, committed with the item that writes them.

| File | Written by | Holds |
|------|------------|-------|
| `<slug>.json` | the doc's writer (or a testing writer) | the observations behind one doc or one testing item |
| `<slug>.verdicts.json` | the adjudicator for that slug | one verdict per observation id |
| `ids.json` | `rubric intake-file` | observation id to `F-NNN`, so a finding keeps its number through reruns |
| `routes.json` | `rubric intake-route-tests` | each testing item's defect ids |
| `results/<item>.json` | each testing writer | one result per routed id |
| `readjudicate.json` | `rubric intake-test-results` | ids whose test contradicts their verdict |
| `debt.md` | `rubric intake-file` | every `debt` verdict, for `intake:tech-debt` |

`<slug>` is the doc's path under `docs/` without `.md`, with `/` written as `__`: `docs/security/security.md` is `security__security`. A testing item's slug is its item name: `testing-features`.

## Observation

`<slug>.json` is a JSON array of observations:

```json
[
  {
    "id": "security__security-7",
    "doc": "docs/security/security.md",
    "where": "src/shop/views.py::CouponView.post",
    "does": "applies a coupon code any number of times to the same basket",
    "reach": "any signed-in customer, POST /api/coupons/",
    "evidence": [
      {"kind": "code", "ref": "src/shop/views.py:40-52", "outcome": "no check for a coupon already on the basket"}
    ],
    "intent": [],
    "hint": "the coupon model has a single_use flag that nothing reads",
    "surprise": true
  }
]
```

| Field | Required | Meaning |
|-------|----------|---------|
| `id` | yes | `<slug>-<n>`, unique across the run |
| `doc` | yes | the doc the observation backs, or the testing item for a testing writer's observation |
| `where` | yes | the code, as `path::symbol` |
| `does` | yes | what the code does, in plain terms, without judging it; one behaviour per observation, so two behaviours of one symbol (a flag it sets, a timestamp it stamps) are two observations, each judged on its own |
| `reach` | yes | who can reach it and how (the role and the route, command or screen), or `null` for code nothing outside reaches |
| `evidence` | yes, at least one | how you know it does this: `kind` is `code`, `probe`, `test`, `config` or `flow`; `ref` is where; `outcome` is what you saw |
| `intent` | yes, may be empty | what shows it is meant: `kind` is `test`, `flow`, `config`, `comment`, `doc` or `ui`; `ref` and `outcome` as above. An existing test that pins the behaviour, a setting that names the value, a comment, a doc line or a UI label. A TODO, a template or example file, an unticked story and "the library does it by default" are not intent |
| `hint` | no | the writer's lead for the adjudicator: why it might be wrong, what a user would expect. A lead, never a verdict |
| `surprise` | no | `true` when a reader of the code wouldn't expect it. It decides only what the generated Gotchas show |

**What needs an observation.** Every `path::symbol` the doc's prose cites appears in the `where` or an `evidence` `ref` of an observation in the doc's file. One observation may back several citations. A structural fact ("routes are declared in `src/urls.py::urlpatterns`") still needs one; it is judged quickly.

## Verdict

`<slug>.verdicts.json` is a JSON array with one verdict per observation id in `<slug>.json`:

```json
[
  {
    "id": "security__security-7",
    "verdict": "defect",
    "title": "A coupon applies more than once to one basket",
    "severity": "Medium",
    "area": "checkout",
    "row": "Medium, money or stock counts go wrong but can be corrected",
    "impact": "customers can stack one coupon until the basket is free; staff can correct the order before it ships",
    "recommendation": "reject a coupon already on the basket, and honour single_use",
    "confidence": "confirmed",
    "test_needed": {"layer": "integration", "item": "testing-features", "assert": "a second POST of the same code answers 400 and the total is unchanged"}
  }
]
```

| `verdict` | Required fields |
|-----------|-----------------|
| `defect` | `title`, `severity` (`Critical`, `High`, `Medium` or `Low`), `area`, `row` (the `severity.md` row it matches, and any adjustment), `impact`, `recommendation`, `confidence` (`confirmed`: the evidence shows it happening; `suspected`: the code implies it), `test_needed` |
| `intended` | `reason`, citing the `intent` item that shows it is meant |
| `debt` | `reason`: a code-quality measure only (complexity, duplication, a lint count). A hardening gap, dead code, an unused field, drift or an inconsistency is a `defect` at the `severity.md` row that covers it, usually Low |
| `unknown` | `question` for the owner and `best_guess` (one of the other three verdicts, with its reason) |
| any | `same_as`: another observation id with the same `where` and claim, whose own verdict is not a `same_as`; the verdict is taken from that one |

`test_needed` is one of:

- `{"layer": "unit" | "integration" | "e2e", "item": "<testing item>", "assert": "<what the intended-behaviour test asserts>"}`, where `item` is `testing-features`, `testing-authorization`, `testing-owasp` or `testing-user-flows`
- `{"layer": "evidence", "command": "<a command that shows the defect>", "expect": "<what its output shows>"}`, when no test can show it (a value printed in a browser console, a file a deploy leaves behind)

A defect with neither fails `rubric intake-verdicts`.

## Results

`results/<item>.json` is a JSON array with one result per id `routes.json` gives the item:

```json
[
  {"id": "security__security-7", "test": "tests/integration/test_coupons.py::test_F012_coupon_applies_twice_current", "outcome": "confirms"},
  {"id": "features__features-3", "test": "tests/unit/test_cart.py::test_F015_cart_total_current", "outcome": "contradicts", "note": "the total is recomputed on save"},
  {"id": "user-flow-9", "test": null, "outcome": "blocked", "note": "BLOCKED: the flow needs a payment sandbox"}
]
```

`outcome` is `confirms` (the test shows the defect as the verdict states it), `contradicts` (the code does the right thing) or `blocked` (no test could run; `note` says why). A testing writer that finds a new behaviour records it as an observation in `<item>.json`, judged like any other. A testing writer may also report `contradicts` for an observation it was not routed, when a test it wrote shows that observation's behaviour differs from what its verdict says (a passing characterization test that calls code judged dead, for example); that id goes back to the adjudicator the same way.

## Commands

Each prints its problems one per line and exits 0 when there are none, 1 when there are, 2 on bad input.

| Command | When | What it checks or writes |
|---------|------|--------------------------|
| `rubric intake-observations [<slug>]` | after a writer reports, before the commit | every file parses and matches the schema; ids unique across the run; the citation rule (reported, never fails: see below) |
| `rubric intake-verdicts [<slug>]` | after an adjudicator reports | one verdict per observation id, no extra ids; each verdict's required fields; `same_as` points at an id with the same `where` |
| `rubric intake-file` | after every verdict of a wave is in, and again after re-adjudication | writes or updates the tracker entries for each `defect` (every defect whose `where` names the same `path::symbol` merges into one finding for that function: one issue per distinct defect, each with its own What, Impact, Recommendation and Tests line, the finding at the highest issue's severity, its `Surfaced in` naming each doc); keeps `ids.json`, matching a known observation by `where` and `does` before assigning a new number; adds each `unknown` to the tracker's Open questions with its best guess; writes `debt.md`; regenerates each doc's Gotchas between `<!-- gotchas:begin -->` and `<!-- gotchas:end -->` from every `defect` and every observation with `"surprise": true` |
| `rubric intake-route-tests` | before the testing items start | writes `routes.json`: each `defect` id to its `test_needed.item`; an `evidence` defect to none |
| `rubric intake-test-results` | after the testing items | applies each result: `confirms` sets `confidence` to `confirmed` and adds the test to the finding's `Tests:`; `contradicts`, routed or not, goes to `readjudicate.json`; fails when a routed id has no result |

The citation rule (every `path::symbol` the prose cites appears in an observation of that doc) is flag-only until an eval run measures it: `rubric intake-observations` lists each uncovered citation and does not fail on them, and `check:docs` shows them as the flag-only `observation-citations` record.
