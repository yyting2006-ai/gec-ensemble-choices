# R6. Relabeling, shared draws and threshold checks

These are additional analyses of the numerical records accompanying *Do Matching Scores Identify a Grammatical Error Correction Ensemble?* We computed the summaries after examining the original results. They describe the original comparisons and thresholds. No panels, references or release pairs were selected again, and no outcomes were used to set a new loss tolerance.

## Offline check

From the directory containing [REPLAY.md](../REPLAY.md), run the command below using Python 3.11 with NumPy installed. Assertions must be enabled. This mode reads the records and regenerates all six CSV exhibits in memory. It fails on any byte mismatch.

~~~text
python -I -B -X utf8 revision/review_checks.py
~~~

The underlying numerical replay and its limits are described in [REPLAY.md](../REPLAY.md). The source for the printable [Table S1](Table-S1.pdf) is [Table-S1.tex](Table-S1.tex). Entering this directory and compiling the TeX file with XeLaTeX or Tectonic regenerates the single sheet. The computed values are also available as [CSV](annotation-by-release.csv).

## Table S1. Relabeling and hidden switches by release pair

For each pair the earlier extractor supplies the spans and both classifiers label them. The fitting rule is R. The hit and false-positive columns give changed proposed types divided by the total in the same outcome category. They count each proposal within each system, input and retained reference before subset enumeration. There are 19 archive, pool and reference combinations with 138 system–reference pairs per release pair. Shared predictions can enter with different references. Multiple occurrences of a proposal retain their multiplicity. Under R, a hit is credited to the reference type even when its proposed type changes.

| From | To | Relabeled hits / hits | Relabeled FP / FP | Rows | Width | Required | Exact | Pass | Persist |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.0.0 | 2.2.3 | 3,480/93,044 | 4,451/108,862 | 125 | 2 [1, 5] | 6 [4, 6] | 58 | 36 | 3 |
| 2.0.0 | 2.3.0 | 4,862/93,044 | 6,385/108,862 | 386 | 3 [1, 4] | 5 [4, 6] | 195 | 87 | 0 |
| 2.0.0 | 2.3.1 | 4,862/93,044 | 6,385/108,862 | 386 | 3 [1, 4] | 5 [4, 6] | 195 | 87 | 0 |
| 2.0.0 | 2.3.2 | 4,862/93,044 | 6,385/108,862 | 386 | 3 [1, 4] | 5 [4, 6] | 195 | 87 | 0 |
| 2.0.0 | 2.3.3 | 4,862/93,044 | 6,385/108,862 | 386 | 3 [1, 4] | 5 [4, 6] | 195 | 87 | 0 |
| 2.0.0 | 3.0.0 | 4,730/93,044 | 6,444/108,862 | 113 | 2 [2, 23] | 4 [4, 5] | 43 | 26 | 8 |
| 2.2.3 | 2.3.0 | 1,689/92,880 | 2,181/109,721 | 334 | 3 [3, 3] | 5 [4, 5] | 333 | 0 | 0 |
| 2.2.3 | 2.3.1 | 1,689/92,880 | 2,181/109,721 | 334 | 3 [3, 3] | 5 [4, 5] | 333 | 0 | 0 |
| 2.2.3 | 2.3.2 | 1,689/92,880 | 2,181/109,721 | 334 | 3 [3, 3] | 5 [4, 5] | 333 | 0 | 0 |
| 2.2.3 | 2.3.3 | 1,689/92,880 | 2,181/109,721 | 334 | 3 [3, 3] | 5 [4, 5] | 333 | 0 | 0 |
| 2.2.3 | 3.0.0 | 2,941/92,880 | 4,772/109,721 | 218 | 2 [1, 3] | 5 [5, 5] | 88 | 12 | 1 |
| 2.3.0 | 2.3.1 | 0/92,864 | 0/109,963 | 0 | n/a | n/a | 0 | 0 | 0 |
| 2.3.0 | 2.3.2 | 0/92,864 | 0/109,963 | 0 | n/a | n/a | 0 | 0 | 0 |
| 2.3.0 | 2.3.3 | 0/92,864 | 0/109,963 | 0 | n/a | n/a | 0 | 0 | 0 |
| 2.3.0 | 3.0.0 | 1,378/92,864 | 3,017/109,963 | 182 | 1 [1, 2] | 5 [5, 6] | 87 | 17 | 3 |
| 2.3.1 | 2.3.2 | 0/92,864 | 0/109,965 | 0 | n/a | n/a | 0 | 0 | 0 |
| 2.3.1 | 2.3.3 | 0/92,864 | 0/109,965 | 0 | n/a | n/a | 0 | 0 | 0 |
| 2.3.1 | 3.0.0 | 1,378/92,864 | 3,017/109,965 | 182 | 1 [1, 2] | 5 [5, 6] | 87 | 17 | 3 |
| 2.3.2 | 2.3.3 | 0/92,862 | 0/109,967 | 0 | n/a | n/a | 0 | 0 | 0 |
| 2.3.2 | 3.0.0 | 1,378/92,862 | 3,017/109,967 | 182 | 1 [1, 2] | 5 [5, 6] | 87 | 17 | 3 |
| 2.3.3 | 3.0.0 | 1,378/92,862 | 3,017/109,967 | 182 | 1 [1, 2] | 5 [5, 6] | 87 | 17 | 3 |
| **All** | | | | **4,064** | **3 [1, 3]** | **5 [4, 5]** | **2,649** | **490** | **24** |

