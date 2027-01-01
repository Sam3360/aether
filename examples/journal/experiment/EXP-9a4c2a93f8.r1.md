# Notebook EXP-9a4c2a93f8: CANDIDATE

## What was investigated
Search GW170104 H1/L1 strain for coincident transients and residual structure.

## Hypotheses tested
- HYP-032e6be4ec: residual p-value 0.063

## What was observed
- network statistic 12.13, time-slide FAP 0.0042
- residual correlation p = 0.063
- published comparison: statistic 12.13 vs 13.0, time offset -0.005 s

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

# Experiment EXP-9a4c2a93f8

**State:** CANDIDATE  
**Conclusion:** Interesting but unvalidated observation

## Experiment information

- Programme: analysis
- Started: 2027-01-01T11:12:33+00:00
- Finished: 2027-01-01T11:12:37+00:00
- Dataset DS-120a2e3e5d GW170104 H1: `b5feaf4bfe8e_H-H1_LOSC_4_V1-1167559920-32.hdf5`, SHA-256 `b5feaf4bfe8efd3452e299866d53aa58225da0580e2b7ef282a7de1e33854255`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-01T11:12:10+00:00
- Dataset DS-38a626c07b GW170104 L1: `d95a2a301599_L-L1_LOSC_4_V1-1167559920-32.hdf5`, SHA-256 `d95a2a3015992ebd0a910d8506c77c54ef4faae480690e46b70f497d17a38aef`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-01T11:12:10+00:00

## Methodology

Search GW170104 H1/L1 strain for coincident transients and residual structure.

Configuration:

```json
{
  "event": "GW170104",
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
    "b5feaf4bfe8efd3452e299866d53aa58225da0580e2b7ef282a7de1e33854255",
    "d95a2a3015992ebd0a910d8506c77c54ef4faae480690e46b70f497d17a38aef"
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
    "statistic": 12.131602095060083,
    "time_h": 16.595458984375,
    "time_l": 16.598388671875,
    "snr_h": 7.323197125375618,
    "snr_l": 9.671946714894396,
    "chisq_h": 0.5858459791440733,
    "chisq_l": 0.9804335598581331,
    "m1": 37.422328714795235,
    "m2": 22.45339722887714,
    "slides": 239,
    "louder_slides": 0,
    "background_seconds": 5736.0,
    "false_alarm_probability": 0.004166666666666667,
    "merger_time": 16.595458984375,
    "background_max": 7.2701569423922745,
    "detectors": "H1,L1"
  },
  "excess_power": {
    "statistic": 41.043339957996174,
    "time": 16.5625,
    "slides": 254,
    "louder_slides": 0,
    "false_alarm_probability": 0.00392156862745098
  },
  "residual": {
    "correlation": 0.26735209669194937,
    "off_source_windows": 110,
    "off_source_median": 0.19536696499776177,
    "p_value": 0.06306306306306306
  },
  "trigger_gps": 1167559936.595459,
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
      "std": 0.9978999464007582,
      "excess_kurtosis": 0.0011393885899342315,
      "ks_statistic": 0.013266077356662409,
      "ks_pvalue_approx": 0.026228952379594217,
      "rms_variation": 0.01787037201459902
    },
    "L1": {
      "std": 1.0037748816400374,
      "excess_kurtosis": 0.002969863860089905,
      "ks_statistic": 0.010171851115934494,
      "ks_pvalue_approx": 0.1561532794902405,
      "rms_variation": 0.011549616557224099
    }
  },
  "detectors": [
    "H1",
    "L1"
  ],
  "reproduction": {
    "event": "GW170104",
    "published_snr": 13.0,
    "measured_snr": 12.131602095060083,
    "published_gps": 1167559936.6,
    "time_offset_s": -0.004540920257568359,
    "snr_difference_percent": -6.679983884153207,
    "differences": [],
    "reproduced": true,
    "reference": "GWOSC API v2 event-versions, release GWTC-1-confident (CC BY 4.0), transcribed 2027-01-01",
    "caveat": "published SNRs use spinning templates and longer data; this is a screening comparison"
  }
}
```

![EXP-9a4c2a93f8](../../reports/EXP-9a4c2a93f8.png)

## Validation

No validation was run within this experiment.

## Remaining uncertainties

Non-spinning IMRPhenomA-style bank, 14-100 Msun; H1 and L1 only; 32 s segments. Time slides within one segment cannot resolve false-alarm probabilities below about 1/240, so this is screening, not a detection significance. PSD assumed stationary within the segment; calibration uncertainty ignored. A statistically unusual result is not by itself astrophysically meaningful.

