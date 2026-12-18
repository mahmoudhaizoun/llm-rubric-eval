MODEL ?= anthropic/claude-haiku-5-5
JUDGE ?= anthropic/claude-sonnet-5-5
LOG ?= $(shell ls -t logs/*.eval 2>/dev/null | head -1)

.PHONY: install eval export agreement view test

install:
	pip install -e ".[dev]"

eval:              ## answer all prompts with MODEL, grade with JUDGE
	inspect eval src/rubric_eval/task.py --model $(MODEL) --model-role grader=$(JUDGE) --log-dir logs

export:            ## write labels/to_label.csv (blind) and labels/judge.csv from the latest log
	python -m rubric_eval.export $(LOG)

agreement:         ## after filling the human column: write results/AGREEMENT.md
	python -m rubric_eval.agreement

view:              ## browse the logs in Inspect's viewer
	inspect view --log-dir logs

test:
	pytest -q
