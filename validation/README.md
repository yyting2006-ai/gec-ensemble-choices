# Consequences of the 263 strict events

This directory is an extension of the [numerical supplement](../verification/README.md). Keep the two directories side by side. The analysis is post hoc. Its scope and the reason for the extra score checks are documented in [plan.md](plan.md) and [checks.md](checks.md).

## Reproduce the results offline

From the directory containing this file, run the following command with CPython 3.11. The extension uses only the standard library. Keep assertions enabled. No writing, download or software installation is required.

```text
python -I -B -X utf8 verify_app.py
```

The procedure checks both manifests. It selects all qualifying comparisons from the original six ledgers, fits score envelopes anew, tests the exact and 1/1000 admissible sets and reconstructs the numerical outputs from local equivalence classes. No text is needed to test the score arithmetic or solution sets. Verifying the underlying extraction and string equivalences themselves requires access to the public files, as described below.

## Units, keys and checks

* `archive` and one-based `line`, counting the header as line 1, identify a record of `verification/expected/<archive>-hits.csv`. `policy` distinguishes the rule even if the panel and release contrast recur. Codes R, RO, P and PO correspond to reference or proposed credit with O indicating optional abstention. N indicates complete extraction and F forward relabeling. Release codes omit dots. `loss` is in units of 1/10000. A zero loss tests exact optimization **within the 263 cases selected at 1/1000**. Use the original frequency table for the census at zero loss.
* [coverage.csv](expected/coverage.csv) counts distinct input–reference–provider–extraction–classifier comparisons, pooling across qualifying panels. Each was rechecked for all reference-credit category counts by the original 2.0.0 comparison routines. `repeated_uncredited` counts excess occurrences of unmatched keys across those comparisons and can repeat the same record across versions. It counts no duplicated reference hit.
* [consequences.csv](expected/consequences.csv) gives `can_match`, `forced` and `conflict`. If any qualifying local plan could conflict, the entire input goes in the last column. The remaining inputs have either intersecting or disjoint sets of possible token sequences, respectively. The three cells sum to `n`. `distinct` and its two subcounts restrict to the first occurrence of each source token sequence, also excluding fitting sources on transfer. Possible agreement on individual inputs need not be jointly attainable. No lower bound here is an estimate of improved accuracy.
* The two fitting-set applications use fixed earlier native edits and labels (`fixed`), or the respective fitting edits and labels (`follow`). Transfer uses the previous Wikipedia development inputs without refitting. Its application edits always use the earlier native labels. `fixed` uses only the row's fitting rule. `union` allows either side to choose its own rule and any assignment within tolerance under that rule. This comparison allows different fitted counts. A union of feasible plans does not allow mixing fitting rules between types in one plan.
* [by-rule.csv](expected/by-rule.csv) counts events with a positive lower bound and repeated comparisons with any or all copies positive. `varied_copies` counts equivalence classes whose lower bounds vary within a class. Sums over comparisons describe repeated input occurrences, never independent inputs. The credit columns count events, once per event even if both sides qualify.
* [credit.csv](expected/credit.csv) distinguishes the number of matched keys with inconsistent proposed labels across providers and the subset of keys for which a plan could select two hits under different labels. For each pair, fixing those two rows and maximizing the remaining contributions gives an exact feasibility test. Different duplicated keys need not coexist in one plan. Under reference credit the matched key belongs to one row only.
* [sensitivity.csv](expected/sensitivity.csv) reports whether each side has a duplicate-free exact optimum. At zero loss, any row maximizer can be taken independently. A search branches only on rows that may duplicate a hit in some optimum. Each recorded `type=provider` uses zero-based indices. The first maximizing choice is used elsewhere, and no such records are needed under reference credit. For a negative result a second program independently minimizes excess credits at the optimum. If both sides have a clean optimum, excluding duplicate hits leaves the attained optimum unchanged and can only remove near-optimal assignments. Otherwise this check is inconclusive about a constrained refit. `counts_*` tests the common triple for a rule, `switch_*` gives the bit mask of switching types, and `union` applies the stronger union test to all four rules. A positive mask need not imply count agreement.
* [references.csv](expected/references.csv) records the retained reference indices, all indices supporting a strict event at each tolerance, and whether the same type works across all of them. The primary cases each have at least two retained annotations. `at0` and `at10` require a strict event on any type, with the panel, policy, procedure and releases fixed.

## Local equivalence data

