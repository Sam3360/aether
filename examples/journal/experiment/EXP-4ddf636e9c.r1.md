# Notebook EXP-4ddf636e9c: CANDIDATE

## What was investigated
Independent checks of candidate EXP-6dfd3a8aeb.

## Hypotheses tested
None linked.

## What was observed
Nothing recorded.

## What was learned
Nothing recorded.

## What was surprising
Nothing recorded.

## What did not work
- validation check failed: unmodelled excess power agrees

## What remains uncertain
- candidate is not validated

## Next
Nothing recorded.

## Full record

# Experiment EXP-4ddf636e9c

**State:** CANDIDATE  
**Conclusion:** Interesting but unvalidated observation

## Experiment information

- Programme: validation
- Started: 2027-01-01T11:13:51+00:00
- Finished: 2027-01-01T11:14:48+00:00
- Dataset DS-2f204236bf GW151012 L1: `bcb93eb4c4e4_L-L1_LOSC_4_V2-1128678884-32.hdf5`, SHA-256 `bcb93eb4c4e4313621f89427e02a4de12e3fa776d22b69b8c6bfedeba2aa742e`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-01T11:12:10+00:00
- Dataset DS-b6f5919792 GW151012 H1: `b93d6352ec73_H-H1_LOSC_4_V2-1128678884-32.hdf5`, SHA-256 `b93d6352ec7372eea8bce801398d72c7b6d71a6dd3dc1aba1d5e41dab671fdd7`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-01T11:12:10+00:00

## Methodology

Independent checks of candidate EXP-6dfd3a8aeb.

Configuration:

```json
{
  "parent": "EXP-6dfd3a8aeb",
  "alpha": 0.02,
  "injections": 20,
  "noise_trials": 6,
  "seed": 20150914
}
```

Environment:

```json
{
  "aether": "0.2.0",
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
  "parent": "EXP-6dfd3a8aeb",
  "checks": {
    "data quality flags": true,
    "no hardware injection": true,
    "unmodelled excess power agrees": false,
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
      "statistic": 12.541116412302296,
      "time": 16.40625,
      "slides": 254,
      "louder_slides": 174,
      "false_alarm_probability": 0.6862745098039216
    },
    "robust to PSD segment length": {
      "statistic": 8.940364650706107,
      "time_h": 16.443603515625,
      "time_l": 16.4443359375,
      "snr_h": 6.114090810209571,
      "snr_l": 6.522883844750433,
      "chisq_h": 0.6815414980285673,
      "chisq_l": 0.7535243638318674,
      "m1": 26.58467388652256,
      "m2": 15.950804331913535,
      "slides": 239,
      "louder_slides": 0,
      "background_seconds": 5736.0,
      "false_alarm_probability": 0.004166666666666667,
      "merger_time": 16.443603515625,
      "background_max": 6.344377164105249,
      "detectors": "H1,L1"
    },
    "injection recovery at the candidate's strength (>= 50%)": {
      "simulated_signals": true,
      "injected_network_snr": 9.470768698790014,
      "threshold": 7.10295928739861,
      "found": 20,
      "n": 20,
      "efficiency": 1.0,
      "trials": [
        {
          "time": 10.183430612171536,
          "total_mass": 65.0338665166905,
          "recovered_statistic": 8.611691354031773,
          "found": true
        },
        {
          "time": 22.009072645047638,
          "total_mass": 33.402108882895455,
          "recovered_statistic": 10.373434950226484,
          "found": true
        },
        {
          "time": 7.330604884542813,
          "total_mass": 49.69928722991105,
          "recovered_statistic": 9.575171676174286,
          "found": true
        },
        {
          "time": 10.38371875820986,
          "total_mass": 62.19005018182956,
          "recovered_statistic": 8.99182239153219,
          "found": true
        },
        {
          "time": 19.931917450452257,
          "total_mass": 45.82211052818856,
          "recovered_statistic": 8.917304438600482,
          "found": true
        },
        {
          "time": 26.003502004919397,
          "total_mass": 79.26244329353452,
          "recovered_statistic": 9.296539823927997,
          "found": true
        },
        {
          "time": 7.854848580125541,
          "total_mass": 61.12833226969416,
          "recovered_statistic": 8.889232565476114,
          "found": true
        },
        {
          "time": 13.44400506939369,
          "total_mass": 43.27100627873982,
          "recovered_statistic": 8.960587200368128,
          "found": true
        },
        {
          "time": 11.569897694449612,
          "total_mass": 32.832333836040064,
          "recovered_statistic": 10.092404017400439,
          "found": true
        },
        {
          "time": 20.570791994534744,
          "total_mass": 84.20667751500599,
          "recovered_statistic": 7.700327615630581,
          "found": true
        },
        {
          "time": 22.629891077078565,
          "total_mass": 41.35487766708793,
          "recovered_statistic": 7.6985611052117635,
          "found": true
        },
        {
          "time": 23.5698350799325,
          "total_mass": 62.836979896962745,
          "recovered_statistic": 9.917267256185108,
          "found": true
        },
        {
          "time": 22.43152289264185,
          "total_mass": 47.83119907883633,
          "recovered_statistic": 9.023134751334837,
          "found": true
        },
        {
          "time": 12.769493197939003,
          "total_mass": 62.06778031446282,
          "recovered_statistic": 7.951103442442581,
          "found": true
        },
        {
          "time": 9.329474917581845,
          "total_mass": 45.423656056015254,
          "recovered_statistic": 10.380595255927087,
          "found": true
        },
        {
          "time": 18.854248592582117,
          "total_mass": 47.986415122379455,
          "recovered_statistic": 9.055480792400749,
          "found": true
        },
        {
          "time": 25.307046771583234,
          "total_mass": 65.31872376513874,
          "recovered_statistic": 8.648399464755416,
          "found": true
        },
        {
          "time": 26.87160864456313,
          "total_mass": 45.21755393124877,
          "recovered_statistic": 9.566735719729973,
          "found": true
        },
        {
          "time": 22.92024092352161,
          "total_mass": 50.58201055026157,
          "recovered_statistic": 9.774352830032813,
          "found": true
        },
        {
          "time": 14.158015164856822,
          "total_mass": 58.276544716854445,
          "recovered_statistic": 8.162296154679394,
          "found": true
        }
      ]
    },
    "simulated-noise false alarms (at most 1)": {
      "simulated": true,
      "trials": 6,
      "false_alarms": 0,
      "statistics": [
        6.311181122305664,
        6.134139114835992,
        6.502211602290503,
        6.7591241104953115,
        6.330296146804487,
        6.176045668800528
      ]
    },
    "Benjamini-Hochberg across analysed segments (q=0.05)": {
      "segments_tested": 4,
      "p": 0.004166666666666667
    }
  },
  "known_event": {
    "name": "GW151012",
    "gps": 1128678900.4,
    "source": "GWOSC API v2 event-versions, release GWTC-1-confident (CC BY 4.0), transcribed 2027-01-01"
  },
  "reference_search": "matches GW151012"
}
```

## Validation

- PASS: data quality flags
- PASS: no hardware injection
- FAIL: unmodelled excess power agrees
- PASS: robust to PSD segment length
- PASS: injection recovery at the candidate's strength (>= 50%)
- PASS: simulated-noise false alarms (at most 1)
- PASS: Benjamini-Hochberg across analysed segments (q=0.05)

## Remaining uncertainties

All checks reuse the same two detectors and whitening. Excess power is template-free but not an independent observation. Noise controls are simulated Gaussian noise and do not contain glitches.

