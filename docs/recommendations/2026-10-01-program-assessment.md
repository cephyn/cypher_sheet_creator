# Cypher Sheet Creator: Program Assessment and Recommendations

**Review date:** 2026-10-01  
**Scope:** Current Python, command-line, dependency, PDF-output, and documentation quality expectations. No product-specific updated requirements were supplied; recommendations therefore favor preserving current behavior and making failures and compatibility explicit.

## Executive summary

The program has a useful, working core: parsing and PDF generation are separated, the CLI supports a directory or one file, and debug rendering is optional. In this review, all six checked-in example sheets generated PDFs successfully, and the existing Cyphers layout regression test passed.

The most valuable next steps are to make batch failures visible to automation, preserve literal user text in generated PDFs, and add parser/CLI regression coverage. The project also needs an explicit Python support policy, tested dependency updates, and a documentation refresh. No Cypher System rules or edition-compatibility review was performed.

## Findings and recommendations

| Priority | Finding | Evidence and recommendation |
|---|---|---|
| **P1 — next release** | A partially failed batch can still look successful to scripts. | Per-file exceptions are printed and processing continues, but the CLI reaches its normal completion without returning a failure status ([main.py](../../main.py#L135)). Track failures, print a concise final success/failure summary, and return a non-zero exit status if any input failed. **Acceptance:** a mixed valid/invalid batch still processes valid files, clearly identifies failures, and exits non-zero. |
| **P1 — next release** | Literal angle-bracketed text can be lost in the PDF. | User-derived names and descriptions are passed to ReportLab `Paragraph` as markup ([pdf_generator.py](../../src/pdf_generator.py#L585), [pdf_generator.py](../../src/pdf_generator.py#L696), [pdf_generator.py](../../src/pdf_generator.py#L716), [pdf_generator.py](../../src/pdf_generator.py#L762)). A local check showed `A <dangerous> phrase` becomes `A  phrase` when parsed as a paragraph. Escape data at the boundary while retaining only intentional generator markup. **Acceptance:** extracted PDF text preserves literal `&`, `<`, `>`, and non-ASCII characters in names and descriptions. |
| **P2 — next release** | A nested output path fails unless its parent already exists. | The output root uses `mkdir(exist_ok=True)` without `parents=True`, unlike the debug directories ([main.py](../../main.py#L59)). Create missing parents and report permission/path errors clearly. **Acceptance:** a previously nonexistent nested `--output` path works, and an unwritable destination fails with a useful message and non-zero status. |
| **P2 — next release** | Malformed or incomplete sheets can be rendered without a clear parse diagnostic. | Header parsing can return without setting header fields ([parser.py](../../src/parser.py#L53)); the generator has fallback display values such as `Unknown` ([pdf_generator.py](../../src/pdf_generator.py#L339)). Add a validation/diagnostics step that distinguishes required data from optional sections. Prefer actionable warnings for intentionally partial sheets; reject only inputs that cannot produce a meaningful sheet. **Acceptance:** tests cover missing header, missing sections, and malformed attributes, with documented warning/error behavior. |
| **P2 — next release** | Regression coverage is too narrow for the main data flow. | The repository has one PDF layout test ([test_cypher_layout.py](../../tests/test_cypher_layout.py)); there are no parser or CLI tests and no checked-in CI workflow. Add tests for each parser section, section boundaries and wrapping, text escaping, invalid input, file/directory selection, output paths, and partial batch failures. Run the suite on the declared minimum Python and the latest stable supported Python. |
| **P2 — next release** | Python and dependency support are implicit, and dependency updates are not being demonstrated. | There is no package metadata declaring supported Python versions. The manifest pins ReportLab 4.0.9 and pypdfium2 4.30.0 and permits Pillow 10 through 12 ([requirements.txt](../../requirements.txt)); the environment used for this review is Python 3.13.2, ReportLab 4.0.9, and Pillow 12.0.0. On the review date, Python 3.14 was in bug-fix support and 3.15 was prerelease; current package releases found were ReportLab 5.0.1, Pillow 12.3.0, and pypdfium2 5.13.0. Declare a minimum Python version and test 3.14 before claiming support. Schedule dependency updates, reviewing major-version notes and running the complete regression suite rather than upgrading blindly. |
| **P2 — next release** | User-facing documentation is inconsistent with the implementation. | The README's input examples have an unclosed code fence, and its dependency list omits pypdfium2 even though the CLI imports the renderer; its project outline also omits current modules and tests ([README.md](../../README.md#L52), [README.md](../../README.md#L122)). Other project documentation describes an older fixed two-page layout and old package versions ([PROJECT_SUMMARY.md](../../PROJECT_SUMMARY.md#L100), [ARCHITECTURE.md](../../ARCHITECTURE.md)). Make README the current source of truth, accurately document dependencies, layout, debug outputs, and failure behavior, and label historical summaries as such or retire them. |

## Recommended sequence

### 1. Correctness and operational behavior

1. Preserve literal input text in PDF paragraphs.
2. Report per-file failures in the process exit status and final summary.
3. Create nested output directories and handle filesystem errors explicitly.
4. Add parser and CLI tests alongside the existing layout regression test.

### 2. Compatibility and maintainability

1. Decide and document the minimum supported Python version; Python 3.10 reached end of life on the review date, so retaining it should be a deliberate compatibility choice.
2. Add automated tests for the minimum supported Python and current stable Python 3.14.
3. Update dependencies in a controlled change, beginning with compatible patch/minor releases and separately evaluating major versions.
4. Add input diagnostics and document which sections may be omitted.

### 3. Documentation and optional product choices

Bring the main README and architecture guide in line with observed behavior. Defer configurable themes, GUI, watch mode, and additional export formats unless users identify them as requirements; they expand product scope but do not address the immediate reliability gaps.

## Verification performed

- `python main.py --help` displayed the current input, output, pattern, and debug options.
- Batch-converted the six checked-in example sheets to a temporary output directory: all six PDFs were generated without processing errors.
- Ran `python -m unittest discover -s tests -v`: the existing Cyphers layout test passed (1 test).
- Confirmed that ReportLab's paragraph parser drops text enclosed in an unrecognized tag-like sequence, motivating explicit escaping and a regression test.

These checks establish a useful baseline, not broad compatibility certification. In particular, Python 3.14 and upgraded dependency versions were not run locally.

## Current external references

Versions below are a point-in-time check for **2026-10-01** and should be rechecked before changing pins.

- [Python version status](https://devguide.python.org/versions/) and [Python downloads](https://www.python.org/downloads/)
- [ReportLab on PyPI](https://pypi.org/project/reportlab/) and [ReportLab 5.0 release notes](https://docs.reportlab.com/releases/notes/whats-new-50/)
- [Pillow on PyPI](https://pypi.org/project/Pillow/) and [Pillow Python support](https://pillow.readthedocs.io/en/stable/installation/python-support.html)
- [pypdfium2 on PyPI](https://pypi.org/project/pypdfium2/)

## Review boundaries

This is a general software-quality assessment, not a security, accessibility, licensing, or Cypher System rules audit. It does not assume new game-system fields, a new PDF layout, packaging for distribution, or a GUI requirement.
