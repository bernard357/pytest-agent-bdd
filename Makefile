help:
	@echo "Common commands:"
	@echo "$$ make setup     - Create the venv with uv and install the dev and docs extras"
	@echo "$$ make lint      - Run Ruff lint, format, documentation and skills front matter checks, as CI does"
	@echo "$$ make format    - Format Python code with Ruff"
	@echo "$$ make test      - Run the pytest suite"
	@echo "$$ make coverage  - Run the pytest suite and report the coverage of src/"
	@echo "$$ make test-wip  - Run only the tests marked wip"
	@echo "$$ make test-puppets   - Run the puppets scripted, then replayed from their cassettes"
	@echo "$$ make record-puppets - Run the puppets on Amazon Bedrock and record their cassettes"
	@echo "$$ make build     - Build the wheel and sdist with uv"
	@echo "$$ make package-extension - Zip the Spec Kit extension into dist/ for a release"
	@echo "$$ make version   - Print the version computed from the git tags"
	@echo "$$ make build-documentation - Generate the API reference and build the VitePress site"
	@echo "$$ make serve-documentation - Generate the API reference and serve the site locally"
	@echo "$$ make clean     - Remove build artifacts and caches"
	@echo "$$ make rebase    - Rebase onto main from the git remote"
	@echo "$$ make push      - Rebase onto main and push commits to git remote"
	@echo " ... and you have access to git, uv, ruff and pytest directly as well."

# combine lines of each target
.ONESHELL:
.PHONY: help setup lint lint-documentation lint-skills format test coverage test-wip test-puppets record-puppets build package-extension version \
	build-documentation serve-documentation generate-reference clean rebase push

setup:
	@command -v uv >/dev/null || { echo "ERROR: uv not found - see https://docs.astral.sh/uv/"; exit 1; }
	@command -v npm >/dev/null || echo "WARNING: npm not found - needed for the documentation site"
	uv venv --clear
	uv pip install --python .venv/bin/python -e ".[dev,docs]"

lint: lint-documentation lint-skills
	@echo "Running Ruff linter..."
	.venv/bin/ruff check --extend-exclude tmp .
	@echo "Running Ruff format check..."
	.venv/bin/ruff format --check --extend-exclude tmp .

lint-documentation:
	@echo "Checking the documentation structure..."
	.venv/bin/python scripts/docs_structure_check.py

lint-skills:
	@echo "Checking the skills front matter..."
	.venv/bin/python scripts/skills_frontmatter_check.py

format:
	.venv/bin/ruff format --extend-exclude tmp .

test:
	.venv/bin/pytest

coverage:
	.venv/bin/pytest --cov=src/pytest_agent_bdd --cov-report=term

test-wip:
	.venv/bin/pytest -m wip; status=$$?; \
	if [ $$status -eq 5 ]; then echo "No test is marked wip"; exit 0; fi; exit $$status

test-puppets:
	.venv/bin/pytest puppets/pydantic-ai/test
	.venv/bin/pytest puppets/pydantic-ai/test --agent-replay
	.venv/bin/pytest puppets/langgraph/test
	.venv/bin/pytest puppets/langgraph/test --agent-replay
	.venv/bin/pytest puppets/openai-agents/test
	.venv/bin/pytest puppets/openai-agents/test --agent-replay
	.venv/bin/pytest puppets/strands/test
	.venv/bin/pytest puppets/strands/test --agent-replay
	.venv/bin/pytest puppets/pi/test
	.venv/bin/pytest puppets/pi/test --agent-replay
record-puppets:
	.venv/bin/pytest puppets/pydantic-ai/test --puppet-model=bedrock --agent-record
	.venv/bin/pytest puppets/langgraph/test --puppet-model=bedrock --agent-record
	.venv/bin/pytest puppets/openai-agents/test --puppet-model=bedrock --agent-record
	.venv/bin/pytest puppets/strands/test --puppet-model=bedrock --agent-record
	.venv/bin/pytest puppets/pi/test --puppet-model=bedrock --agent-record
build:
	uv build

package-extension:
	.venv/bin/python scripts/build_extension.py --package dist --version "$$(.venv/bin/hatch version)"

version:
	.venv/bin/hatch version

generate-reference:
	.venv/bin/python scripts/generate_reference.py
	npm ci

build-documentation: generate-reference
	npm run build

serve-documentation: generate-reference
	npm run dev

clean:
	rm -rf dist build documentation/.vitepress/dist documentation/.vitepress/cache
	rm -rf .pytest_cache .ruff_cache .mypy_cache
	find . -name __pycache__ -type d -not -path './.venv/*' -not -path './node_modules/*' -prune -exec rm -rf {} +

rebase:
	git pull --rebase origin main

push: rebase
	git push
