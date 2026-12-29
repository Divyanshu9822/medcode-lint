# medcode-lint

medcode-lint finds discontinued US medical codes in your software.

US diagnosis codes (ICD-10-CM) change every October, and sometimes in April. Billing rules, dropdowns, reports and mapping tables often keep the old ones. Nothing crashes, but claims can be rejected and patients can drop out of reports.

medcode-lint reads your project, compares every diagnosis code with the official lists and tells you which ones are gone and what replaced them. It runs on your own machine and makes no network calls.

> A personal project, not affiliated with or endorsed by the CDC, CMS or WHO. It does not give coding or billing advice. When a code has several replacements, a person has to choose.

## Try it

```
uv sync
uv run medcode-lint scan examples/clinic
```

```
Checked 7 codes in 2 files.

M54.5  Low back pain
  was discontinued on 1 October 2021
  replaced by
    M54.50    Low back pain, unspecified
    M54.51    Vertebrogenic low back pain
    M54.59    Other low back pain
  found in
    billing.js:4

1 discontinued code in 1 place.

Left alone because the replacement is in the same file: N18.3.
```

To see what the next update will break, give it a date:

```
uv run medcode-lint scan examples/clinic --date 2027-04-01
```

That also reports L30.8, which is split in two on 1 April 2027.

`--json` prints the same result as JSON. The exit code is 0 when nothing was found, 1 when something was, and 2 when the check could not run.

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

- A file with both an old code and its replacement is left alone. Reports that cover several years need both.
- A code is only counted when the file looks like it holds diagnosis codes. One stray `M54.5` in a parts list is not reported.
- Codes without the dot (`M545`) are only read from files that are clearly lists of codes.
- Patterns such as `M54.5%` are ignored, because they still match the new codes.
- It can't tell a real list from made-up data in a setup script. Skip those yourself.
- Procedure codes, drugs and labs are not checked yet.

## Where the lists come from

All lists since October 2015 are included, built from the files the CDC and CMS publish. `tools/sources.toml` has every address and checksum. To rebuild:

```
uv run python tools/build_codes.py
```

The build stops if the number of codes added or removed differs from the counts published with a list. A weekly job looks for new lists and opens a pull request. Nothing is released without a person reviewing it.

If your copy is missing a list that should be out by now, medcode-lint says so.

## License

Apache 2.0.
