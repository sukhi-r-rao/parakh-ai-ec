# Stage 3 results: data

Date: 15 December 2026. Machine: Windows 11, Docker 29.3.0.

## Gate

| Requirement | State |
|---|---|
| Data tests pass | **Done.** 57 unit tests pass. |
| Split leakage test passes | **Done**, in the tests and on the real ASVspoof 2019 LA manifest (121,461 files, no group in two splits, no repeated sample id). |
| At least 10 consented speakers recorded | **Replaced.** The project owner chose open speech datasets instead of recording people (14 December 2026). The gate is met only when those datasets are downloaded and their terms are confirmed to allow cloning. |

Stage 1's gate is also still open (dataset requests not sent; no run on a second machine).

## What is built

- Manifest format, exact duplicate removal, near-duplicate removal for images (Hamming distance 5
  or less), 70 / 15 / 15 split by `group_id` with seed 42, held-out generators, `removed.csv`.
- Readers for ASVspoof 2019 LA, In-the-Wild and GenImage (`scripts/make_splits.py`).
- `scripts/check_data.py`: columns, group leakage, repeated ids, identical files in two splits,
  files that do not decode, class balance report.
- `ml/common/whatsapp_sim.py`: image, voice note and video compression, and "forwarded twice"
  (`docs/whatsapp_simulation.md`).
- `scripts/download_in_the_wild.py`: resumable download (link checked on 15 December 2026, about
  8.2 GB, not downloaded) and a safe unzip.

## Measured

| Check | Result |
|---|---|
| Unit tests (data, checks, downloads, WhatsApp simulation) | 57 passed |
| ruff, black, mypy | clean |
| ASVspoof 2019 LA manifest | train 25,380 / val 24,844 / test 71,237 (official splits kept) |

Class balance of the ASVspoof manifest, the same in every split:

| Split | Bona fide | Spoof |
|---|---|---|
| train | 2,580 (10%) | 22,800 (90%) |
| val | 2,548 (10%) | 22,296 (90%) |
| test | 7,355 (10%) | 63,882 (90%) |

This is how the dataset is published. Training in Stage 4 must allow for it (class weights or
balanced batches), and accuracy alone must not be reported on it. The test set also holds
generators A07 to A19 that training never sees.

## Not done, and why

- **Download scripts for the other datasets.** Only In-the-Wild has a direct public link. The rest
  need an access form, a login or a manual download, so they are listed in `dataset_access.md`.
- **`build_benchmark.py` and the Parakh benchmark.** It needs the voice-cloning tools of Stage 4
  and consent-checked source speech.
- **The WhatsApp simulation on a whole dataset, and the real-channel recordings.** The simulation
  is built and tested on small files. The 300 re-recorded clips and 100 real WhatsApp voice notes
  need people and phones.
- **Consent form template and benchmark recording.** Not needed while nobody is recorded.
- Checks on real audio and video decoding were run only on test files, not on the ASVspoof audio
  (the raw files are on the owner's disk, outside this repository).