- **Rows** counts switching types, once per comparison and type at exact optimality. One comparison can contribute several rows. Width and Required report the median [first quartile, third quartile]. The quantile at level q is the observation of rank ceil(q n) in increasing order, counting from one. A release pair with no exact switches has no quartiles. Pooling uses the individual rows.
- **Width** is the largest minus the smallest change in proposal count among real providers for the disputed type. The direction of the change is earlier minus later. At fixed hits, Equation 8 requires ε < 2w/(D+2w) with D = 4P+G. At ε = 1/1,000 this is equivalent to 1,998w > D. Thus **Required** is floor(D/1,998)+1. A row exactly at the continuous boundary fails the strict inequality. Each observed width is compared with its own threshold before any aggregation.
- **Exact** counts comparisons having a hidden switch at the optimum. **Pass** counts those with at least one row meeting the necessary width condition. **Persist** counts those with at least one switch certified at 0.1% loss by the complete admissible-choice test. Across pairs, 632 rows in 490 comparisons pass the width test. Of these, 37 rows in 24 comparisons persist. This rules out 2,159 of the 2,649 comparisons using only the width test. Overlap between panels and repeated tables precludes a population-frequency interpretation.
- [Proposal counts](proposal-labels.csv) give all 399 strata. [Switching rows](width-by-type.csv) records release codes, the comparison and type, D, observed and required widths, their difference, the two test indicators and the exact critical loss. The archive and line number point to the corresponding archive-specific hits CSV in the [expected results](../verification/expected/), counting the header as line one. Release code 223 means 2.2.3. Panel masks use bit i for roster position i, starting at zero.

## What changed in the 415 comparisons in Table 3?

The [cell comparisons](changed-tables.csv) are restricted to the 415 complete-extraction comparisons under R that preserve untyped component counts on each input, preserve a common optimal triple and have different fitting tables. Compare the earlier table with a hybrid table using earlier spans and the later classifier. Next compare that hybrid with the fully later table. Both comparisons use the same reference. We count a cell as different if its hits or proposals differ.

In 383 comparisons the hybrid already matches the later table cell by cell. This includes the unique exact hidden switch. In the other 32 both steps change the counts. This is an ordered decomposition of fitting tables. Counts can conceal changes in which edits occurred. Equality of counts cannot establish equality of spans or prove a causal effect of one software component.

## How Table 4 counts draws

The [ten summaries](draws.csv) cover five archives and two rules at 0.1% relative loss. The code PO denotes the paper's P with subscript zero. Each archive has 256 draws of 500 positions without replacement within a draw. The same draw is used for all applicable panels, references and rules. Each rule covers 6,144 comparisons. A positive comparison enters once even if several types switch. A positive draw enters once per archive and rule, regardless of the number of positive comparisons in that draw.

The [43 positive comparisons](positive-comparisons.csv) give 25 cases in 24 draws for R and 18 cases in 18 draws for P with abstention. The only duplicate draw within a rule is CoNLL draw 133, reference 2, under R. The panels of 8 and 12 submissions each switch on three types. Together they count as two cases and one positive draw. The two rule totals are descriptive sums. Each interval uses the 256 draw indicators for just one archive and one rule. The script inverts each binomial tail at 0.025 with integer polynomial comparisons and brackets each endpoint to within 2⁻³⁸ before rounding.

For BEA draw 149 under P with abstention, panel C2 gives 97 of 4,372 retained blind inputs with fixed application labels and 132 of 4,365 with classifier-specific labels. Both are minima for the same sampled fit. The [application checks](../validation/expected/minima.csv) preserve the separate denominators and the corresponding full-development results. Draw numbers start at zero. References start at one.

## When hits move in Equation 9

Two systems hit different reference edits. Each proposes only its own hit. There are two types. The systems exchange the proposed types between environments. Assigning each type to the system with its hit attains one in each table. The two optima use opposite assignments. At least one fit loses a hit if the fits share a provider on a row. A constant assignment scores 5/6 in each table. At ε = 1/6 the spread is 2(5−4·5/6) = 10/3 = 10εH. This is the boundary where a shared choice becomes possible. The strict inequality is necessary and sharp. The script enumerates the assignments both with and without abstention. A separate check of [row bounds](../verification/expected/row-bounds.csv) finds equality at the critical loss in 23 of 2,433 forward rows with changing hits under proposal credit. These are comparison–type rows and belong to a different rule set from Table S1.
