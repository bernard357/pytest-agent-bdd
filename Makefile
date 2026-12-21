help:
	@echo "Common commands:"
	@echo "$$ make setup     - Sync the environment with uv (dev and docs dependency groups)"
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
	uv sync --group docs

lint: lint-documentation lint-skills
	@echo "Running Ruff linter..."
	uv run ruff check --extend-exclude tmp .
	@echo "Running Ruff format check..."
	uv run ruff format --check --extend-exclude tmp .

lint-documentation:
	@echo "Checking the documentation structure..."
	uv run python scripts/docs_structure_check.py

lint-skills:
	@echo "Checking the skills front matter..."
	uv run python scripts/skills_frontmatter_check.py

format:
	uv run ruff format --extend-exclude tmp .

test:
	uv run pytest

coverage:
	uv run pytest --cov=src/pytest_agent_bdd --cov-report=term

test-wip:
	uv run pytest -m wip; status=$$?; \
	if [ $$status -eq 5 ]; then echo "No test is marked wip"; exit 0; fi; exit $$status

test-puppets:
	uv run pytest puppets/pydantic-ai/test
	uv run pytest puppets/pydantic-ai/test --agent-replay
	uv run pytest puppets/langgraph/test
	uv run pytest puppets/langgraph/test --agent-replay
	uv run pytest puppets/openai-agents/test
	uv run pytest puppets/openai-agents/test --agent-replay
	uv run pytest puppets/strands/test
	uv run pytest puppets/strands/test --agent-replay
	uv run pytest puppets/pi/test
	uv run pytest puppets/pi/test --agent-replay
record-puppets:
	uv run pytest puppets/pydantic-ai/test --puppet-model=bedrock --agent-record
	uv run pytest puppets/langgraph/test --puppet-model=bedrock --agent-record
	uv run pytest puppets/openai-agents/test --puppet-model=bedrock --agent-record
	uv run pytest puppets/strands/test --puppet-model=bedrock --agent-record
	uv run pytest puppets/pi/test --puppet-model=bedrock --agent-record
build:
	uv build

package-extension:
	uv run python scripts/build_extension.py --package dist --version "$$(uv run hatch version)"

version:
	uv run hatch version

generate-reference:
	uv run python scripts/generate_reference.py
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
