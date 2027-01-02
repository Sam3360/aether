# Scientific methodology and limits (0.3.0)

## Search and validation
Matched filter (non-spinning IMRPhenomA-style bank, 14-100 Msun) with chi-squared veto and time-slide background;
template-free excess power; residual coherence. Candidates are checked for data quality, injections, excess-power
agreement, PSD-length robustness, injection recovery (exact binomial 95% interval), Gaussian noise controls and
Benjamini-Hochberg across segments. Everything uses the same two detectors and 32 s segment, so **nothing here is
validation on independent data**, and time slides cannot give detection significance.

## Aligned-spin model
TaylorF2: 3.5PN non-spinning phase plus the 1.5PN spin-orbit term, equal aligned spins, Newtonian amplitude,
ending at the Schwarzschild ISCO. No merger, ringdown, precession or spin-spin terms. Used only up to 35 Msun.
Match against the SEOBNRv2 reference template for GW151226 (H1 noise weighting, best of a mass/spin grid):
non-spinning IMR 0.847, TaylorF2 non-spinning 0.899, TaylorF2 with spin 0.929. For GW151012 it reaches only 0.795,
against 0.963 for the IMR model.

## GW151226
| Step | Network statistic (published 13.1) |
|---|---|
| Non-spinning bank | 7.20 (failed reproduction, kept on record) |
| Finer non-spinning bank | 7.47 (spacing hypothesis contradicted) |
| Aligned-spin bank | 10.92 (chi 0.4; supports waveform mismatch as most of the deficit) |

Caveats: the event was known, so this is not blind; the model family changed as well as spin; the remaining 17%
is unexplained; recovered chi (0.4) is high against the published 0.18, and mass ratio (1.0 against 0.56) is poorly
constrained. None of this is new physics: GW151226's spin is established (GWTC-1).

## Parameter comparison
Template-grid weights, widened to grid spacing. **Not Bayesian parameter estimation.** Published source-frame
masses are multiplied by (1+z); redshift uncertainty is ignored. Distance and precession are not estimated.

## Autonomy
The planner applies fixed rules to evidence (failed reproduction -> spacing -> spin; failed validation ->
sensitivity; inconclusive residual -> other windows). Experiment types are written by people; it cannot invent new
ones or modify code.

## Open questions
1. How much of the remaining GW151226 gap is spin-model incompleteness versus the short data segment?
2. Would a full spinning inspiral-merger-ringdown model reproduce all four events?
3. Do longer segments change the weak-event validation outcomes?
