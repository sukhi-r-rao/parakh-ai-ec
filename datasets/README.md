# Datasets

Only manifests (CSV) belong in Git. Raw files are downloaded by `scripts/download_*.py`,
tracked with DVC in private storage, and ignored by Git. Consent forms never go here.

Put downloads in `datasets/raw/<name>/`, which Git ignores entirely. Each prepared dataset then has
`datasets/<name>/manifest.csv` and `removed.csv`.

```
python scripts/make_splits.py --help
```
