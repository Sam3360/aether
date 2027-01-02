# Notebook EXP-3b49d850df: SUCCESS

## What was investigated
Diagnose the failed reproduction in EXP-b7323a776f.

Execution time: 8 s. Random seed: none (deterministic).

## Hypotheses tested
- HYP-ca91b095f4: refined-bank statistic 7.47

## What was observed
- refined bank statistic 7.47 (before 7.20, published 13.1)

## What was learned
Nothing recorded.

## What was surprising
Nothing recorded.

## What did not work
- a finer non-spinning bank does not close the gap; the waveform model is a plausible cause, untested

## What remains uncertain
Nothing recorded.

## Next
Nothing recorded.

## Full record

# Experiment EXP-3b49d850df

**State:** SUCCESS  
**Conclusion:** Hypothesis rejected

## Experiment information

- Programme: followup
- Started: 2027-01-02T09:27:00+00:00
- Finished: 2027-01-02T09:27:08+00:00
- Dataset DS-a98ddc60b8 GW151226 L1: `108239444b4f_L-L1_LOSC_4_V2-1135136334-32.hdf5`, SHA-256 `108239444b4f603bd20fa6c46424f5ceb317d1e45762441ba915b139d7008d60`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:23+00:00
- Dataset DS-cc3db06f6a GW151226 H1: `e0bffde7299c_H-H1_LOSC_4_V2-1135136334-32.hdf5`, SHA-256 `e0bffde7299ca064521cc9bd155a6f11565a7937e9308b743da1d62b4d8b345e`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:23+00:00

## Methodology

Diagnose the failed reproduction in EXP-b7323a776f.

Configuration:

```json
{
  "parent": "EXP-b7323a776f",
  "event": "GW151226",
  "mass_range": [
    11.824390344078758,
    35.47317103223627
  ],
  "n_masses": 30,
  "mass_ratios": [
    1,
    0.8,
    0.6,
    0.45,
    0.35,
    0.25
  ],
  "sha256": [
    "e0bffde7299ca064521cc9bd155a6f11565a7937e9308b743da1d62b4d8b345e",
    "108239444b4f603bd20fa6c46424f5ceb317d1e45762441ba915b139d7008d60"
  ]
}
```

Environment:

```json
{
  "aether": "0.3.0",
  "python": "3.12.3",
  "os": "Linux-6.18.44-fc-v5796-x86_64-with-glibc2.39",
  "packages": {
    "numpy": "2.6.0",
    "scipy": "1.18.1",
    "sympy": "1.14.0",
    "h5py": "3.16.0"
  }
}
```

Assumptions and limitations: Diagnostic run made after seeing the first result; it does not replace the failed reproduction.

## Results

```json
{
  "refined": {
    "statistic": 7.474205035279314,
    "before": 7.203275703821483,
    "published": 13.1,
    "supported": false,
    "templates": 180,
    "fap": 0.008333333333333333
  },
  "note": "the original failed reproduction stands; this is a separate diagnostic"
}
```

## Validation

No validation was run within this experiment.

## Remaining uncertainties

Diagnostic run made after seeing the first result; it does not replace the failed reproduction.

