# Contributing

**Never paste real patient data, in an issue or in a test.** A made-up line that shows the problem is enough.

## Reporting a wrong or missing result

Say which line of code it was about, what medcode-lint said and what you expected. Add the output of `medcode-lint --version`.

If you think a code list itself is wrong, link the CDC or CMS page that shows it.

## Changing the code

```
uv sync
uv run pytest
uv run ruff check .
uv run ruff format .
```

Add a test for what you change. The tool has no dependencies, and new ones need a good reason.

## Keeping it up to date

New lists start on 1 October and sometimes on 1 April. They are usually published some months earlier.

1. A job looks for new lists every Monday and opens a pull request.
2. Approve the checks on that pull request. Look at the codes in the build output, then merge.
3. Raise the version in `pyproject.toml` and `src/medcode_lint/__init__.py`, run `uv lock`, and tag the release.

GitHub pauses scheduled jobs after 60 days without activity in a public repository. In early September and early March, open the "New code lists" workflow, turn it back on if needed and run it by hand.

If the job fails, the CMS page has probably changed. The addresses can also be added to `tools/sources.toml` by hand, followed by `uv run python tools/build_codes.py`.

A released version is never changed. A mistake is fixed in a new one.
