# FLaRE

**Fidelity Where You Look, Realism Everywhere: Attention-Guided Additive Fidelity Allocation for Generative Image Compression**

Jooyoung Lee<sup>1\*</sup>, Yeongwoong Kim<sup>2\*</sup>, Hui Yong Kim<sup>2</sup>, Seong-Jun Bae<sup>1</sup>, Jungwon Kang<sup>1</sup>

<sup>1</sup>Electronics and Telecommunications Research Institute, Republic of Korea
<sup>2</sup>Kyung Hee University, Republic of Korea

<sup>\*</sup>Equal contribution.

Accepted as a conference paper at **ICLR 2027** ·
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

## Licensing (planned)

- Source code: **MIT**.
- Released weights: split in two. The codec itself is MIT; the LoRA adapters for
  the SD-Turbo denoiser and VAE decoder are a derivative work of SD-Turbo and
  carry the **Stability AI Community License**.
- No patent rights are granted. The technology may be covered by patents
  co-owned by ETRI and the University-Industry Cooperation Group of Kyung Hee
  University.

The exact terms, third-party notices and attributions will accompany the code.