There is one compressed JSON object per archive with a qualifying case. `tables` links a case line, application and label setting to triples [pattern index, multiplicity, number of distinct new sources]. The array `pats` contains two entries per pattern, one per side. An entry lists a layout and a table of [local choices, output class]. The layout consists of type indices and bitmasks grouping providers with the same local action. Option indices in the local choices refer to these masks. Empty actions can share a mask. Output numbers are valid only within a pattern across the two sides. Equal numbers indicate equal token sequences and −1 indicates a possible conflict. No sentence number, edit span, content hash, reference or output tokens are provided.

`shared` groups records by [zero-based reference, donor, classifier, pool]. Each member is a list of [provider, proposed type] pairs for the same matched key and its multiplicity. Only groups with differing proposed types are needed. `extra` contains [reference, donor, classifier, pool, provider, excess occurrences] for repeated unmatched proposals. `checked` gives the number of fresh comparisons against the stock routines. Matching the numeric records does not authenticate an unseen token string.

## Optional end-to-end check

Read [the source terms](../verification/SOURCES.md) and [environment instructions](../verification/RUNTIME.md) before using any public files. This step is separate from offline verification. It needs the same locally installed scoring environments and the pinned files, processed in memory, with only noncommercial research use. Run once per indicated archive. Supply the path to your own verified local configuration. The script compares the decompressed payload without changing the published files.

```text
python -I -B -X utf8 derive.py --noncommercial-research --config <config> FCE-dev
python -I -B -X utf8 derive.py --noncommercial-research --config <config> Wiki-dev
python -I -B -X utf8 derive.py --noncommercial-research --config <config> Wiki-test
python -I -B -X utf8 derive.py --noncommercial-research --config <config> CoNLL
```

The other two archives have zero qualifying rows. They require no additional input access for this check.

## Lower bounds and attainable minima on separate application data

The [global check](global-check.md) fixes the conflict exclusions before asking whether a pair of decisions works on every retained input. [minima.csv](expected/minima.csv) is the result for all 62 settings. Each `test-N` refers to line N of the Wikipedia test strict-case ledger, with application on Wikipedia development. `fixed` and `union` have the meanings above. The additional controls use names from the core supplement, with N, F or case denoting the fit. The Wikipedia test fit and the named Wikipedia examples overlap. These controls are never additional frequency observations.

* `sentence` counts the inputs on which the sets of local outputs have no intersection, taking the rule union before comparing where applicable. `rule_pair` requires one fixed rule on each side across all inputs and minimizes that conditional bound over allowed rule pairs. `minimum` is the exact minimum on `safe`, the inputs retained after excluding `omitted`. No assertion is made about optimal conflict resolution on omitted inputs.
* [joint.csv](expected/joint.csv) records complete attaining assignments and exact relative losses. Each of the 54 space-separated numbers indexes a provider in that numerical pool. Its size is the index of the optional empty provider. The `lower` field is a preliminary lower bound from conditioning on one row per rule pair, so it may be below the certified minimum. The `upper` field is achieved by the two plans and equals the proven minimum. A bounded search is used only to find these plans.
* [proof-tree.json](expected/proof-tree.json) gives, in this order, the name, setting, loss, claimed minimum, and list of [left rule, right rule, tree]. A null tree is a leaf. A branch is [variable, children] where each child is [provider, subtree]. A variable is the type index plus 54 on the right side. All feasible remaining provider choices must appear at a branch. The two budgets are separate. The solver never prunes on an assumed independence of the sentences.
* `witness.py` verifies these certificates without calling the branch generator or its constraint simplification. It checks each score, application code, and conflict exclusion. At each leaf it computes possible local outputs conditional on the chosen rows, allowing a superset that ignores any further joint budget restrictions. The leaf is valid if at least the claimed number of inputs lack a common output even in this superset. All rule pairs must be covered. Together with the explicit plans this proves the minimum. Run `python -I -B -X utf8 witness.py` for this check alone.

The article reports local bounds for in-sample applications and exact retained-set minima for transfers to separate files. A zero minimum need not mean identical text on every omitted sentence. A positive minimum may hold even when every single sentence separately has a possible match.

## Completing the fitting-set check

In the fixed application on the fitting sets, 255 of 263 lower bounds were positive. In the application following each classifier, all 263 were positive. The eight unresolved fixed cases were **all** the zeros, identified after the local check. For these alone, we reused the same branch proof and witness verifier without introducing any new panel, data, rule or threshold. [residual-minima.csv](expected/residual-minima.csv) gives their exact retained-set minimum of two. A zero local lower bound therefore did not establish a common output. The other fitting-set counts remain lower bounds. Rows with a possible double credit are still subject to the separate scoring caveat.

Run `python -I -B -X utf8 residual.py` to verify the eight additional results. The final verification suite also checks that invalid branches and infeasible or altered witnesses are rejected. The [summary](expected/claims.csv) compiles the additional numerical statements in the article.
