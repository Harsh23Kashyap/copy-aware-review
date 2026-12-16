# Data-OOB duplicate-aware audit — first findings

Two source paper datasets (`pol`, `electricity`), five fixed splits each, 1,000 unique training feature groups and 3,000 disjoint holdout groups per split. Exactly 100 training-group labels were synthetically flipped; copies inherit that observed label. Multiplicity is uniformly 1, 2 or 4. This is a controlled duplicate experiment, not discovery of mislabeled original data or the source paper's complete benchmark.

Protocol/cohorts frozen at69b631d, prospective supported-seed clarification and implementation2283e65, first complete outcomesd69de2a. The run completed30blocks/40forests/32,000trees in53.40seconds on localCPU. Time is collection metadata, not a controlled speed comparison. All first outputs retained. No tuning/rerun after outcomes.

## Primary finding

At four copies per source group, deduplicated OOB found **13.9 more injected flips per 100 group reviews** than ordinary row-OOB, averaging ten dataset/seed blocks. Paired differences were13,18,13,13,13,15,17,17,11,9. The registered descriptive bootstrap interval is[12.2,15.5] additional flips per100reviews. Splits overlap within datasets; this is not a population-level confidence claim or evidence on other datasets/models.

| Dataset / copies | Row OOB: flips found in100reviews | Deduplicated: flips found | Whole-group OOB: flips found / actual reviews | Groups with ≥32 eligible votes |
|---|---:|---:|---:|---:|
| pol / 1 |85.8|85.8|85.8 /100|1000|
| pol / 2 |82.8|85.8|83.6 /100|1000|
| pol / 4 |71.8|85.8|0 /0|0|
| electricity / 1 |45.8|45.8|45.8 /100|1000|
| electricity / 2 |42.4|45.8|44.8 /100|1000|
| electricity / 4 |32.0|45.8|0 /0|0|

Means are over five fixed splits. At m1, independent row and deduplicated forest masks/predictions agree exactly. The deduplicated reference is deliberately reused across m2/m4 because its inputs do not change; those repeated reference values are not additional independent runs.

## Why row-held-out is insufficient here

Sibling contamination is0% at one copy,63.22% at two and95.04% at four: a held-out row's value is often scored by a tree trained on an identical sibling. Bootstrap patterns are shared across datasets under the fixed seeds, so identical coverage/contamination counts across datasets are expected, not independent evidence.

Whole-group exclusion removes that particular leakage without retraining, but at four copies there are too few eligible trees to meet the registered32-vote floor for any group. Zero reviewed/zero found means abstention, not zero error or confirmed clean records. Group AP over all1,000records is undefined under abstention and is not reported as a zero. At two copies, group exclusion improves detection over row-OOB on average but does not beat the deduplicated reference. Deduplication is the stronger practical control here.

## Application effect is smaller than detection gain

After oracle correction of100reviewedgroups and logistic-regression retraining, mean heldoutaccuracy at four copies:

| Dataset | Noisy baseline | Row OOB review | Deduplicated review | Random review |
|---|---:|---:|---:|---:|
| pol |86.607%|87.407%|87.787%|86.420%|
| electricity |73.607%|73.633%|73.713%|73.533%|

Finding more injected label errors does not imply a large downstream accuracy gain. These are known-label fixture repairs, not automatic real-world corrections. There were no recorded logistic-regression convergence warnings. No superiority over general data-valuation methods, fairness, safe deletion, near-duplicate handling or causal attribution is claimed.

## Validation and source boundaries

Independent checker reads saved packed bootstrap masks and weak-learner predictions, recomputes30,000source-group scores, ranks, review counts, precision/recall/AP and heldoutaccuracy; verifies disjoint source groups,100flips and m1/reference equality; recreates first/last trees of30rowforests (60of32,000trees), and checks primary paired analysis. It shares sklearn primitives; it is not independent full ensemble retraining. Detailed terminal report isanalysis/independent-check.json.

Source paper explicitly identifies duplicates as a caveat and suggests deduplication. This is a practical diagnostic/application of that direction, not a novelty claim. Author's code separates nominal features and uses numeric-only arrays, explaining electricity's six-feature setting (nominalperiodexcluded, numericdateincluded). We use train-only scaling and source-group disjoint splits, so do not claim an exact paper-table reproduction.

## Next deliverable

Build a review desk showing copy multiplicity, same-tree sibling leakage, whole-group vote coverage/abstention, error-detection curves, downstream repair effects, per-group evidence and memo export. Publish derived metrics/indices only, with raw ARFF features kept private. BrowserQA, curatedGitHub/hosting, tracker and unsentdraft remain pending. NoGmail/outreach used.
