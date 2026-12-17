# intake:adjudicate

**Options:** what follows the procedure name in `intake <procedure> ...`, passed on in the brief: none.

Judge every observation in one shard and write one verdict per observation id to `docs/intake-observations/<slug>.verdicts.json`. A writer recorded what the code does and never decided whether it is wrong; you decide, by reading the code yourself. **Write only the verdict file, skip no id, and treat the writer's `hint` as a lead, never as a verdict.** `rubric` commands file what you decide: defects into the findings tracker and each doc's Gotchas, debt into the tech-debt list, `unknown` into the tracker's Open questions.

Read `${CLAUDE_PLUGIN_ROOT}/references/intake/observations.md` (the Observation and Verdict schemas) and `${CLAUDE_PLUGIN_ROOT}/references/intake/severity.md` (how to rate) before Phase 1. For an observation about who can reach an operation, also read the default rules in `${CLAUDE_PLUGIN_ROOT}/references/intake/access-control.md`.

`rubric <command>` below means `uv run -q --no-project --python ">=3.11" "${CLAUDE_PLUGIN_ROOT}/runtime/rubric.pyz" <command>`.

## When to use

Run once per shard, started by the `intake` command as each doc or testing item commits its observations, so judging runs beside the next wave. Run again in re-adjudication mode for one id when `rubric intake-test-results` lists it in `readjudicate.json`.

## Skills to load

- **`fullstack-dev-skills:code-reviewer`**: read the code at each `where` and decide whether its behaviour is wrong.

## Input

The brief gives:

- **The shard:** one `docs/intake-observations/<slug>.json`, every observation one doc or testing item recorded.
- **The verdict file** to write: `docs/intake-observations/<slug>.verdicts.json`.

In re-adjudication mode the brief instead gives one id, its observation, its current verdict (of any kind, since a testing writer may contradict an id it was not routed), and the result that contradicts it (`test`, `outcome`, `note`).

## Workflow

### Phase 1: Read the code

For each observation, read the symbol at `where` and what it calls, then check every `evidence` item: open the `ref` and confirm the `outcome` says what the code does. Check each `intent` item the same way. Find who reaches the behaviour (the route or screen and its guard) when `reach` leaves it vague. Read the `hint` last: follow the lead it gives, and confirm or drop it by the code.

You may run an existing test or a probe to settle a question, in a scratch copy outside the repo (`git worktree add --detach "$TMPDIR/adj-<slug>"`) or with commands that change nothing. Never edit the repo.

### Phase 2: Decide

Pick exactly one verdict per id, by the first rule that fits:

1. **`defect`**: the code does something a row of `severity.md` covers, Low included. A feature that errors or does nothing, a record saved wrong, data shown to someone who shouldn't see it, a control someone gets past, results that differ between runs or between two paths to the same thing; and equally a hardening gap, dead code, an unused field, drift (models against migrations, a setting against its docs), an inconsistency, a name that says the opposite of what the code does, a feature the app plainly needs and lacks (a record nobody can switch off), a result that is right today only because two separate rules happen to agree (a label keyed on a permission that matches it by chance), or a missing practice, each Low unless a higher row fits. A harm another finding also causes is still its own defect when the mechanism differs: judge it here, never pass it on to the other finding. A risk the code shows whose real effect depends on a deployment value you can't see (a setting read from the environment, a server config outside the repo) is still a `defect`: give it `confidence: suspected` and end its `impact` with `Open question: <the value to check>`. A deployment value nobody knows never makes it `unknown`.
2. **`intended`**: an `intent` item states the behaviour is wanted: an existing test that asserts it, a setting the project chose and named, a doc line, a comment that says why, or a UI label. Cite that item in `reason`. None of these is intent:
   - a TODO, FIXME or "temporary" comment: it marks known-unfinished work, so the behaviour is a `defect`, usually Low, with `confidence: suspected`;
   - a template or example file (`.env.example`, a sample config): it shows what a deploy needs, never that a committed value is safe;
   - a user story or checklist line, ticked or not, when the behaviour breaks something a user does;
   - a library default;
   - the code merely being written that way (a field's type, a model's shape, an explicit argument nothing explains).

   With no valid intent item, a behaviour any `severity.md` row covers is a `defect`, whatever the writer's `intent` list holds. `intended` needs an intent item that covers every behaviour `does` states: when it covers only part, judge the observation a `defect` for the part it leaves out, and name the covered part in `reason`.
