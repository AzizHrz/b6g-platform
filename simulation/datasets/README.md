# Datasets

A pipeline that cleans eight datasets, computes features from past values only, and splits them by time. The [catalogue](catalog.yaml) lists each source.

**Status: synthetic samples.** Each dataset is a sample of 100 rows. These figures check the pipeline, not network behaviour.

All eight datasets have a validated manifest. Seven are split by time into training, validation and test blocks. The eighth, `v2x_results`, has no time column and is not split. Cleaning removed 10 duplicate rows from it.

No external dataset was downloaded or is redistributed here.

![Time-based split of the slice metrics sample](figures/split_d1.png)

## Sources

`results/summary.csv`, `results/manifests/`

The code of this study will be added in version 1.1.
