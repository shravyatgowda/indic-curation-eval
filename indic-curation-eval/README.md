# Indic code-mixed curation and eval split

Cleans Kannada/Hindi/English text, redacts emails and Indian mobile numbers, removes exact and near duplicates (MinHash LSH) and writes a deterministic, leak-checked train/eval split with a SHA-256 manifest.

## Run (Python 3.9+, no dependencies)

    python src/curate.py
    python -m unittest discover tests

## Layout

- `data/raw/sample.jsonl`: small synthetic sample
- `output/`: results of running the pipeline on that sample

## Limits

- Romanized Kannada or Hindi is labeled as Latin.
- PII rules cover emails and mobile numbers only.
- No embedding-based deduplication yet.