3. **`debt`**: only a code-quality measure (complexity, duplication, a lint count) with no behaviour attached. `reason` names the measure and its value. When in doubt between `debt` and a Low `defect`, it is a `defect`.
4. **`unknown`**: the code and the intent items can't settle it, because the right behaviour hangs on a rule nobody wrote down. Write `question` so the owner can answer it in one line, and `best_guess` as one of the other three verdicts with its reason.

**Role and active-flag changes.** A route or form that changes an account's role or active flag is a `defect` when it lets a caller give any account, their own included, a role above the caller's own, or when nothing stops the last holder of a role only one account holds (the only admin or superuser) from removing that role or deactivating the account. Staff already being able to edit other accounts does not make it `intended`.

**Framework admin screens.** A framework's admin site (Django admin and the like) that leaves out a field the app manages through its own screens or API is not a `defect` on that ground alone. Judge what the admin lets someone do, not what it leaves off the page.

**Data migrations.** A migration that repoints a key, or reads stored values in a new way, with no data migration is a `defect` when rows saved before it stay right only if two id sequences happen to match. Whether such rows exist in the deployed database doesn't change the verdict and never makes it `unknown`.

**Locks on finished records.** A rule that stops everyone, the top role included, from deleting a record once it is billed, closed or otherwise finished is `intended` record integrity, not a missing feature. Correcting such a record is a separate question: a record nobody can ever correct is still a `defect`.

A defect needs every field `observations.md` lists for it:

- **`title`**: one plain sentence saying what goes wrong. Each distinct defect gets its own `title`, even at the same `where`: `rubric intake-file` files every defect at one `path::symbol` as one finding with an issue per defect. Within this shard, a second id with the same `where` and the same claim gets `same_as` pointing at the first. Point a `same_as` only at a verdict that is judged, never at another `same_as`: `rubric intake-verdicts` rejects chains, so two adjudicators can't point at each other.
- **`severity`** and **`row`**: rate by "How to rate" in `severity.md` (actor, action, target, data class, level, then adjustments and floors). `row` names the Levels row it matches and any adjustment, as in `Medium, changes Ordinary data of other accounts; no adjustment`.
- **`area`**: the tracker's area word for the feature (`checkout`, `auth`, `billing`), reusing one the tracker already has where it fits.
- **`impact`**: who can do what to whom, in plain terms. **`recommendation`**: the change that makes it right.
- **`confidence`**: `confirmed` when the evidence shows it happening (a probe, a test, a code path with no unknown in it); `suspected` when the code implies it.
- **`test_needed`**: pick the testing item that owns it (`testing-authorization` for a matrix cell, `testing-owasp` for input handling, credentials and settings, `testing-user-flows` for a flow across screens, `testing-features` for the rest) and the lowest layer that shows it. `assert` states the intended behaviour the test checks, so it fails today. Use `{"layer": "evidence", "command", "expect"}` only when no test can show it (a value in a browser console, a file a deploy leaves behind).

Verdict files are committed. For a security defect, `impact`, `recommendation` and `assert` say what is missing and who reaches what; never the exact requests, payloads, tokens or steps.

### Phase 3: Check

Run `rubric intake-verdicts <slug>` and fix every line it prints. It checks one verdict per id, no extra ids, and each verdict's required fields.

### Re-adjudication mode

Rule again on the one id, with the test as new evidence beside the code. When the test shows the code does the right thing, the verdict becomes `intended` (citing the test and any intent item). When the test shows a behaviour the verdict missed (code judged dead that a passing test calls), judge the behaviour the test shows. When the test checked something other than the claim, keep `defect` with the claim, `title` or `test_needed` corrected. When you can't tell which, use `unknown`. Rewrite only that id's entry in the verdict file and leave every other entry as it was.

### Worked examples

Invented apps, one per verdict.

**Defect.** A book-club app: `clubs/views.py::MeetingView.patch` loads the meeting by id and saves the new date with no check that the member belongs to the meeting's club; a probe as a member of another club moved the date.

