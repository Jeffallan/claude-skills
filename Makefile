.PHONY: dev-link dev-unlink guard guard-check guard-test rubric-tools scripts-test validate test evidence eval-intake eval-baseline eval-discovery eval-common-ground eval-goal-guard eval-spec-current-diff eval-spec-create-gate eval-spec-triage-advisory eval-judgment site-dev site-build lint format lint-fix

PLUGIN_NAME := fullstack-dev-skills
VERSION := $(shell python3 -c "import json; print(json.load(open('version.json'))['version'])")
CACHE_BASE := $(HOME)/.claude/plugins/cache/$(PLUGIN_NAME)/$(PLUGIN_NAME)
CACHE_DIR := $(CACHE_BASE)/$(VERSION)

dev-link:
	@if [ -L "$(CACHE_DIR)" ]; then \
		echo "Error: $(CACHE_DIR) is already a symlink."; \
		exit 1; \
	fi
	@if [ -d "$(CACHE_DIR).bak" ]; then \
		echo "Error: Backup already exists at $(CACHE_DIR).bak"; \
		echo "Run 'make dev-unlink' first to restore it."; \
		exit 1; \
	fi
	@if [ ! -d "$(CACHE_DIR)" ]; then \
		echo "Error: Cache directory not found at $(CACHE_DIR)"; \
		echo "Is the plugin installed? Check: cat ~/.claude/plugins/installed_plugins.json"; \
		exit 1; \
	fi
	mv "$(CACHE_DIR)" "$(CACHE_DIR).bak"
	ln -s "$(CURDIR)/plugin" "$(CACHE_DIR)"
	@echo ""
	@echo "Linked: $(CACHE_DIR) -> $(CURDIR)/plugin"
	@echo "Restart Claude Code to load changes from your working copy."

dev-unlink:
	@if [ ! -L "$(CACHE_DIR)" ]; then \
		echo "Error: $(CACHE_DIR) is not a symlink. Nothing to unlink."; \
		exit 1; \
	fi
	@if [ ! -d "$(CACHE_DIR).bak" ]; then \
		echo "Error: No backup found at $(CACHE_DIR).bak"; \
		exit 1; \
	fi
	rm "$(CACHE_DIR)"
	mv "$(CACHE_DIR).bak" "$(CACHE_DIR)"
	@echo ""
	@echo "Restored cache from backup."
	@echo "Restart Claude Code to load the released version."

# the guard imports the shared core from rubric, so its archive holds both packages
GUARD_BUILD := --package ticket_guard --package rubric
RUBRIC_BUILD := --entry rubric/__main__.py --package rubric

guard:
	python3 scripts/build-guard.py runtime plugin/runtime/guard.pyz $(GUARD_BUILD)
	python3 scripts/build-guard.py runtime plugin/runtime/rubric.pyz $(RUBRIC_BUILD)

guard-check:
	python3 scripts/build-guard.py runtime plugin/runtime/guard.pyz $(GUARD_BUILD) --check
	python3 scripts/build-guard.py runtime plugin/runtime/rubric.pyz $(RUBRIC_BUILD) --check

# rubric's tests run the real analysis tools at the versions rubric pins, installed by this one script
RUBRIC_TOOLS ?= $(HOME)/.cache/rubric-tools

rubric-tools:
	bash scripts/install-rubric-tools.sh "$(RUBRIC_TOOLS)"

guard-test: rubric-tools
	cd runtime && PATH="$(RUBRIC_TOOLS)/bin:$$PATH" PYTHONPATH=. uv run --no-project --with pytest --with pytest-xdist==3.9.0 python -m pytest tests -q -p no:cacheprovider -n auto --dist=worksteal

scripts-test:
	cd scripts && uv run --no-project --python 3.11 --with pytest --with pytest-xdist==3.9.0 python -m pytest tests -q -p no:cacheprovider -n auto --dist=worksteal

validate:
	uvx skill-linter@0.5.1 release
	uvx skill-linter@0.5.1 stamp --check

