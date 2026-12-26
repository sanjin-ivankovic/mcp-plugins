# ============================================================================
# example-org/mcp-plugins - local entry point
# ============================================================================
#
# CI is the authoritative gate (.gitlab-ci.yml); these targets run the same
# checks locally.
#
# ============================================================================

.PHONY: help setup lint lint-yaml lint-markdown lint-shell lint-manifests lint-plugin lint-python typecheck test audit smoke-live eval validate clean
.DEFAULT_GOAL := help

SERVER := plugins/homelab/server

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-16s\033[0m %s\n", $$1, $$2}'

setup: ## Install pre-commit hooks and the server's dev environment
	@pre-commit install
	@pre-commit install --hook-type commit-msg
	@cd $(SERVER) && uv sync --locked

lint: lint-yaml lint-markdown lint-shell lint-manifests lint-plugin lint-python typecheck ## Run every linter

lint-yaml: ## yamllint (lint:yaml)
	@git ls-files -z '*.yml' '*.yaml' | xargs -0 -r yamllint -c .config/.yamllint

lint-markdown: ## markdownlint-cli2 (pre-commit hook)
	@markdownlint-cli2 --config .config/.markdownlint-cli2.jsonc "**/*.md"

lint-shell: ## shellcheck (lint:shell)
	@git ls-files -z '*.sh' | xargs -0 -r shellcheck --rcfile=.config/.shellcheckrc

lint-manifests: ## No version field, pins, skill tool names and skill frontmatter (lint:manifests)
	@python3 .ci/check_manifests.py
	@python3 .ci/check_skill_tools.py
	@python3 .ci/check_skills.py

lint-plugin: ## Claude Code manifest validation (lint:plugin)
	@claude plugin validate .

lint-python: ## ruff check and format check (test:python)
	@cd $(SERVER) && uv run --locked ruff check src tests tools && uv run --locked ruff format --check src tests tools

typecheck: ## pyright in strict mode (test:python)
	@cd $(SERVER) && uv run --locked pyright

test: ## pytest with branch coverage and its floor (test:python)
	@cd $(SERVER) && uv run --locked pytest --cov

# Needs Docker. Renovate bumps the tag and digest (customManagers in renovate.json).
TRIVY_IMAGE := aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36
# Real model calls on your account: each case runs 3 times with the plugin and 3
# times without it. Mocked MCP servers; no backend is touched.
EVAL_ARGS ?=
eval: ## Behaviour evals of the plugin's skills and tools (before merging a skill or tool change; costs model usage)
	@cd $(SERVER) && uv run --locked python tools/gen_tools_doc.py --mocks
	@cd plugins/homelab && claude plugin eval . --trust-plugin --no-publish -j 4 \
		--threshold 0.8 --max-cost-usd 15 $(EVAL_ARGS)

smoke-live: ## Start the third-party servers with live credentials; check tool names (before merging a pin change)
	@cd $(SERVER) && uv run --locked python ../../../.ci/smoke_third_party.py

audit: ## Known vulnerabilities in uv.lock and the npm servers' lockfile (scan:deps)
	@docker run --rm -v "$(CURDIR)/plugins/homelab:/src:ro" \
		-v "$(CURDIR)/.config/.trivyignore.yaml:/trivyignore.yaml:ro" $(TRIVY_IMAGE) fs --quiet --scanners vuln \
		--ignorefile /trivyignore.yaml --skip-dirs /src/server/.venv --exit-code 1 --ignore-unfixed /src

validate: lint test ## Every linter and test (CI also runs scan:secrets and scan:deps)

clean: ## Remove caches and test output
	@find . -name .venv -prune -o -name __pycache__ -type d -prune -exec rm -rf {} +
	@rm -rf $(SERVER)/.pytest_cache $(SERVER)/.ruff_cache
	@rm -f $(SERVER)/.coverage $(SERVER)/coverage.xml
