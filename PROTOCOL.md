# Duplicate-aware Data-OOB audit — prospective protocol v1

No fitted models, scored predictions, ranking metrics or removal outcomes have been collected for this project. Structural metadata/group checks only. Freeze this protocol, cohort files and implementation before scored execution.

## Source and scope

Kwon & Zou, ICML2023 Data-OOB, Eq2, AppendixA and duplicate caveat inSection6. We adapt Eq2 using modern sklearn public APIs, not execution of the author's old private sklearn subclasses. No novel method claim; deduplication is explicitly suggested in the source paper. Not a12-dataset/50-repeat/full-Shapley benchmark reproduction.

Two actual paper datasets: polOpenML722v2, electricity44080v10. ARFFbytes match upstreamMD5 and localSHA256inDATA_RECEIPTS.json. Author preprocessing utils separates nominal fields from numeric; author datasets.py selects X_num only. Thus exclude nominal electricityperiod; retain numericdate and the other5numericfeatures, matching six dimensions. Pol48numericfeatures. This explains the earlier7-field discrepancy without guessing a date exclusion. No raw data redistribution license inferred from OpenML'sPublic label.

## Cohorts and corruption

First group exact equal numeric feature vectors before splitting, retain lowest original row index per group and record all member indices. All observed groups have consistent original labels (preflight:14958polgroups,38435electricitygroups); abort if later conflicts/missing/nonfinite. No label-based selection/filtering. For each seed20261217..20261221 and dataset, PCG64(seed) permutation over source groups: first1000training, next3000holdout; disjoint full groups. Fit centering/scaling on training groups only, unlike original global normalization. Trees need no scaling but this fixes numeric representation. Binary labels mapped lexicographic order, no feature selection.

Flip exactly100 of1000training group labels using PCG64(seed+10000), choosing without replacement; binaryflip1-y. Holdout labels unchanged. Reuse identical training/holdout/corruption across multiplicities1,2,4. Replicate every traininggroup uniformlym times, allcopiesinheritobservedlabel. Artificial multiplicity/is_known_flip are evaluation fixtures, not discovery of real mislabeled records. No test labels used in valuations/rankings.

## Model and saved evidence

For each of2datasets×5seeds, fit row-bootstrap bagged trees at m1,m2,m4:800trees per forest, nrows bootstrap draws with replacement, DecisionTreeClassifier(max_features='sqrt',random_state=(seed*10000+b)%2**32, defaultotherparameters), explicit sample_weight counts on all replicatedrows; serial CPU, noGPU. BootstrapPCG64(seed+20000) resets at eachm. Save packed per-row inbag mask, per-tree traininggroup predictions and whole-group holdout predictions per-tree, plus all score numerators/denominators. Train one deduplicated800-tree reference on1000groups with same seeds/bootstrapprocedure; m1rowforest must equal this reference. Reuse its scores/holdout predictions at allm rather than retrain identicalcontrol. Total40forests/32000trees. Whole task cap30minutes, stop and preserve terminal/partial output if exceeded. Process timeout observation never triggers automatic restart.

Three review policies: (1)ordinaryEq2rowOOB: calculateeachcopy's correctness average overtreeswherecopyabsent, then averagecopyvalues to score a sourcegroup; (2)same-trained-forest whole-group OOB: onlytreeswithallcopiesabsent; (3)deduplicated OOBreference. Policy2withfewerthan32eligiblevotesabstains, leavingunscoreditemsunranked. No noise-probability/safe-deletionclaim. Track howmanyordinaryrowOOBvotesstillcontainasiblingcopy.

## Registered endpoints

Primary: difference in number of synthetic corrupted sourcegroups found within100groupreviews between deduplicatedreference andordinaryrowOOB at m4, averaged over10dataset/seedblocks. Allgroupreviewsrankascending score; tiesbyoriginalsourcegrouprepresentativeindex. Randomcontrol uses PCG64(seed+30000) grouppermutation. Reportperdataset/perseed/permultiplicity, notonlypooledmean. Paired10000bootstrapresamplesof10blocks, PCG64(1729),percentile95%CI; fiveoverlappingsplitsperdataset arenotindependentpopulations, soCIisdescriptiveonly.

Secondary: precision/recall/APover1000groups, whole-groupeligiblevoteavailability/min/median/max and coverage≥32, sibling-contaminatedvotepercentage; intersection/overlap of reviewsets. APusesgroupflipmask only afterrankings frozen. Missingvotesareundefined, notzero orclean; group-OOBprecision/recallatbudget100 usesmin(100,eligiblecount)actualreviewsandreportsdenominator. No faircomparisonclaimifcoverage differs.

Application effect: simulate manual correction of the first100reviewedgroups to theirknownoriginalfixturelabels, retrain LogisticRegression(max_iter=2000,C=1,random_state=seed) on1000uniquegroups; compareoriginalnoisybaseline,ordinaryrowOOB,dedup,groupOOBeligibleandrandom. Fitontraininggroupsonly, evaluateclean3000-groupheldoutaccuracy. Do not evaluateon training or tune reviewbudget. Saveallholdoutpredictions. This uses oracle repair of authored flips and is not autonomous real-world label correction. Groupreviewscore estimates are not causal marginal contributions.

## Validation and publication

Independentchecker from rawpackedmasks/predictions recomputesalleligibility/scores/rankings/reviewmetrics/summary and checks groupdisjointness/100flips andnoisycopyconsistency. Separatelimitedtree-replaycheck can supportimplementation, butnoindependentfullretrainingclaimunlessactuallydone. Preservefirstoutcomes/failures andneverchangeprotocolafterseeingresults. Fullsourcepapertextread;remainingvisualchecksnotproofcertification.

Build usefulsource-groupreviewqueue with votecoverage, sibling leakage, before/afterlabel-fixturecomparison, controls,source linksandexport. Serveonlyderived metrics/predictions/indices, not rawfeatures. Explainifdedupissufficient orcandidateabstains; donotmanufacturegain. Curatedpublicrootonly,no private history/contact records. NativeQA/hostedartifactbytechecks/tracker/unsentdraft required. NoGmail/outreach.

## Pre-scoring implementation clarification

The unbounded seed*10000+b exceeds sklearn32bit seed range. Before any fit, apply modulo2**32 to every tree seed. Original protocol retained in69b631d; this clarification is prospective, not selected from outcomes.
