.PHONY: help build test lint format format-check check

help:
	@echo "build  test  lint  format  format-check  check  (see lab/WORKFLOW.md)"

build:
	cargo +stable build --locked --bin rift

test:
	./rift-lab test

lint:
	cargo +stable clippy --locked --all-targets

format:
	cargo +nightly fmt --all

format-check:
	cargo +nightly fmt --all --check

check: build lint test
