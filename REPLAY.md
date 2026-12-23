# Do Matching Scores Identify a Grammatical Error Correction Ensemble?

Review materials. Unpack the entire archive. Keep `verification` and `validation` side by side. The former is the original numerical analysis, including its recorded controls and selected examples. The latter is an explicitly post hoc follow-up on all eligible strict events at relative loss 1/1000. No rows were added to the original sample. There is a separate article-source package.

## R6 additions

See [Table S1](revision/Table-S1.pdf) for 21 release pairs. The [method and data guide](revision/README.md) links to the [widths and thresholds](revision/width-by-type.csv), [relabeling totals](revision/annotation-by-release.csv), [415 changed tables](revision/changed-tables.csv), [sample draw totals](revision/draws.csv) and [positive comparisons](revision/positive-comparisons.csv). These are post hoc summaries of the existing records. The last command below verifies the six accompanying CSVs, both sets of binomial intervals, the duplicate draw and the sharpness example in Section 4.3. All original analysis and validation files are unchanged.

[SHA256SUMS](SHA256SUMS) records every member of this release except the checksum file itself. It uses file contents as distributed. The separate numerical and application checks also verify their own inputs.

## Offline replay

Run in the directory that contains this file using CPython 3.11 with NumPy installed (tested with 2.4.6). Each command is read-only. Enable assertions and disable bytecode writing. The two full replays take several minutes on an ordinary workstation. No LLM, account, judgment file, corpus text, inference service, fee, network or proprietary optimizer is required for these commands.

```text
python -I -B -X utf8 verification/verify.py --hashes
python -I -B -X utf8 verification/walkthrough.py
python -I -B -X utf8 verification/verify.py --full
python -I -B -X utf8 validation/verify_app.py
python -I -B -X utf8 revision/review_checks.py
```

For a quick inspection, omit `--full` for a shorter numerical check, or run `python -I -B -X utf8 validation/witness.py` for the separate proof of the changed-sentence minima. The calculator `verification/choose.py` accepts a new set of counts, returns a common assignment and shows its cost. See [the numerical guide](verification/README.md). For an optional replay from original inputs consult the [source record](verification/SOURCES.md) and [environment record](verification/RUNTIME.md). The supplied numerical data have no source or output sentences. They are sufficient to replay decisions, equalities recorded as local output classes, and proof checks. Verifying that the equality classes represent the actual strings additionally requires the pinned public inputs and their original permissions.

## Reading the evidence

| Question | Reproducible record |
|---|---|
| Were the protocol, exclusions and test boundary recorded? | [Plan](verification/data/protocol.md), [exclusions](verification/data/admissibility.md), [development hashes](verification/data/holdout-lock.json). A local timestamp is not an independent registration. |
| Are the four published combinations affected? | [Published contrasts](verification/expected/BEA-named.csv), [common assignments](verification/expected/table-published.csv), [fitted decision costs](verification/expected/table-decisions.csv), [assignments](verification/expected/published-plans.csv). |
| How frequent is the event in this design? | [Full denominators](verification/expected/table-frequency.csv), [source breakdown](verification/expected/table-strata.csv), [repeated comparisons](verification/expected/survivors.csv), [draws](verification/expected/table-draws.csv). A subset in an archive need not have been deployed. |
| Are the counts recovered after changing the rule? | [Both rules](verification/expected/table-two-rules.csv), [all four](verification/expected/table-union.csv), [named cases and thresholds](verification/expected/table-exhibits.csv). |
| Can duplicate credit or another reference change interpretation? | [Additional claims](validation/expected/claims.csv), [alternate references](validation/expected/references.csv), [duplicate-free optima](validation/expected/sensitivity.csv). The strict frequency stays defined by the original additive objective. |
| How many sentences must change? | [All fitting and transfer checks](validation/expected/consequences.csv), [exact minima on retained transfer inputs](validation/expected/minima.csv), [eight fitting-set residuals](validation/expected/residual-minima.csv), [proof description](validation/README.md). |
| Are the public later-system scores fully reproduced? | [Display audit](verification/expected/display-check.csv). The original environment is unresolved. Exclusion controls are included. |
| Do assignments extrapolate to a new release? | [Retrospective check](verification/expected/last-version.csv). This is an audit on existing releases. |

The checksums in both directories use SHA-256 over unmodified bytes. The numerical checks compare newly calculated outputs with the archived results. Source terms remain with the upstream projects. This archive is for research verification. It contains no copy of third-party scoring programs, external software environments, corpus texts or human response files.
