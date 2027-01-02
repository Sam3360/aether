# Notebook EXP-50aee6a3be: VALIDATED_CANDIDATE

## What was investigated
Independent checks of candidate EXP-c432f26b57.

Execution time: 93 s. Random seed: 20150914.

## Hypotheses tested
None linked.

## What was observed
Nothing recorded.

## What was learned
Nothing recorded.

## What was surprising
Nothing recorded.

## What did not work
Nothing recorded.

## What remains uncertain
Nothing recorded.

## Next
Nothing recorded.

## Full record

# Experiment EXP-50aee6a3be

**State:** VALIDATED_CANDIDATE  
**Conclusion:** Known behaviour reproduced

## Experiment information

- Programme: validation
- Started: 2027-01-02T09:21:09+00:00
- Finished: 2027-01-02T09:22:42+00:00
- Dataset DS-1784645fa1 GW150914 L1: `3fccf5c091b3_L-L1_LOSC_4_V2-1126259446-32.hdf5`, SHA-256 `3fccf5c091b3542ff348e36da217afa3220ced2137a53a2838f5a3d41d622e72`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:23+00:00
- Dataset DS-e0933e7f9f GW150914 H1: `fa170ebc5776_H-H1_LOSC_4_V2-1126259446-32.hdf5`, SHA-256 `fa170ebc577652bfeb5c4b9d2a2d713eef8a4b2996b198b749692446fa7a163c`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:22+00:00

## Methodology

Independent checks of candidate EXP-c432f26b57.

Configuration:

