# Notebook EXP-0ba81508ca: SUCCESS

## What was investigated
Band sensitivity of the candidate in EXP-b7323a776f.

Execution time: 0 s. Random seed: none (deterministic).

## Hypotheses tested
None linked.

## What was observed
- band [30, 1024]: statistic 7.20
- band [20, 1024]: statistic 6.51
- band [40, 1024]: statistic 7.41
- band [30, 512]: statistic 7.03

## What was learned
- the statistic is stable under band changes

## What was surprising
Nothing recorded.

## What did not work
Nothing recorded.

## What remains uncertain
Nothing recorded.

## Next
Nothing recorded.

## Full record

# Experiment EXP-0ba81508ca

**State:** SUCCESS  
**Conclusion:** No significant anomaly identified

## Experiment information

- Programme: sensitivity
- Started: 2027-01-02T09:27:33+00:00
- Finished: 2027-01-02T09:27:33+00:00
- Dataset DS-a98ddc60b8 GW151226 L1: `108239444b4f_L-L1_LOSC_4_V2-1135136334-32.hdf5`, SHA-256 `108239444b4f603bd20fa6c46424f5ceb317d1e45762441ba915b139d7008d60`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:23+00:00
- Dataset DS-cc3db06f6a GW151226 H1: `e0bffde7299c_H-H1_LOSC_4_V2-1135136334-32.hdf5`, SHA-256 `e0bffde7299ca064521cc9bd155a6f11565a7937e9308b743da1d62b4d8b345e`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:23+00:00

## Methodology

Band sensitivity of the candidate in EXP-b7323a776f.

Configuration:

```json
{
  "parent": "EXP-b7323a776f",
  "event": "GW151226",
  "bands_hz": [
    [
      30,
      1024
    ],
    [
      20,
      1024
    ],
    [
      40,
      1024
    ],
    [
      30,
      512
    ]
  ],
  "criterion": "robust if every statistic is within 15% of the 30-1024 Hz value"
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

Assumptions and limitations: Same data and template; only the frequency band changes.

## Results

```json
{
  "bands": [
    {
      "band_hz": [
        30,
        1024
      ],
      "statistic": 7.203275703821483,
      "fap": 0.004166666666666667
    },
    {
      "band_hz": [
        20,
        1024
      ],
      "statistic": 6.512564855493473,
      "fap": 0.0125
    },
    {
      "band_hz": [
        40,
        1024
      ],
      "statistic": 7.41251888489367,
      "fap": 0.004166666666666667
    },
    {
      "band_hz": [
        30,
        512
      ],
      "statistic": 7.0336202879925285,
      "fap": 0.004166666666666667
    }
  ],
  "robust": true,
  "note": "robustness to band choice is not evidence of origin"
}
```

## Validation

No validation was run within this experiment.

## Remaining uncertainties

Same data and template; only the frequency band changes.

