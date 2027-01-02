# Notebook EXP-1e8212afe3: CANDIDATE

## What was investigated
Independent checks of candidate EXP-b7323a776f.

Execution time: 69 s. Random seed: 20150914.

## Hypotheses tested
None linked.

## What was observed
Nothing recorded.

## What was learned
Nothing recorded.

## What was surprising
Nothing recorded.

## What did not work
- validation check failed: injection recovery at the candidate's strength (>= 50%)

## What remains uncertain
- candidate is not validated

## Next
Nothing recorded.

## Full record

# Experiment EXP-1e8212afe3

**State:** CANDIDATE  
**Conclusion:** Interesting but unvalidated observation

## Experiment information

- Programme: validation
- Started: 2027-01-02T09:24:01+00:00
- Finished: 2027-01-02T09:25:10+00:00
- Dataset DS-a98ddc60b8 GW151226 L1: `108239444b4f_L-L1_LOSC_4_V2-1135136334-32.hdf5`, SHA-256 `108239444b4f603bd20fa6c46424f5ceb317d1e45762441ba915b139d7008d60`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:23+00:00
- Dataset DS-cc3db06f6a GW151226 H1: `e0bffde7299c_H-H1_LOSC_4_V2-1135136334-32.hdf5`, SHA-256 `e0bffde7299ca064521cc9bd155a6f11565a7937e9308b743da1d62b4d8b345e`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-02T09:20:23+00:00

## Methodology

Independent checks of candidate EXP-b7323a776f.

Configuration:

```json
{
  "parent": "EXP-b7323a776f",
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
  "parent": "EXP-b7323a776f",
  "checks": {
    "data quality flags": true,
    "no hardware injection": true,
    "unmodelled excess power agrees": true,
    "robust to PSD segment length": true,
    "injection recovery at the candidate's strength (>= 50%)": false,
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
      "statistic": 20.53605189100101,
      "time": 16.640625,
      "slides": 254,
      "louder_slides": 8,
      "false_alarm_probability": 0.03529411764705882
    },
    "robust to PSD segment length": {
      "statistic": 7.025684578665796,
      "time_h": 16.649658203125,
      "time_l": 16.64794921875,
      "snr_h": 4.655245158514592,
      "snr_l": 5.262027775775118,
      "chisq_h": 3.0533316008503526,
      "chisq_l": 2.7897571701532122,
      "m1": 12.31707327508204,
      "m2": 7.3902439650492235,
      "slides": 239,
      "louder_slides": 0,
      "background_seconds": 5736.0,
      "false_alarm_probability": 0.004166666666666667,
      "merger_time": 16.649658203125,
      "background_max": 6.220003604888916,
      "detectors": "H1,L1",
      "chi": null
    },
    "injection recovery at the candidate's strength (>= 50%)": {
      "simulated_signals": true,
      "injected_network_snr": 7.203275703821483,
      "threshold": 7.621179580688477,
      "found": 6,
      "n": 20,
      "efficiency": 0.3,
      "efficiency_95_ci": [
        0.1189315904057277,
        0.5427891822762891
      ],
      "trials": [
        {
          "time": 10.183430612171536,
          "total_mass": 65.0338665166905,
          "recovered_statistic": 6.588519767828735,
          "found": false
        },
        {
          "time": 22.009072645047638,
          "total_mass": 33.402108882895455,
          "recovered_statistic": 7.793320172917486,
          "found": true
        },
        {
          "time": 7.330604884542813,
          "total_mass": 49.69928722991105,
          "recovered_statistic": 7.228137622438557,
          "found": false
        },
        {
          "time": 10.38371875820986,
          "total_mass": 62.19005018182956,
          "recovered_statistic": 7.4203753200516624,
          "found": false
        },
        {
          "time": 19.931917450452257,
          "total_mass": 45.82211052818856,
          "recovered_statistic": 5.9789842823454435,
          "found": false
        },
        {
          "time": 26.003502004919397,
          "total_mass": 79.26244329353452,
          "recovered_statistic": 6.1203530336425755,
          "found": false
        },
        {
          "time": 7.854848580125541,
          "total_mass": 61.12833226969416,
          "recovered_statistic": 7.757454150864372,
          "found": true
        },
        {
          "time": 13.44400506939369,
          "total_mass": 43.27100627873982,
          "recovered_statistic": 6.4067377677756445,
          "found": false
        },
        {
          "time": 11.569897694449612,
          "total_mass": 32.832333836040064,
          "recovered_statistic": 5.797849685955016,
          "found": false
        },
        {
          "time": 20.570791994534744,
          "total_mass": 84.20667751500599,
          "recovered_statistic": 6.917022876541263,
          "found": false
        },
        {
          "time": 22.629891077078565,
          "total_mass": 41.35487766708793,
          "recovered_statistic": 8.984694302240127,
          "found": true
        },
        {
          "time": 23.5698350799325,
          "total_mass": 62.836979896962745,
          "recovered_statistic": 8.362250097701624,
          "found": true
        },
        {
          "time": 22.43152289264185,
          "total_mass": 47.83119907883633,
          "recovered_statistic": 8.112177032089608,
          "found": true
        },
        {
          "time": 12.769493197939003,
          "total_mass": 62.06778031446282,
          "recovered_statistic": 7.400221861356125,
          "found": false
        },
        {
          "time": 9.329474917581845,
          "total_mass": 45.423656056015254,
          "recovered_statistic": 8.951041522829582,
          "found": true
        },
        {
          "time": 18.854248592582117,
          "total_mass": 47.986415122379455,
          "recovered_statistic": 6.3297403761645334,
          "found": false
        },
        {
          "time": 25.307046771583234,
          "total_mass": 65.31872376513874,
          "recovered_statistic": 6.512830577306495,
          "found": false
        },
        {
          "time": 26.87160864456313,
          "total_mass": 45.21755393124877,
          "recovered_statistic": 6.9673911024595805,
          "found": false
        },
        {
          "time": 22.92024092352161,
          "total_mass": 50.58201055026157,
          "recovered_statistic": 6.050143032922075,
          "found": false
        },
        {
          "time": 14.158015164856822,
          "total_mass": 58.276544716854445,
          "recovered_statistic": 7.334544110833649,
          "found": false
        }
      ]
    },
    "simulated-noise false alarms (at most 1)": {
      "simulated": true,
      "trials": 6,
      "false_alarms": 0,
      "statistics": [
        6.496416208912564,
        6.292325260717167,
        6.563287576499099,
        6.277267142357938,
        6.287306705498622,
        6.254454139486799
      ]
    },
    "Benjamini-Hochberg across analysed segments (q=0.05)": {
      "segments_tested": 4,
      "p": 0.0125
    }
  },
  "known_event": {
    "name": "GW151226",
    "gps": 1135136350.6,
    "source": "GWOSC API v2 event-versions, release GWTC-1-confident (CC BY 4.0), retrieved 2027-01-01"
  },
  "reference_search": "matches GW151226"
}
```

## Validation

- PASS: data quality flags
- PASS: no hardware injection
- PASS: unmodelled excess power agrees
- PASS: robust to PSD segment length
- FAIL: injection recovery at the candidate's strength (>= 50%)
- PASS: simulated-noise false alarms (at most 1)
- PASS: Benjamini-Hochberg across analysed segments (q=0.05)

## Remaining uncertainties

All checks reuse the same two detectors and whitening. Excess power is template-free but not an independent observation. Noise controls are simulated Gaussian noise and do not contain glitches.

