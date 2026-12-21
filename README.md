# FLaRE

**Fidelity Where You Look, Realism Everywhere: Attention-Guided Additive Fidelity Allocation for Generative Image Compression**

Jooyoung Lee<sup>1\*</sup>, Yeongwoong Kim<sup>2\*</sup>, Hui Yong Kim<sup>2</sup>, Seong-Jun Bae<sup>1</sup>, Jungwon Kang<sup>1</sup>

<sup>1</sup>Electronics and Telecommunications Research Institute, Republic of Korea
<sup>2</sup>Kyung Hee University, Republic of Korea

<sup>\*</sup>Equal contribution.

Accepted as a conference paper at **ICLR 2027** ·
[Paper (arXiv)](https://arxiv.org/abs/2612.30178) ·
[Project page](https://jooyoungleeetri.github.io/FLaRE/) ·
[OpenReview](https://openreview.net/forum?id=lDD8AxQODB)

This is the official repository for that paper.

---

## 🚧 Code and weights are coming soon

This repository is a placeholder. The implementation, training and evaluation
code, the field construction, the real-bitstream coding pipeline, the training
configurations, and the released checkpoints will be published here shortly.

Watch or star the repository to be notified when it lands.

## About

FLaRE is a one-step generative image codec whose bitstream carries
source-specific information exactly where an externally supplied **excess
fidelity-need field** asks for it, while the rest of the image keeps the realism
floor of the underlying codec. The field gates and scales a dedicated message
group of the latent; the decoder is a single fixed one-step generator, and no
map or mask is transmitted.

## Citation

```bibtex
@inproceedings{flare2027,
  title     = {Fidelity Where You Look, Realism Everywhere: Attention-Guided Additive
               Fidelity Allocation for Generative Image Compression},
  author    = {Lee, Jooyoung and Kim, Yeongwoong and Kim, Hui Yong and
               Bae, Seong-Jun and Kang, Jungwon},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2027},
  eprint    = {2612.30178},
  archivePrefix = {arXiv},
  url       = {https://openreview.net/forum?id=lDD8AxQODB}
}
```
