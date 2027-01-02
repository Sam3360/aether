# Notebook EXP-76d74bd3ef: VALIDATED_CANDIDATE

## What was investigated
Independent checks of candidate EXP-a27c5bb732.

Execution time: 73 s. Random seed: 20150914.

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

# Experiment EXP-76d74bd3ef

**State:** VALIDATED_CANDIDATE  
**Conclusion:** Known behaviour reproduced

## Experiment information

- Programme: validation
- Started: 2027-01-02T09:25:18+00:00
- Finished: 2027-01-02T09:26:31+00:00
- Dataset DS-78d3dff287 GW170104 L1: `d95a2a301599_L-L1_LOSC_4_V1-1167559920-32.hdf5`, SHA-256 `d95a2a3015992ebd0a910d8506c77c54ef4faae480690e46b70f497d17a38aef`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:23+00:00
- Dataset DS-b07c44f959 GW170104 H1: `b5feaf4bfe8e_H-H1_LOSC_4_V1-1167559920-32.hdf5`, SHA-256 `b5feaf4bfe8efd3452e299866d53aa58225da0580e2b7ef282a7de1e33854255`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:22+00:00

## Methodology

Independent checks of candidate EXP-a27c5bb732.

Configuration:

```json
{
  "parent": "EXP-a27c5bb732",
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
  "parent": "EXP-a27c5bb732",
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
      "statistic": 41.043339957996174,
      "time": 16.5625,
      "slides": 254,
      "louder_slides": 0,
      "false_alarm_probability": 0.00392156862745098
    },
    "robust to PSD segment length": {
      "statistic": 11.413872086494397,
      "time_h": 16.595458984375,
      "time_l": 16.598388671875,
      "snr_h": 7.578422022257683,
      "snr_l": 9.482760040996098,
      "chisq_h": 0.9517930869685622,
      "chisq_l": 1.136750992541742,
      "m1": 37.422328714795235,
      "m2": 22.45339722887714,
      "slides": 239,
      "louder_slides": 0,
      "background_seconds": 5736.0,
      "false_alarm_probability": 0.004166666666666667,
      "merger_time": 16.595458984375,
      "background_max": 6.194924831390381,
      "detectors": "H1,L1",
      "chi": null
    },
    "injection recovery at the candidate's strength (>= 50%)": {
      "simulated_signals": true,
      "injected_network_snr": 12.131602095060083,
      "threshold": 7.2701568603515625,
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
          "recovered_statistic": 10.275527474577393,
          "found": true
        },
        {
          "time": 22.009072645047638,
          "total_mass": 33.402108882895455,
          "recovered_statistic": 10.302976467265191,
          "found": true
        },
        {
          "time": 7.330604884542813,
          "total_mass": 49.69928722991105,
          "recovered_statistic": 12.852899787071506,
          "found": true
        },
        {
          "time": 10.38371875820986,
          "total_mass": 62.19005018182956,
          "recovered_statistic": 10.764585060259472,
          "found": true
        },
        {
          "time": 19.931917450452257,
          "total_mass": 45.82211052818856,
          "recovered_statistic": 11.30325111315389,
          "found": true
        },
        {
          "time": 26.003502004919397,
          "total_mass": 79.26244329353452,
          "recovered_statistic": 13.630477133830748,
          "found": true
        },
        {
          "time": 7.854848580125541,
          "total_mass": 61.12833226969416,
          "recovered_statistic": 13.126213103825135,
          "found": true
        },
        {
          "time": 13.44400506939369,
          "total_mass": 43.27100627873982,
          "recovered_statistic": 11.185544693923749,
          "found": true
        },
        {
          "time": 11.569897694449612,
          "total_mass": 32.832333836040064,
          "recovered_statistic": 10.658160702917487,
          "found": true
        },
        {
          "time": 20.570791994534744,
          "total_mass": 84.20667751500599,
          "recovered_statistic": 12.182974049501158,
          "found": true
        },
        {
          "time": 22.629891077078565,
          "total_mass": 41.35487766708793,
          "recovered_statistic": 10.481553426623725,
          "found": true
        },
        {
          "time": 23.5698350799325,
          "total_mass": 62.836979896962745,
          "recovered_statistic": 9.867845891110141,
          "found": true
        },
        {
          "time": 22.43152289264185,
          "total_mass": 47.83119907883633,
          "recovered_statistic": 10.733005211389543,
          "found": true
        },
        {
          "time": 12.769493197939003,
          "total_mass": 62.06778031446282,
          "recovered_statistic": 9.436975248174337,
          "found": true
        },
        {
          "time": 9.329474917581845,
          "total_mass": 45.423656056015254,
          "recovered_statistic": 11.502512918926362,
          "found": true
        },
        {
          "time": 18.854248592582117,
          "total_mass": 47.986415122379455,
          "recovered_statistic": 11.03077581292804,
          "found": true
        },
        {
          "time": 25.307046771583234,
          "total_mass": 65.31872376513874,
          "recovered_statistic": 12.85224654131245,
          "found": true
        },
        {
          "time": 26.87160864456313,
          "total_mass": 45.21755393124877,
          "recovered_statistic": 11.389180412700656,
          "found": true
        },
        {
          "time": 22.92024092352161,
          "total_mass": 50.58201055026157,
          "recovered_statistic": 11.526950279577694,
          "found": true
        },
        {
          "time": 14.158015164856822,
          "total_mass": 58.276544716854445,
          "recovered_statistic": 9.59994621669417,
          "found": true
        }
      ]
    },
    "simulated-noise false alarms (at most 1)": {
      "simulated": true,
      "trials": 6,
      "false_alarms": 0,
      "statistics": [
        6.456391634232956,
        6.036760037094533,
        6.427514783007078,
        6.333186187890581,
        6.1921074160035126,
        6.2241942594324495
      ]
    },
    "Benjamini-Hochberg across analysed segments (q=0.05)": {
      "segments_tested": 4,
      "p": 0.004166666666666667
    }
  },
  "known_event": {
    "name": "GW170104",
    "gps": 1167559936.6,
    "source": "GWOSC API v2 event-versions, release GWTC-1-confident (CC BY 4.0), retrieved 2027-01-01"
  },
  "reference_search": "matches GW170104"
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

