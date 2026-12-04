.PHONY: install
install:
	uv sync --all-groups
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
	uv run ty check src/jx

.PHONY: lint-fix
lint-fix:
	uv run ruff check src/jx tests --fix
	uv run ty check src/jx --fix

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
	cd skills && zip -r ../docs/build/skill.zip jx -x "*.DS_Store"
	cp -r docs/archive/* docs/build/
	rsync --recursive --delete --progress docs/build code:/var/www/jx/
