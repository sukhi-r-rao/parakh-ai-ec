# Dataset access requests

## Decision of 14 December 2026

The project owner chose to work on **voice and pictures only for now**. The video datasets are
deferred, not dropped: the specification still requires the video module. Reasons: the team has no
academic email, which the FakeAVCeleb and Celeb-DF forms ask for.

No video request has to be sent yet. The list below is the original one.

The owner also chose to use **open speech datasets instead of recording people**. Before any voice is
cloned, read that dataset's terms and confirm they allow it.

IndicVoices, checked on 14 December 2026: licence CC BY 4.0; the access gate asks only to share the
Hugging Face email and username. The paper (arXiv 2403.01926) says participants gave written
consent for use "to enhance speech technology", commercial or not. No mention of voice cloning, for
or against, was found. CC BY 4.0 does not license privacy or publicity rights. So cloned clips stay
private, are never presented as the speaker, and are not published unless AI4Bharat confirms.

The Stage 1 gate requires every request to be sent. Only the project owner can do this, because
the forms ask for a name, institution and agreement to licence terms.

Open each page, read the current terms, and follow its instructions. The pages responded on
14 December 2026; the access rules below come from the specification or are still to be checked.

| Dataset | Page | Access form? | Sent on | Approved on |
|---|---|---|---|---|
| ASVspoof 2019 LA | <https://datashare.ed.ac.uk/handle/10283/3336> | check | | |
| ASVspoof 2021 LA/DF | <https://www.asvspoof.org/index2021.html> | check | | |
| In-the-Wild | <https://deepfake-total.com/in_the_wild> (script: `scripts/download_in_the_wild.py`, direct link, about 8.2 GB) | check | | |
| MLAAD | <https://huggingface.co/datasets/mueller91/MLAAD> | check | | |
| Common Voice (Hindi + second language) | <https://commonvoice.mozilla.org/en/datasets> (did not respond to the check) | check | | |
| IndicVoices | <https://ai4bharat.iitm.ac.in/datasets/indicvoices> | check | | |
| VoxCeleb1 test pairs | <https://www.robots.ox.ac.uk/~vgg/data/voxceleb/> | check | | |
| GenImage | <https://github.com/GenImage-Dataset/GenImage> | check | | |
| FaceForensics++ (c23) | <https://github.com/ondyari/FaceForensics> | **yes** | | |
| Celeb-DF v2 | <https://github.com/yuezunli/celeb-deepfakeforensics> | check | | |
| FakeAVCeleb | <https://github.com/DASH-Lab/FakeAVCeleb> | **yes** | | |
| HC3 (text, stretch) | <https://huggingface.co/datasets/Hello-SimpleAI/HC3> | check | | |
| RAID (text, stretch) | <https://github.com/liamdugan/raid> | check | | |

Send the restricted ones first. A college email address, ideally with a supervisor copied in,
improves the chance of approval.

## Text for a request form or email

> I am a final-year student at [college], working on Parakh AI, a non-commercial research project
> on detecting AI-generated and manipulated media, supervised by [supervisor name and email].
> I request access to [dataset] to train and evaluate detection models. I will follow the
> licence terms, will not redistribute the data, and will cite the dataset in any publication.
>
> [name], [college email]
