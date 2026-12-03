.PHONY: install
install:
	uv sync --group dev --group test --group docs
	uv pip install -e .
	uv run pre-commit install

# Compiles jxc again after a change to the Pascal sources
.PHONY: native
native:
	uv run python src/jx/_native/build.py

.PHONY: test
test:
	uv run pytest -x src/jx tests

.PHONY: lint
lint:
	uv run ruff check src/jx tests
	uv run ty check

.PHONY: lint-fix
lint-fix:
	uv run ruff check src/jx tests --fix

.PHONY: coverage
coverage:
	uv run pytest --cov-config=pyproject.toml --cov-report html --cov jx src/jx tests

.PHONY: docs
docs:
	cd docs && uv run python docs.py

.PHONY: docs-build
docs-build:
	cd docs && uv run python docs.py build --llm

.PHONY: docs-deploy
docs-deploy:
	rm -rf docs/build
	cd docs && uv run python docs.py build --llm
	zip -r docs/build/skill.zip skills/jx
	rsync --recursive --delete --progress docs/build code:/var/www/jx/
