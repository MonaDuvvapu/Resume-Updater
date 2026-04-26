PYTHON ?= python3

.PHONY: init validate build augment summary show-source-paths list-projects list-skills list-runs list-checkpoints test search-bullets scan-source import-source scan-codex import-codex scan-copilot import-copilot mcp-server run-daily install-launch-agent

init:
	$(PYTHON) scripts/init_project.py

validate:
	$(PYTHON) scripts/cli.py validate

build:
	$(PYTHON) scripts/cli.py build

augment:
	$(PYTHON) scripts/cli.py augment

summary:
	$(PYTHON) scripts/cli.py summary

show-source-paths:
	$(PYTHON) scripts/cli.py show-source-paths

list-projects:
	$(PYTHON) scripts/cli.py list-projects

list-skills:
	$(PYTHON) scripts/cli.py list-skills

list-runs:
	$(PYTHON) scripts/cli.py list-runs

list-checkpoints:
	$(PYTHON) scripts/cli.py list-checkpoints

test:
	$(PYTHON) -m unittest discover -s tests

search-bullets:
	@echo "Usage: make search-bullets QUERY='gpfs'"
	@if [ -n "$(QUERY)" ]; then $(PYTHON) scripts/cli.py search-bullets "$(QUERY)"; fi

scan-source:
	@echo "Usage: make scan-source SOURCE='cursor'"
	@if [ -n "$(SOURCE)" ]; then $(PYTHON) scripts/cli.py scan-source "$(SOURCE)"; fi

import-source:
	@echo "Usage: make import-source SOURCE='cursor'"
	@if [ -n "$(SOURCE)" ]; then $(PYTHON) scripts/cli.py import-source "$(SOURCE)"; fi

scan-codex:
	$(PYTHON) scripts/cli.py scan-codex

import-codex:
	$(PYTHON) scripts/cli.py import-codex

scan-copilot:
	$(PYTHON) scripts/cli.py scan-copilot

import-copilot:
	$(PYTHON) scripts/cli.py import-copilot

mcp-server:
	$(PYTHON) scripts/mcp_server.py

run-daily:
	$(PYTHON) scripts/run_daily_if_needed.py

install-launch-agent:
	$(PYTHON) scripts/install_launch_agent.py
