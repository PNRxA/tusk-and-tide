# Tusk & Tide: `make` lists the targets.
GODOT ?= godot
PORT ?= 7777
export GODOT

.PHONY: help ext ext-release run play2 editor server test lint fmt smoke export docker clean

help: ## Show this help
	@grep -hE '^[a-z0-9-]+:.*##' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/' | expand -t 14

ext: ## Build the extension (debug) into godot/bin
	scripts/build-extension.sh debug

ext-release: ## Build the extension (release) into godot/bin
	scripts/build-extension.sh release

run: ext ## Build and play
	$(GODOT) --path godot

play2: ext ## Two copies with separate profiles, for trying co-op on one computer
	$(GODOT) --path godot -- --profile=ONE & $(GODOT) --path godot -- --profile=TWO; wait

editor: ext ## Open the project in the Godot editor
	$(GODOT) --path godot -e

server: ## Run a dedicated server on $(PORT)
	cargo run --release -p tt-server -- --port $(PORT)

test: ## Rust tests
	cargo test --workspace

lint: ## What CI checks
	cargo fmt -p tt-server -p tt-client --check
	cargo clippy --workspace --all-targets -- -D warnings

fmt: ## Format
	cargo fmt -p tt-server -p tt-client

smoke: ext ## Load the extension in headless Godot and play a little
	scripts/smoke.sh

export: ext-release ## Export the game for Linux into dist/
	scripts/export.sh linux

docker: ## Build the server image
	docker build -t tusk-and-tide-server .

clean: ## Remove build output
	cargo clean
	rm -rf dist godot/bin
