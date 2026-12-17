"""Score saved judgment-grader runs against a gold manifest: catch rate, false-flag rate and Cohen's kappa per item.

A maintainer runs the grader three times over the private gold sets (evals/judgment/EVAL.md); this scorer reads the
saved outputs. A score of 0 is a flag. Usage: python scripts/eval_judgment_run.py <eval dir>. Prints JSON; exits 0
when every item meets both bars, 1 when one does not, 2 on bad input.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import eval_common_ground_run
import eval_dir

ITEMS = [f"C{i}" for i in range(1, 13)] + [f"D{i}" for i in range(1, 6)]
LABELS = ("defect", "control")
MIN_CASES = 10
ANCHORS = Path(__file__).resolve().parents[1] / "plugin/references/review/anchors"
# intake's judgment items: one grader per intake check scores them (plugin/references/intake/grading.md)
INTAKE_ITEMS = [f"J{i}" for i in range(1, 16)]
INTAKE_ANCHORS = Path(__file__).resolve().parents[1] / "plugin/references/intake/judgment"
ITEM_SETS = {"review": (ITEMS, ANCHORS), "intake": (INTAKE_ITEMS, INTAKE_ANCHORS)}


def anchor_file(anchors_dir: Path, item: str) -> Path:
    return anchors_dir / f"{item[0].lower()}{int(item[1:]):02d}.md"


def _kappa(pairs: list[tuple[int, int]]) -> float | None:
    """Binary Cohen's kappa over (gold flag, run flag) pairs; None when chance agreement is total."""
    n = len(pairs)
    po = sum(1 for a, b in pairs if a == b) / n
    gold = sum(a for a, _ in pairs) / n
    run = sum(b for _, b in pairs) / n
    pe = gold * run + (1 - gold) * (1 - run)
    return None if pe == 1 else (po - pe) / (1 - pe)


def _cases(manifest: dict[str, Any], items: list[str] | None = None) -> list[dict[str, Any]]:
    items = ITEMS if items is None else items
    cases = manifest.get("cases", [])
    for case in cases:
        if case.get("label") not in LABELS:
            raise ValueError(f"case {case.get('id')} has no label (defect or control)")
        if case.get("item") not in items:
            raise ValueError(f"case {case['id']} names unknown item {case.get('item')}")
    return cases


def _share(flags: list[int]) -> float | None:
    return sum(flags) / len(flags) if flags else None


def _item_score(
    cases: list[dict[str, Any]], runs: list[dict[str, int]], catch_bar: float, false_flag_bar: float
) -> dict[str, Any]:
    """One item's counts, catch and false-flag shares pooled over every run, kappa, and whether it meets both bars."""
    pairs = [(int(c["label"] == "defect"), int(run[c["id"]] == 0)) for run in runs for c in cases]
    defects = [flag for gold, flag in pairs if gold]
    controls = [flag for gold, flag in pairs if not gold]
    catch, false_flag = _share(defects), _share(controls)
    return {
        "defects": len(defects),
        "controls": len(controls),
        "catch": catch,
        "false_flag": false_flag,
        "kappa": _kappa(pairs),
        "pass": catch is not None and false_flag is not None and catch >= catch_bar and false_flag <= false_flag_bar,
    }


def score(
    manifest: dict[str, Any],
    runs: list[dict[str, int]],
    catch_bar: float = 0.90,
    false_flag_bar: float = 0.10,
    items: list[str] | None = None,
) -> dict[str, Any]:
    """Per item: the share of defects flagged (catch), of controls flagged (false_flag), pooled over every run, and
    binary kappa between gold and flag. An item passes when catch >= catch_bar and false_flag <= false_flag_bar."""
    order = ITEMS if items is None else items
    cases = _cases(manifest, order)
    for n, run in enumerate(runs, 1):
        for case in cases:
            if case["id"] not in run:
                raise ValueError(f"run {n} has no score for {case['id']}")
    scored = {
        item: _item_score([c for c in cases if c["item"] == item], runs, catch_bar, false_flag_bar)
        for item in sorted({c["item"] for c in cases}, key=order.index)
    }
    return {"items": scored, "pass": bool(scored) and all(i["pass"] for i in scored.values())}


def manifest_errors(manifest: dict[str, Any], anchors_dir: Path = ANCHORS, items: list[str] | None = None) -> list[str]:
    """What makes a gold manifest unusable: repeated ids, an item with no anchor file, fewer than 10 defects or
    10 controls for an item."""
    items = ITEMS if items is None else items
    errors: list[str] = []
    seen: set[str] = set()
    counts: dict[str, dict[str, int]] = {}
    for case in manifest.get("cases", []):
        cid = case.get("id")
        if cid in seen:
            errors.append(f"case id {cid} repeats")
        seen.add(cid)
        item = case.get("item")
        if item not in items or not anchor_file(anchors_dir, item).is_file():
            errors.append(f"case {cid}: item {item} has no anchor file")
            continue
        counts.setdefault(item, {"defect": 0, "control": 0})
        if case.get("label") in LABELS:
            counts[item][case["label"]] += 1
    for item, count in counts.items():
        for label in LABELS:
            if count[label] < MIN_CASES:
                errors.append(f"item {item} has {count[label]} {label}s, fewer than {MIN_CASES}")
    return errors


def run_scores(run_dir: Path, manifest: dict[str, Any]) -> dict[str, int]:
    """One saved run: each case's `judgment-<code|docs|intake>.md` under `<run dir>/<case id>/`, the case's item row."""
    scores: dict[str, int] = {}
    for case in manifest.get("cases", []):
        kind = {"C": "code", "J": "intake"}.get(str(case.get("item", ""))[:1], "docs")
        path = run_dir / case["id"] / f"judgment-{kind}.md"
        if not path.is_file():
            continue
        for table in eval_common_ground_run.tables(path.read_text(encoding="utf-8"), {"item", "score"}):
            for row in table:
                if row["item"].strip("` ") == case["item"] and row["score"].strip() in {"0", "1", "2"}:
                    scores[case["id"]] = int(row["score"])
    return scores


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    chosen = "review"
    if args[:1] == ["--items"] and len(args) > 1:
        chosen, args = args[1], args[2:]
    if len(args) != 1 or chosen not in ITEM_SETS:
        print(f"usage: eval_judgment_run.py [--items {'|'.join(ITEM_SETS)}] <eval dir>", file=sys.stderr)
        return 2
    items, anchors = ITEM_SETS[chosen]
    folder = Path(args[0])
    try:
        manifest = eval_dir.manifest(folder)
        errors = manifest_errors(manifest, anchors, items=items)
        errors += [f"manifest has no {key}" for key in ("cases", "runs") if not manifest.get(key)]
        if errors:
            raise ValueError("; ".join(errors))
        runs = [run_scores(eval_dir.path(folder, entry["path"]), manifest) for entry in manifest["runs"]]
        result = score(manifest, runs, items=items)
    except (OSError, KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
