check:
	uv run black --check .
	uv run ruff check .
	uv run pyright -p .
	uv run python -m unittest discover -s tests -t .

format:
	uv run black .
	uv run ruff check --fix .

.PHONY: check format
