# Notebook EXP-6dfd3a8aeb: CANDIDATE

## What was investigated
Search GW151012 H1/L1 strain for coincident transients and residual structure.

## Hypotheses tested
- HYP-1170f17058: residual p-value 0.135

## What was observed
- network statistic 9.47, time-slide FAP 0.0042
- residual correlation p = 0.135
- published comparison: statistic 9.47 vs 10.0, time offset +0.044 s

## What was learned
- the published event was reproduced within the preregistered tolerances

## What was surprising
Nothing recorded.

## What did not work
Nothing recorded.

## What remains uncertain
- time slides within one 32 s segment cannot establish detection significance
- candidate is not validated

## Next
Nothing recorded.

## Full record

# Experiment EXP-6dfd3a8aeb

**State:** CANDIDATE  
**Conclusion:** Interesting but unvalidated observation

## Experiment information

- Programme: analysis
- Started: 2027-01-01T11:12:22+00:00
- Finished: 2027-01-01T11:12:25+00:00
- Dataset DS-2f204236bf GW151012 L1: `bcb93eb4c4e4_L-L1_LOSC_4_V2-1128678884-32.hdf5`, SHA-256 `bcb93eb4c4e4313621f89427e02a4de12e3fa776d22b69b8c6bfedeba2aa742e`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-01T11:12:10+00:00
- Dataset DS-b6f5919792 GW151012 H1: `b93d6352ec73_H-H1_LOSC_4_V2-1128678884-32.hdf5`, SHA-256 `b93d6352ec7372eea8bce801398d72c7b6d71a6dd3dc1aba1d5e41dab671fdd7`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-01T11:12:10+00:00

## Methodology

Search GW151012 H1/L1 strain for coincident transients and residual structure.

Configuration:

```json
{
  "event": "GW151012",
  "bank": "24 total masses 14-100 Msun x q(1,0.6,0.35)",
  "band_hz": [
    30,
    1024
  ],
  "psd_segment_s": 4,
  "slide_step_s": 0.1,
  "coincidence_window_s": 0.015,
  "alpha": 0.02,
  "sha256": [
    "b93d6352ec7372eea8bce801398d72c7b6d71a6dd3dc1aba1d5e41dab671fdd7",
    "bcb93eb4c4e4313621f89427e02a4de12e3fa776d22b69b8c6bfedeba2aa742e"
  ]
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

Assumptions and limitations: Non-spinning IMRPhenomA-style bank, 14-100 Msun; H1 and L1 only; 32 s segments. Time slides within one segment cannot resolve false-alarm probabilities below about 1/240, so this is screening, not a detection significance. PSD assumed stationary within the segment; calibration uncertainty ignored. A statistically unusual result is not by itself astrophysically meaningful.

## Results

```json
{
  "matched_filter": {
    "statistic": 9.470768698790014,
    "time_h": 16.443603515625,
    "time_l": 16.4443359375,
    "snr_h": 6.7754501585204245,
    "snr_l": 6.617305712704095,
    "chisq_h": 0.4275260274098362,
    "chisq_l": 0.6347915712968131,
    "m1": 26.58467388652256,
    "m2": 15.950804331913535,
    "slides": 239,
    "louder_slides": 0,
    "background_seconds": 5736.0,
    "false_alarm_probability": 0.004166666666666667,
    "merger_time": 16.443603515625,
    "background_max": 7.10295928739861,
    "detectors": "H1,L1"
  },
  "excess_power": {
    "statistic": 12.541116412302296,
    "time": 16.40625,
    "slides": 254,
    "louder_slides": 174,
    "false_alarm_probability": 0.6862745098039216
  },
  "residual": {
    "correlation": 0.24198494635598247,
    "off_source_windows": 110,
    "off_source_median": 0.2001064280902765,
    "p_value": 0.13513513513513514
  },
  "trigger_gps": 1128678900.4436035,
  "data_quality": {
    "H1": {
      "dq_pass": true,
      "hardware_injection": false,
      "warnings": []
    },
    "L1": {
      "dq_pass": true,
      "hardware_injection": false,
      "warnings": []
    }
  },
  "noise": {
    "H1": {
      "std": 1.0059401126460727,
      "excess_kurtosis": 0.003287489742394456,
      "ks_statistic": 0.0072204534435817425,
      "ks_pvalue_approx": 0.5410627113699147,
      "rms_variation": 0.015116852410281139
    },
    "L1": {
      "std": 0.9951787230074279,
      "excess_kurtosis": -0.02122249566005685,
      "ks_statistic": 0.011748493628835455,
      "ks_pvalue_approx": 0.066742101644088,
      "rms_variation": 0.018415593104031406
    }
  },
  "detectors": [
    "H1",
    "L1"
  ],
  "reproduction": {
    "event": "GW151012",
    "published_snr": 10.0,
    "measured_snr": 9.470768698790014,
    "published_gps": 1128678900.4,
    "time_offset_s": 0.04360342025756836,
    "snr_difference_percent": -5.292313012099859,
    "differences": [],
    "reproduced": true,
    "reference": "GWOSC API v2 event-versions, release GWTC-1-confident (CC BY 4.0), transcribed 2027-01-01",
    "caveat": "published SNRs use spinning templates and longer data; this is a screening comparison"
  }
}
```

![EXP-6dfd3a8aeb](../../reports/EXP-6dfd3a8aeb.png)

## Validation

No validation was run within this experiment.

## Remaining uncertainties

Non-spinning IMRPhenomA-style bank, 14-100 Msun; H1 and L1 only; 32 s segments. Time slides within one segment cannot resolve false-alarm probabilities below about 1/240, so this is screening, not a detection significance. PSD assumed stationary within the segment; calibration uncertainty ignored. A statistically unusual result is not by itself astrophysically meaningful.

