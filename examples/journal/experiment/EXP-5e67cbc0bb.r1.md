# Notebook EXP-5e67cbc0bb: SUCCESS

## What was investigated
Band sensitivity of the candidate in EXP-63389ee819.

Execution time: 1 s. Random seed: none (deterministic).

## Hypotheses tested
None linked.

## What was observed
- band [30, 1024]: statistic 9.47
- band [20, 1024]: statistic 9.55
- band [40, 1024]: statistic 9.39
- band [30, 512]: statistic 9.46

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

# Experiment EXP-5e67cbc0bb

**State:** SUCCESS  
**Conclusion:** No significant anomaly identified

## Experiment information

- Programme: sensitivity
- Started: 2027-01-02T09:27:29+00:00
- Finished: 2027-01-02T09:27:30+00:00
- Dataset DS-295248b97f GW151012 H1: `b93d6352ec73_H-H1_LOSC_4_V2-1128678884-32.hdf5`, SHA-256 `b93d6352ec7372eea8bce801398d72c7b6d71a6dd3dc1aba1d5e41dab671fdd7`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:23+00:00
- Dataset DS-9672290b03 GW151012 L1: `bcb93eb4c4e4_L-L1_LOSC_4_V2-1128678884-32.hdf5`, SHA-256 `bcb93eb4c4e4313621f89427e02a4de12e3fa776d22b69b8c6bfedeba2aa742e`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:23+00:00

## Methodology

Band sensitivity of the candidate in EXP-63389ee819.

Configuration:

```json
{
  "parent": "EXP-63389ee819",
  "event": "GW151012",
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
      "statistic": 9.470768698790014,
      "fap": 0.004166666666666667
    },
    {
      "band_hz": [
        20,
        1024
      ],
      "statistic": 9.551681407422421,
      "fap": 0.004166666666666667
    },
    {
      "band_hz": [
        40,
        1024
      ],
      "statistic": 9.394895951706227,
      "fap": 0.004166666666666667
    },
    {
      "band_hz": [
        30,
        512
      ],
      "statistic": 9.460995802937688,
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

