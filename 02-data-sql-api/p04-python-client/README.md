# P04 — Python briefing client v0.1

A support lead needs a brief overview of customer questions and a list of items for human triage. This learning client validates a local collection of synthetic messages or obtains posts from the public JSONPlaceholder test API. It classifies valid entries with a deterministic keyword rule and writes a Markdown briefing.

The [Postman collection](../p04-api-collection/) makes individual requests and assertions inspectable. This Python exercise puts input loading, validation and output in one repeatable command. A spreadsheet or direct review could suffice for an occasional small batch. The Python path is useful when the same checks and outputs need to be rerun.

## Data flow and controls

```text
Synthetic file or test API → parse and check input → classify and count → write briefing
                                     │
                                     └─ failure → diagnostic JSON
```

- Validates the list, required fields and field types before classifying. The filtered live path checks the returned user IDs.
- The briefing labels its source, counts categories and lists items for human triage. Use the same rule and the synthetic input to reproduce the offline counts.
- Failures produce diagnostics and a nonzero exit code. The run preserves its chosen source mode. If an output name already exists, the CLI refuses to reuse it.
- Raw input is saved when available. Run this demo with synthetic or public test data.

## Reproduce

Tested with Python 3.14.10 and Requests 2.34.2. Run these commands from this directory on macOS or Linux.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check

.venv/bin/python main.py offline offline_baseline
.venv/bin/python main.py offline bad_contract --input input-contractfout.json
echo $?
ls -1 output
```

The offline run writes a Markdown briefing, an analysis JSON file and a raw-input copy. Expect six messages: two invoice, two delivery, one manual review and one other. The failure fixture changes the message body of ID 106 to a number. Expect `CONTRACT_SHAPE`, exit code `1`, a diagnostic JSON and a raw-input copy. The failure produces no briefing. Use fresh output names on repeat runs.

To repeat the two live checks using the [JSONPlaceholder test API](https://jsonplaceholder.typicode.com/):

```sh
.venv/bin/python main.py live live_filtered
.venv/bin/python main.py live live_missing --endpoint /posts/225
echo $?
```

The default list request applies `userId=1`. The control checks the actual returned IDs and the category total. The second request exercises the 404 path. Use the [verification record](./verification-2026-12-11.json) to compare the observed status, exit code and files. Optional configuration uses `P04_MODE` and `P04_BASE_URL`. Importing `main` leaves execution to the CLI entry point.

## Evidence and limits

This release reuses the AI-assisted Block 6 pipeline. Codex repeated eight checks in a fresh virtual environment, including both live requests. The [verification record](./verification-2026-12-11.json) documents package behavior. Independent learner assessment remains separate.

The synthetic batch and public test posts show the behavior of the rules on those examples. Keyword matching can miss synonyms or context. Human review remains part of the workflow. Live results depend on the public service. The demo has no authentication, LLM integration or production operations. For a real pilot, define data-handling rules and evaluate triage quality with representative, authorized examples.
