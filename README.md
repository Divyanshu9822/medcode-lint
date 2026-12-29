# MedCode Lint

[![Tests](https://github.com/Divyanshu9822/medcode-lint/actions/workflows/ci.yml/badge.svg)](https://github.com/Divyanshu9822/medcode-lint/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](pyproject.toml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

**Finds discontinued ICD-10-CM diagnosis codes in your source code, SQL and data files, and shows what replaced them.**

![MedCode Lint checks the codes in billing.js against the official lists. M54.5 was discontinued on 1 October 2021 and has three replacements. L30.8 stops on 1 April 2027.](docs/images/overview.svg)

US diagnosis codes (ICD-10-CM) change every October, and sometimes in April. Billing rules, dropdowns, reports and mapping tables often keep the old ones. Nothing crashes, but claims can be rejected and patients can drop out of reports.

MedCode Lint reads your project, compares the diagnosis codes it finds with the official lists and tells you which ones are gone and what replaced them. It runs on your own machine and makes no network calls.

It's for teams that build billing, claims, EHR, analytics or reporting software for US healthcare. Use it as a command on your machine or as a GitHub Action.

> **Early version.** It works and is tested, but there is no release yet, so options may still change.
>
> A personal project, not affiliated with or endorsed by the CDC, CMS or WHO. It does not give coding or billing advice. When a code has several replacements, a person has to choose.

## Try it

You need [uv](https://docs.astral.sh/uv/), which also fetches Python if you don't have 3.11 or newer.

```
uv tool install git+https://github.com/Divyanshu9822/medcode-lint
medcode-lint scan path/to/your/project
```

Or clone this repository and run `uv run medcode-lint scan examples/clinic`:

```
Checked 8 codes in 2 files.

ERRORS

M54.5  Low back pain
  was discontinued on 1 October 2021
  replaced by
    M54.50    Low back pain, unspecified
    M54.51    Vertebrogenic low back pain
    M54.59    Other low back pain
  found in
    billing.js:4

NOTES

Discontinued in the next update
  L30.8 stops on 1 April 2027, use L30.81, L30.89
    billing.js:5

Discontinued, but the replacement is in the same file
  N18.3 stopped on 1 October 2020
    kidney_report.sql:4

Found 1 discontinued code in 1 place.
```

## What it reports

Errors are codes that are discontinued today.

- A discontinued code, with its replacements and every place it is used.
- An old code list. A file with 1,000 codes or more is reported once, with the official list it looks closest to and how many of its codes are gone.

Notes are for information and never fail a build.

- Codes that the next published update will discontinue.
- Discontinued codes in a file that also has the replacement. Reports that cover several years need both, but sometimes the old one was just forgotten.
- New codes in a group you use. If a list has every older code for depression but not F32.A, it may need a look.
- Codes shown with an official description that has since changed.

## Options

| `medcode-lint scan` | |
|---|---|
| `PATH` | folder or file to check, by default the current folder |
| `--date 2027-04-01` | check against the list for another day |
| `--changed-since main` | only report lines added since a git branch or commit |
| `--json` | print the full result as JSON |
| `--sarif FILE` | also write a SARIF report |
| `--settings FILE` | use another settings file |
| `--github` | print marks for GitHub pull requests, which the Action uses |

| Exit code | |
|---|---|
| 0 | no errors, though there may be notes |
| 1 | discontinued codes found |
| 2 | the check could not run |

To update, run `uv tool upgrade medcode-lint`. To remove it, run `uv tool uninstall medcode-lint`.

## Use it on GitHub

Add this as `.github/workflows/medcode-lint.yml`. It checks every pull request and marks the lines that need a change, as in [this example](https://github.com/Divyanshu9822/medcode-lint/pull/1).

```yaml
name: Medical codes
on: pull_request
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 2
      - uses: Divyanshu9822/medcode-lint@main
        with:
          only-new: true
```

With `only-new: true`, a pull request only fails for codes on lines it adds or edits, so an older project can start without fixing everything first. Leave it out to check the whole project every time.

| Input | Meaning | Default |
|---|---|---|
| `path` | folder or file to check | the whole project |
| `only-new` | in pull requests, only report added or edited lines | `false` |
| `sarif` | write a SARIF report here, for GitHub code scanning | none |

GitHub marks at most ten errors and ten notes. The job summary has the full report.

## Settings

Put a `medcode-lint.toml` in the folder you scan. Every setting is optional.

```toml
edition = "US"                # the only edition so far
check_date = "today"          # or a date, such as 2027-04-01
skip = ["old-patient-data", "reports/*.csv"]
skip_tests = true             # test, fixture, sample and example folders
ignore_codes = ["M54.5"]
```

To allow a code on a single line, add a comment with `medcode-lint: ignore`.

## What to expect

It checks the codes your software uses today, not your patients' history. A visit from 2019 should keep its 2019 code, so skip folders that hold past records.

- It reads Python, SQL, JavaScript, TypeScript, Vue, Java, Kotlin, C#, Go, Ruby, PHP, Rust, Swift, Scala, R, SAS, Stata, CQL, JSON, YAML, TOML, XML, CSV and TSV files. Others, such as notebooks and spreadsheets, are skipped.
- Folders for tests, samples and examples are skipped unless you set `skip_tests = false`. So are `node_modules`, `vendor`, `build` and similar.
- A code is only counted when the file looks like it holds diagnosis codes. One stray `M54.5` in a parts list is not reported.
- Codes without the dot (`M545`) are only read from files that are clearly lists of codes.
- Patterns such as `M54.5%` and `startsWith("M54.5")` are ignored, because they still match the new codes.
- It reports codes wherever it finds them, including made-up patients in a setup script. Skip folders you don't care about.
- Files over 20 MB are listed in the report but not checked.
- Procedure codes, drugs and labs are not checked yet.

## Where the lists come from

All lists since October 2015 are included, built from the files the CDC and CMS publish. `tools/sources.toml` has every address and checksum. To rebuild:

```
uv run python tools/build_codes.py
```

The build stops if the number of codes added or removed differs from the counts published with a list. A weekly job looks for new lists and opens a pull request. Nothing is released without a person reviewing it.

If your copy is missing a list that should be out by now, MedCode Lint says so.

## Contributing

Wrong or missing results are the most useful thing to report. [Open an issue](https://github.com/Divyanshu9822/medcode-lint/issues) with a made-up line of code that shows the problem, and never include real patient data.

To change the code, start with [CONTRIBUTING.md](CONTRIBUTING.md). It explains how the tool works, where things are and how new code lists are added.

## License

Apache 2.0. See [NOTICE](NOTICE) for the code lists.
