# Datasets

Only manifests (CSV) belong in Git. Raw files are downloaded by `scripts/download_*.py`,
tracked with DVC in private storage, and ignored by Git. Consent forms never go here.

Put downloads in `datasets/raw/<name>/`, which Git ignores entirely. Each prepared dataset then has
`datasets/<name>/manifest.csv` and `removed.csv`.

```
python scripts/make_splits.py --help
```

## Sources

| Folder | Dataset | Licence |
|---|---|---|
| `asvspoof2019_la` | [ASVspoof 2019](https://doi.org/10.7488/ds/2555), logical access. Prepared on 14 December 2026 from a Kaggle copy (`awsaf49/asvpoof-2019-dataset`); its counts match the official protocol. | Open Data Commons Attribution |