```json
{
  "parent": "EXP-c432f26b57",
  "alpha": 0.02,
  "injections": 20,
  "noise_trials": 6,
  "seed": 20150914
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

Assumptions and limitations: All checks reuse the same two detectors and whitening. Excess power is template-free but not an independent observation. Noise controls are simulated Gaussian noise and do not contain glitches.

## Results

```json
{
  "parent": "EXP-c432f26b57",
  "checks": {
    "data quality flags": true,
    "no hardware injection": true,
    "unmodelled excess power agrees": true,
    "robust to PSD segment length": true,
    "injection recovery at the candidate's strength (>= 50%)": true,
    "simulated-noise false alarms (at most 1)": true,
    "Benjamini-Hochberg across analysed segments (q=0.05)": true
  },
  "details": {
    "data quality flags": {
      "H1": true,
      "L1": true
    },
    "no hardware injection": {
      "H1": false,
      "L1": false
    },
    "unmodelled excess power agrees": {
      "statistic": 228.9119188642336,
      "time": 16.359375,
      "slides": 254,
      "louder_slides": 0,
      "false_alarm_probability": 0.00392156862745098
    },
    "robust to PSD segment length": {
      "statistic": 21.49373431919991,
      "time_h": 16.42626953125,
      "time_l": 16.419189453125,
      "snr_h": 19.16378326266413,
      "snr_l": 13.954231367903136,
      "chisq_h": 1.2046725457788472,
      "chisq_l": 0.2790557484842837,
      "m1": 35.51980167927401,
      "m2": 35.51980167927401,
      "slides": 239,
      "louder_slides": 0,
      "background_seconds": 5736.0,
      "false_alarm_probability": 0.004166666666666667,
      "merger_time": 16.42626953125,
      "background_max": 5.946805477142334,
      "detectors": "H1,L1",
      "chi": null
    },
    "injection recovery at the candidate's strength (>= 50%)": {
      "simulated_signals": true,
      "injected_network_snr": 21.046522970711145,
      "threshold": 7.120636463165283,
      "found": 20,
      "n": 20,
      "efficiency": 1.0,
      "efficiency_95_ci": [
        0.8315665290169147,
        1.0
      ],
      "trials": [
        {
          "time": 10.183430612171536,
          "total_mass": 65.0338665166905,
          "recovered_statistic": 20.202418910648138,
          "found": true
        },
        {
          "time": 22.009072645047638,
          "total_mass": 33.402108882895455,
          "recovered_statistic": 17.05185567351898,
          "found": true
        },
        {
          "time": 7.330604884542813,
          "total_mass": 49.69928722991105,
          "recovered_statistic": 20.003868974939454,
          "found": true
        },
        {
          "time": 10.38371875820986,
          "total_mass": 62.19005018182956,
          "recovered_statistic": 17.02131091695604,
          "found": true
        },
        {
          "time": 19.931917450452257,
          "total_mass": 45.82211052818856,
          "recovered_statistic": 18.746305578238847,
          "found": true
        },
        {
          "time": 26.003502004919397,
          "total_mass": 79.26244329353452,
          "recovered_statistic": 19.060327332867327,
          "found": true
        },
        {
          "time": 7.854848580125541,
          "total_mass": 61.12833226969416,
          "recovered_statistic": 17.96838573955295,
          "found": true
        },
        {
          "time": 13.44400506939369,
          "total_mass": 43.27100627873982,
          "recovered_statistic": 19.890974498971058,
          "found": true
        },
        {
          "time": 11.569897694449612,
          "total_mass": 32.832333836040064,
          "recovered_statistic": 18.285815392178968,
          "found": true
        },
        {
          "time": 20.570791994534744,
          "total_mass": 84.20667751500599,
          "recovered_statistic": 19.629992711567265,
          "found": true
        },
        {
          "time": 22.629891077078565,
          "total_mass": 41.35487766708793,
          "recovered_statistic": 17.56043999497047,
          "found": true
        },
        {
          "time": 23.5698350799325,
          "total_mass": 62.836979896962745,
          "recovered_statistic": 19.6547182696585,
          "found": true
        },
        {
          "time": 22.43152289264185,
          "total_mass": 47.83119907883633,
          "recovered_statistic": 20.449719272562334,
          "found": true
        },
        {
          "time": 12.769493197939003,
          "total_mass": 62.06778031446282,
          "recovered_statistic": 20.85949376088168,
          "found": true
        },
        {
          "time": 9.329474917581845,
          "total_mass": 45.423656056015254,
          "recovered_statistic": 16.549928651313433,
          "found": true
        },
        {
          "time": 18.854248592582117,
          "total_mass": 47.986415122379455,
          "recovered_statistic": 17.422103078930697,
          "found": true
        },
        {
          "time": 25.307046771583234,
          "total_mass": 65.31872376513874,
          "recovered_statistic": 21.157079402599567,
          "found": true
        },
        {
          "time": 26.87160864456313,
          "total_mass": 45.21755393124877,
          "recovered_statistic": 18.832499401099355,
          "found": true
        },
        {
          "time": 22.92024092352161,
          "total_mass": 50.58201055026157,
          "recovered_statistic": 18.292036307804,
          "found": true
        },
        {
          "time": 14.158015164856822,
          "total_mass": 58.276544716854445,
          "recovered_statistic": 18.537927863996824,
          "found": true
        }
      ]
    },
    "simulated-noise false alarms (at most 1)": {
      "simulated": true,
      "trials": 6,
      "false_alarms": 0,
      "statistics": [
        6.587527001346582,
        6.261015131884703,
        6.469729940338276,
        6.349187031070934,
        6.329051018007265,
        6.225591222681268
      ]
    },
    "Benjamini-Hochberg across analysed segments (q=0.05)": {
      "segments_tested": 4,
      "p": 0.004166666666666667
    }
  },
  "known_event": {
    "name": "GW150914",
    "gps": 1126259462.4,
    "source": "GWOSC API v2 event-versions, release GWTC-1-confident (CC BY 4.0), retrieved 2027-01-01"
  },
  "reference_search": "matches GW150914"
}
```

## Validation

- PASS: data quality flags
- PASS: no hardware injection
- PASS: unmodelled excess power agrees
- PASS: robust to PSD segment length
- PASS: injection recovery at the candidate's strength (>= 50%)
- PASS: simulated-noise false alarms (at most 1)
- PASS: Benjamini-Hochberg across analysed segments (q=0.05)

## Remaining uncertainties

All checks reuse the same two detectors and whitening. Excess power is template-free but not an independent observation. Noise controls are simulated Gaussian noise and do not contain glitches.