```json
{"id": "api__api-reference-4", "verdict": "defect", "title": "A member can move another club's meeting date", "severity": "Medium", "area": "meetings", "row": "Medium, changes Ordinary data of other accounts; no adjustment", "impact": "any member can change the meeting date of any club, and that club's members turn up on the wrong day", "recommendation": "check club membership before saving", "confidence": "confirmed", "test_needed": {"layer": "integration", "item": "testing-authorization", "assert": "a member of another club gets 403 and the meeting date is unchanged"}}
```

**Intended.** A shop: `cart/tasks.py::expire_carts` empties carts after 24 hours, and the hint says shoppers may lose items. The intent list holds `settings.py::CART_TTL_HOURS` and `tests/test_cart.py::test_cart_expires_after_a_day`.

```json
{"id": "domain__features-9", "verdict": "intended", "reason": "settings.py::CART_TTL_HOURS names 24 and tests/test_cart.py::test_cart_expires_after_a_day pins it"}
```

**Low defect.** A clinic booking app: `bookings/models.py::Booking.reminder_sent` is a field nothing reads or writes. Reminders go out through a separate log, and none is sent twice. Nothing goes wrong for a patient, yet an unused field is dead code, a Low row.

```json
{"id": "architecture__data-model-12", "verdict": "defect", "title": "Booking.reminder_sent is never read or written", "severity": "Low", "area": "bookings", "row": "Low, dead code; no adjustment", "impact": "a developer may trust the field to say whether a reminder went out, and it always holds its default", "recommendation": "drop the field, or set it where ReminderLog records a send", "confidence": "confirmed", "test_needed": {"layer": "evidence", "command": "grep -rn reminder_sent --include=*.py .", "expect": "only the model and its migration"}}
```

**Low defect, TODO-marked dev setting.** A shop: `shop/settings.py::CORS_ALLOW_ALL_ORIGINS` is `True`, with the comment `# TODO: dev only, lock down before launch`. The writer listed the comment as intent. It says the value should go, so it marks unfinished work, and no request that changes state from another site is shown.

```json
{"id": "config__config-6", "verdict": "defect", "title": "Every origin may call the API cross-site", "severity": "Low", "area": "config", "row": "Low, hardening gap with no exploit path shown; no adjustment", "impact": "any site a shopper visits can read the API's answers that need no sign-in, and the comment says this was meant to end before launch", "recommendation": "list the shop's own origins in CORS_ALLOWED_ORIGINS and drop CORS_ALLOW_ALL_ORIGINS", "confidence": "suspected", "test_needed": {"layer": "integration", "item": "testing-owasp", "assert": "a request from an unlisted origin gets no Access-Control-Allow-Origin header"}}
```

**Debt.** A shop: `checkout/pricing.py::compute_total` has a cyclomatic complexity of 40, and every total the observations and tests name comes out right.

```json
{"id": "architecture__codebase-7", "verdict": "debt", "reason": "complexity: compute_total measures CCN 40, with no wrong total shown"}
```

**Unknown.** The book-club app deletes a member's reviews when the member leaves. No test, doc or label says whether reviews should stay.

```json
{"id": "domain__user-model-3", "verdict": "unknown", "question": "When a member leaves, should their book reviews stay (shown as a former member) or be deleted?", "best_guess": "defect: Review.member deletes on cascade and nothing states that losing the reviews is wanted"}
```

**Suspected by deployment.** The clinic app writes visit reasons into export files named by date under the media root, and `storage.py::MediaStorage` serves them without sign-in when `MEDIA_PUBLIC` is true. `.env.example` sets it true; the deployed value isn't in the repo.

```json
{"id": "security__security-5", "verdict": "defect", "title": "Visit-reason exports can be served without sign-in", "severity": "High", "area": "exports", "row": "High, reads Sensitive data of other accounts; no adjustment", "impact": "when MEDIA_PUBLIC is true, anyone who guesses an export's date-named path reads patients' visit reasons. Open question: is MEDIA_PUBLIC true in production?", "recommendation": "keep exports in private storage and serve them through a signed-in view", "confidence": "suspected", "test_needed": {"layer": "integration", "item": "testing-owasp", "assert": "with MEDIA_PUBLIC true, an export file asked for without a session answers 404"}}
```

## Output

The verdict file, a JSON array with one verdict per observation id in input order. Then a short report:

```
Verdicts: <slug>: <n> defect, <n> intended, <n> debt, <n> unknown
rubric intake-verdicts <slug>: <its output, or "no problems">
Skills loaded: fullstack-dev-skills:code-reviewer
```
