# Contributing

**Never paste real patient data, in an issue or in a test.** A made-up line that shows the problem is enough.

## Reporting a wrong or missing result

Say which line of code it was about, what MedCode Lint said and what you expected. Add the output of `medcode-lint --version`.

If you think a code list itself is wrong, link the CDC or CMS page that shows it.

## How it works

1. `walk.py` picks the files to read.
2. `finder.py` finds the diagnosis codes in each file, and ignores text that only looks like one.
3. `codebook.py` knows every code since 2015: when it started, when it stopped and what replaced it.
4. `scan.py` compares the two and sorts the result into errors and notes.
5. `reports/` writes the result as text, JSON, SARIF or GitHub marks.

| Also in `src/medcode_lint` | |
|---|---|
| `cli.py` | the command and its options |
| `settings.py` | reads `medcode-lint.toml` |
| `changes.py` | asks git which lines are new |
| `data/` | the code lists, built by `tools/build_codes.py` and never edited by hand |

`action.yml` and `tools/run_action.sh` are the GitHub Action.

## Changing the code

Fork the repository, make a branch, then:

```
uv sync
uv run pytest
uv run ruff check .
uv run ruff format .
```

Add a test for what you change, and open a pull request. The tests run there on Linux and Windows, and have to pass before it is merged. macOS is tested once a week. For a bigger change, open an issue first so we can agree on it.

The tool has no dependencies, and new ones need a good reason.

## Keeping it up to date

New lists start on 1 October and sometimes on 1 April. They are usually published some months earlier.

1. A job looks for new lists every Monday and opens a pull request.
2. Approve the checks on that pull request. Look at the codes in the build output, then merge.
3. Raise the version in `pyproject.toml` and `src/medcode_lint/__init__.py`, run `uv lock`, and tag the release.

GitHub pauses scheduled jobs after 60 days without activity in a public repository. In early September and early March, open the "New code lists" workflow, turn it back on if needed and run it by hand.

If the job fails, the CMS page has probably changed. The addresses can also be added to `tools/sources.toml` by hand, followed by `uv run python tools/build_codes.py`.

A released version is never changed. A mistake is fixed in a new one.
