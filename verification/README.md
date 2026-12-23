# Do Matching Scores Identify a Grammatical Error Correction Ensemble?

Numerical supplement for review. This directory stands alone. No API credentials, online scoring, model generation, source sentences or private files are needed for the numerical replay. For the scope of the archive and any optional original-input checks see [source records](SOURCES.md), [field definitions](SCHEMA.md) and [software environments](RUNTIME.md).

## Start with one case

Run the commands from this directory after unpacking the ZIP. Use CPython 3.11 and keep assertions enabled. No installation is performed. Only the verification suite needs NumPy. Its tested version is 2.4.6. Use a task-specific output and temporary workspace if saving any results yourself.

```text
python -I -B -X utf8 verify.py --hashes
python -I -B -X utf8 walkthrough.py
python -I -B -X utf8 choose.py --input data/example-native.json --loss 1/200
python -I -B -X utf8 choose.py
```

The walkthrough recomputes the central examples from the stored event ledgers. It lists the eligible providers at the disputed type, the loss of imposing a particular choice after optimizing all other types and the least loss of keeping a whole plan.

* In the native example both systems retain their untyped counts on every input. Their optimal ensembles have 34 hits in 100 proposals against 2,441 reference edits. With proposal credit and abstention, the compulsory change at R:MORPH ends at 8/955. Keeping an entire assignment requires 32/2873. The two thresholds differ because of R:OTHER. The agreement in totals is specific to the first reference.
* The command without a file computes a single assignment for C3 under the published rule and seven complete extraction environments. The exact worst loss is 66263/70137200, or approximately 0.09448 percent. Any output plan is conditional on its count tables. Stable provider names do not by themselves make the text identical.
* The complete result for the published panels has no strict event. For reference credit with required providers, the subset census has one exact strict event for complete extraction and 2,649 for forward relabeling. At loss 1/1000 these become zero and 24. No comparison passes the joint count and choice test across all four rules. Neither enumerating subsets nor repeating releases estimates how often a team changes software in use.

## Reproduce the tables

```text
python -I -B -X utf8 -u verify.py --quick
python -I -B -X utf8 -u verify.py --full
```

The default is the quick check. It verifies checksums, the two local protocol digests, structural identities, small finite tests, named examples, the branch proof of common losses, agreement on the local output classes, displayed numbers and summary tables. It uses some archived intermediate tables as inputs. The full check also rebuilds the census, simulations, count filters, exact solutions, loss thresholds, duplicate tests, panel-size and version analyses. It regenerates the contents of all expected CSVs in memory and compares them byte for byte. The complete check takes several minutes on the audit machine. No numerical command rewrites the archived files. Use the current driver without `-O` or `-OO`. When copying this directory outside its ZIP preserve line endings.

The numerical replay starts after text processing. It checks the stored counts and equality classes. It cannot verify the original tokens or the annotation pipeline from those records alone. [RUNTIME.md](RUNTIME.md) describes the optional independent route from the public archives. The released plans and all numerical summaries describe these files and assumptions. They do not identify a historical random draw, a causal effect, human preferences or a quality gain.

## Match a claim to the files

| Article location | First files to inspect under `expected/` | Construction or check |
|---|---|---|
| Objective and proof | `row-bounds.csv`, `bound-summary.csv`, `exchange.csv` | `solver.py`, `exact.py`, `theory.py`, `small.py`, `dispersion.py` and `exchange.py` |
| Published combinations and whole pools | `table-panels.csv`, `BEA-named.csv`, `applications.csv` | `matrices.py`, `comparison.py` and `audit.py` |
| Frequencies and exclusions | `table-frequency.csv`, `table-strata.csv`, `table-ontime.csv`, `table-intact.csv` | `diagnostics.py` with frozen classifiers and explicit status flags |
| Dependence and sensitivity | `by-release.csv`, `by-size.csv`, `by-pool.csv`, `by-set.csv`, `survivors.csv`, `active-summary.csv` | `sets.py`, `patterns.py`, `active.py` |
| Joint and separate rules | `table-union.csv`, `table-two-rules.csv`, individual `*-overlap.csv` | `comparison.py` and `diagnostics.py` |
| Sampling | `table-draws.csv`, `table-samples.csv`, `*-draws.csv`, `*-sample_hits.csv` | `summaries.py` and `exact.py` |
| Exact cases | `table-exhibits.csv`, `table-components.csv`, `type-changes.csv`, `duplicate.csv`, `*-margins.csv` | `walkthrough.py`, `decompose.py` and `duplicate.py` |
| Corrections and blind data | `applications.csv`, `blind.csv`, `table-effects.csv`, `data/rendered.json` in the parent directory | `blind.py`, `application.py`, optional original-input scripts |
| Common decisions | `common-pairs.csv`, `common-seven.csv`, `common-focus.csv`, `table-decisions.csv`, `table-published.csv`, `published-plans.csv` | `robust.py` and `robust_check.py` |
| Excluding the last release | `last-version.csv` | `future.py` verifies both target and negated target under historical constraints |
| Earlier searches and later displays | `earlier.csv`, `display-check.csv` | `summaries.py` and `evidence.py` |

A signed-in repository or a third-party inference service is not needed. The ZIP contains numerical summaries and locally written programs. The article's vector figures are included in the separate LaTeX source. The plotting program uses only the numerical results in this directory.

## Evaluate a new set of counts

```text
python -I -B -X utf8 choose.py --example
python -I -B -X utf8 choose.py --input data/example-wikiR.json --loss 0.001
python -I -B -X utf8 choose.py --input data/example-sample.json --loss 1/1000
```

The example flag prints the exact input format. Other included inputs are `example-modern.json` and `example-adverb1.json` under `data/`. For new inputs use these four keys.

| JSON field | Required values |
|---|---|
| `types` | Array of distinct error-type names. |
| `providers` | Array of distinct system names. The same order applies in every table. |
| `allow_abstention` | A Boolean. When true, a zero cell is available at each type and the chosen empty action is returned as JSON null. |
| `tables` | A nonempty list. Each item has a unique `name`, positive integer `G`, and `rows` indexed first by type, then provider. Each cell is an integer pair [hits, proposals]. Use a consistent credit rule for all tables. |

The default loss is the fraction 1/1000. An environment must have a positive optimum for a relative loss to be defined. The tool checks input shape and arithmetic, including component hit totals. It cannot infer whether annotations, providers or reference choices were appropriate. The minimum and the returned assignment refer to the pooled fitting objective. There is no model selection over raw text. The number of partial states may grow exponentially on large new instances. An empty list of types with no shared choice can accompany an unattainable requested loss because a full assignment must satisfy all budgets together.

`SHA256SUMS` uses lower-case SHA-256, two spaces, a relative path with forward slashes and LF. It checks byte integrity. It does not certify an external timestamp or the truth of the claims.
