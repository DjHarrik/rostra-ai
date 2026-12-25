# 0004: Choose speech providers by testing

**Status:** Proposed, 22 December 2026. Final choice in Phase 6.

**Context.** Vendors all claim the best accuracy. I found no independent comparison on Indian English with technical words.

**Decision.** Hide providers behind adapters. Budget with Deepgram Flux and Google Neural2. Choose after our own test.

## Speech-to-text

| | Deepgram | ElevenLabs Scribe | Azure | Sarvam | Browser |
|---|---|---|---|---|---|
| Price | $0.0048 to $0.0078/min promotional; $0.0077 list for Nova-3 and Flux English | $0.22/hour | $1/hour (Central India) | Not checked | Free |
| Understands end of turn | Flux: yes, [documented](https://developers.deepgram.com/docs/flux/quickstart) | Not checked | Not checked | Not checked | Limited |
| Indian languages | Hindi supported in Flux multilingual | Not checked | Not checked | Speciality | Varies |
| Limits | 150 streams, pay as you go | Not checked | Not checked | Not checked | No guarantee |
| Privacy | Opt out with `mip_opt_out=true` | Not checked | India region exists | Not checked | Vendor decides |
| Latency, Indian English accuracy | **To measure** | **To measure** | **To measure** | **To measure** | **To measure** |

## Text-to-speech

| | Price per 1M characters | Free monthly | Note |
|---|---|---|---|
| Azure Neural | $15 | 0.5M | India region |
| Google Neural2 | $16 | 1M | |
| Google Chirp 3 HD | $30 | 1M | |
| Deepgram Aura-2 | $30 | None listed beyond the credit | Same vendor as speech-to-text |
| ElevenLabs Flash | $40 | 20,000 | Vendor states about 75 ms latency |

"Not checked" means exactly that; we fill these in before choosing.

## The test

- **Ears:** 30 recordings from at least 6 consenting speakers, with technical vocabulary and some noise. Measure word error rate, technical-word error rate, end-of-turn mistakes, and p50 and p95 delay from India.
- **Mouth:** 10 interview sentences. Measure time to first audio; five people rate naturalness without knowing the vendor.
- Reject any provider that will not let us opt out of training on user audio.
- Expected cost: within free allowances. We confirm before running.
