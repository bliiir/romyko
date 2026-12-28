ROM := uv run romyko

.PHONY: help status diagram check gate

help:
	@echo "make status   what needs the founder, what is open, and the decisions in force"
	@echo "make diagram  redraw diagrams/architecture.md from db/"
	@echo "make check    this package's own checks: format, lint and types"
	@echo "make gate     everything the commit gate runs: the rows, the proofs, then make check"
	@echo "              the tests are the proofs, so romyko prove is what runs them"

status:
	@$(ROM) status

diagram:
	@$(ROM) diagram

# No pytest here. Every test file is some part's proof, which `romyko prove` runs, and the
# commit gate runs both; running the suite again would double the wait on every commit.
check:
	uv run ruff format --check .
	uv run ruff check .
	uv run mypy

gate:
	$(ROM) check
	$(ROM) prove
	$(MAKE) check