test: guard-check guard-test scripts-test
	bash scripts/test-makefile.sh
	bash scripts/test-plugin-tree.sh
	bash scripts/test-review-wiring.sh
	bash scripts/test-launch-command.sh
	bash scripts/test-command-rules.sh
	bash scripts/test-command-docs.sh
	bash scripts/test-doc-links.sh
	bash scripts/test-severity-rules.sh
	bash scripts/test-eval-intake.sh
	bash scripts/test-eval-loop.sh
	bash scripts/test-eval-severity.sh
	bash scripts/test-prettier-pin.sh

EXPECT_UPSTREAM ?= 0
RETIRED ?= spec:reopen\|create-epic\|complete-sprint\|execute-ticket\|discovery:synthesize\|--roadmap\|commands/intake/

evidence:
	EXPECT_UPSTREAM=$(EXPECT_UPSTREAM) RETIRED='$(RETIRED)' bash scripts/evidence.sh

site-dev:
	cd site && npm run dev

site-build:
	cd site && npm run build

lint:
	ruff check scripts/ runtime/
	ruff format --check scripts/ runtime/
	pyright scripts/
	cd site && npx prettier --plugin prettier-plugin-astro --check "src/**" "scripts/**" astro.config.mjs

format:
	ruff check --fix scripts/ runtime/
	ruff format scripts/ runtime/
	cd site && npx prettier --plugin prettier-plugin-astro --write "src/**" "scripts/**" astro.config.mjs

lint-fix: format

eval-intake:
	@python3 scripts/eval_intake_run.py $(if $(EVAL),--eval "$(EVAL)" --run "$(RUN)") \
		$(if $(REPO),--repo "$(REPO)") $(if $(START),--start "$(START)") \
		$(if $(TEST_CMD),--test-cmd "$(TEST_CMD)") $(foreach g,$(TEST_PATHS),--test-path "$(g)") $(foreach t,$(TRANSCRIPTS),--transcript "$(t)") $(if $(REFLOG),--reflog "$(REFLOG)") \
		$(if $(PLUGIN),--version "$(PLUGIN)") $(if $(MODEL),--model "$(MODEL)")

eval-baseline:
	@python3 scripts/eval_intake_baseline.py $(if $(PRINT),--print) "$(EVAL)"

eval-discovery:
	@python3 scripts/eval_discovery_run.py $(if $(EVAL),--eval "$(EVAL)" --run "$(RUN)") \
		$(if $(REPO),--repo "$(REPO)") $(if $(TOPIC),--topic "$(TOPIC)") $(if $(GOLD),--gold "$(GOLD)")

eval-common-ground:
	@python3 scripts/eval_common_ground_run.py $(if $(EVAL),--eval "$(EVAL)" --run "$(RUN)") \
		$(if $(REPORT),--report "$(REPORT)") $(if $(GOLD),--gold "$(GOLD)")

eval-goal-guard:
	@python3 scripts/eval_goal_guard.py $(if $(EVAL),--eval "$(EVAL)" --run "$(RUN)") \
		$(if $(DIR),--dir "$(DIR)") $(if $(COMMAND),--command "$(COMMAND)") $(foreach t,$(TRANSCRIPTS),--transcript "$(t)")

eval-spec-current-diff:
	@python3 scripts/eval_spec_current_diff_run.py $(if $(EVAL),--eval "$(EVAL)" --run "$(RUN)") \
		$(if $(REPO),--repo "$(REPO)") $(if $(START),--start "$(START)") $(if $(DIFF_REPORT),--diff-report "$(DIFF_REPORT)") \
		$(if $(DIFF_BEFORE),--diff-before "$(DIFF_BEFORE)") $(if $(DIFF_AFTER),--diff-after "$(DIFF_AFTER)") $(if $(GOLD),--gold "$(GOLD)")

eval-judgment:
	@python3 scripts/eval_judgment_run.py $(if $(ITEMS),--items "$(ITEMS)") "$(EVAL)"

eval-spec-create-gate:
	@python3 scripts/eval_spec_create_gate_run.py $(if $(EVAL),--eval "$(EVAL)" --run "$(RUN)") \
		$(if $(DIR),--dir "$(DIR)") $(if $(GOLD),--gold "$(GOLD)")

eval-spec-triage-advisory:
	@python3 scripts/eval_spec_triage_advisory_run.py $(if $(EVAL),--eval "$(EVAL)" --run "$(RUN)") \
		$(if $(DIR),--dir "$(DIR)") $(if $(GOLD),--gold "$(GOLD)")
