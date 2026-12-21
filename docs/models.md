# Models and checkpoints

Every pretrained checkpoint and borrowed code, with its source and licence (specification section 6).

| Used for | Name | Source | Licence | State |
|---|---|---|---|---|
| Audio front end | wav2vec 2.0 XLS-R 300M (`facebook/wav2vec2-xls-r-300m`) | <https://huggingface.co/facebook/wav2vec2-xls-r-300m> | Apache-2.0 | Downloaded by the training notebook; not in this repository |
| Audio back end | AASIST graph-attention back end, as combined with XLS-R in SSL-AASIST | <https://github.com/TakHemlata/SSL_Anti-spoofing> (MIT, Copyright 2022 Hemlata); AASIST <https://github.com/clovaai/aasist> | MIT | Code adapted in `ml/audio/ssl_aasist.py`, licence in `ml/audio/LICENSE-SSL-AASIST` |
| Audio training data | ASVspoof 2019 LA | <https://zenodo.org/records/6906306> | ODC-By | Downloaded by the notebook; manifest only in Git |

Trained weights (`*.pt`) are never committed. They stay in Kaggle output and private storage.
