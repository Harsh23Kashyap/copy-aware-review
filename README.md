# Copy Review

A duplicate-aware review desk for Data-OOB. One row can be out of a bootstrap bag while an identical sibling remains in training.

In this fixed two-dataset experiment, four copies per source group caused about95%of ordinary OOB votes to retain a sibling. Deduplicating before valuation found13.9more injected flips per100source-group reviews than ordinary row-OOB. Filtering the existing trees for whole-group exclusion left too few votes to review any group at the registered32-vote minimum. Both outcomes remain visible.

- [Interactive review bench](https://harsh23kashyap.github.io/copy-aware-review/)
- [Protocol](PROTOCOL.md) and [findings](FINDINGS.md)
- [First saved evidence](analysis/results.jsonl) and [independent check](analysis/independent-check.json)

## Use the saved-result application

Choose dataset, fixed split and copy multiplicity. Compare row OOB, whole-group exclusion, the deduplicated reference and random review. Inspect a source group's votes, sibling leakage and known fixture labels. Export a review memo with evidence hashes and personal notes.

The budget slider explores the frozen ordering. The saved oracle-repair accuracy is a separate fixed100-review experiment; it does not change with that slider. Under abstention, precision is undefined and actual reviews are zero. Raw feature vectors are not served. This is saved replay, not model training or an automatic label-repair service.

```sh
python3 scripts/check_saved.py
node --check site/app.mjs
python3 scripts/build_site.py
python3 -m http.server 8000 --directory _site
```

Open http://localhost:8000. The initial index is about11KB; each experiment block is fetched and checksum-verified on demand.

## Research scope

Two paper datasets, polOpenML722v2 and electricity44080v10; five fixed source-group splits each. Per split:1,000unique training groups,3,000disjoint holdout groups,100synthetically flipped group labels. All groups receive1,2or4exact copies. Forty forests with800trees each were fitted once. Copies inherit their source group's observed label; the experiment does not identify errors in the original datasets.

Primary result:+13.9injected flips found per100reviews for deduplication versus row-OOB at four copies; descriptive paired bootstrap interval[12.2,15.5]. Splits overlap within datasets, so this is not a population-level confidence claim. Downstream accuracy gains after oracle correction were much smaller than detection gains. Deduplication is a strong control explicitly suggested by the paper, not an omitted baseline or a claimed new algorithm.

## Recompute and independently check

Use an isolatedPython3.12environment and installrequirements.txt. Then:

```sh
python scripts/fetch_inputs.py
python scripts/check_outputs.py
```

The checker recomputes scores and ranks from saved bootstrap masks/weak-learner predictions, checks heldout accuracy and AP, and retrains60selected trees. It shares sklearn primitives and does not independently retrain all32,000trees. CI runs the dependency-free saved arithmetic/hash/projection gate, not fresh model training.

For a fresh full collection, use a separate temporary copy of this repository. Remove only that copy's analysis/results.jsonl and analysis/terminal.json, then run scripts/run_study.py, scripts/analyze.py and scripts/check_outputs.py there. Never overwrite the original first outputs. The collector refuses an existing results file. Report platform differences rather than silently replacing scientific seals.

## Sources and limits

Kwon and Zou, [Data-OOB: Out-of-bag Estimate as a Simple and Efficient Data Value](https://proceedings.mlr.press/v202/kwon23e.html), ICML2023. [Author implementation](https://github.com/ykwon0407/dataoob). Our implementation adapts Eq2 using modern sklearn public APIs; it does not execute or redistribute the original implementation's old sklearn-internal subclasses.

Source grouping precedes splitting, and scaling is fit on training groups only. The electricity nominalperiodfield is excluded, matching the author's numeric-only feature selection. These choices do not reproduce every preprocessing step or full12-dataset paper benchmark. Data scores are not calibrated error probabilities, causal contributions or safe-deletion certificates. Unknown groups, near-duplicates and inconsistent labels are outside scope.

Raw datasets and scholarly PDFs are not included. OpenML metadata labels both datasetsPublic; that label is not treated as a detailed redistribution license. Derived indices, vote evidence and predictions are released for review. See THIRD_PARTY_NOTICES.md. No endorsement or affiliation is implied.
