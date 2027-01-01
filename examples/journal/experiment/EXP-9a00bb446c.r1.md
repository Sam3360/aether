# Notebook EXP-9a00bb446c: CANDIDATE

## What was investigated
Search GW150914 H1/L1 strain for coincident transients and residual structure.

## Hypotheses tested
- HYP-9e398572c4: residual p-value 0.766

## What was observed
- network statistic 21.05, time-slide FAP 0.0042
- residual correlation p = 0.766
- published comparison: statistic 21.05 vs 25.2, time offset +0.026 s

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

# Experiment EXP-9a00bb446c

**State:** CANDIDATE  
**Conclusion:** Interesting but unvalidated observation

## Experiment information

- Programme: analysis
- Started: 2027-01-01T11:12:15+00:00
- Finished: 2027-01-01T11:12:19+00:00
- Dataset DS-191b5d509b GW150914 L1: `3fccf5c091b3_L-L1_LOSC_4_V2-1126259446-32.hdf5`, SHA-256 `3fccf5c091b3542ff348e36da217afa3220ced2137a53a2838f5a3d41d622e72`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-01T11:12:10+00:00
- Dataset DS-e8361ff9f0 GW150914 H1: `fa170ebc5776_H-H1_LOSC_4_V2-1126259446-32.hdf5`, SHA-256 `fa170ebc577652bfeb5c4b9d2a2d713eef8a4b2996b198b749692446fa7a163c`, source: github.com/gwosc-tutorial/LOSC_Event_tutorial @557a873 (third-party mirror of GWOSC files) (NOT verified against GWOSC), retrieved 2027-01-01T11:12:10+00:00

## Methodology

Search GW150914 H1/L1 strain for coincident transients and residual structure.

Configuration:

```json
{
  "event": "GW150914",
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
    "fa170ebc577652bfeb5c4b9d2a2d713eef8a4b2996b198b749692446fa7a163c",
    "3fccf5c091b3542ff348e36da217afa3220ced2137a53a2838f5a3d41d622e72"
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
    "statistic": 21.046522970711145,
    "time_h": 16.42626953125,
    "time_l": 16.419189453125,
    "snr_h": 19.110080194425603,
    "snr_l": 13.108163762366676,
    "chisq_h": 1.1920430561168218,
    "chisq_l": 0.2860133398718366,
    "m1": 35.51980167927401,
    "m2": 35.51980167927401,
    "slides": 239,
    "louder_slides": 0,
    "background_seconds": 5736.0,
    "false_alarm_probability": 0.004166666666666667,
    "merger_time": 16.42626953125,
    "background_max": 7.120636443326723,
    "detectors": "H1,L1"
  },
  "excess_power": {
    "statistic": 228.9119188642336,
    "time": 16.359375,
    "slides": 254,
    "louder_slides": 0,
    "false_alarm_probability": 0.00392156862745098
  },
  "residual": {
    "correlation": 0.17245977621765612,
    "off_source_windows": 110,
    "off_source_median": 0.20020612885971859,
    "p_value": 0.7657657657657657
  },
  "trigger_gps": 1126259462.4262695,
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
      "std": 1.009017544741069,
      "excess_kurtosis": 0.04731915962487365,
      "ks_statistic": 0.004868585564052341,
      "ks_pvalue_approx": 0.9313950918931031,
      "rms_variation": 0.024692317278562942
    },
    "L1": {
      "std": 1.000055400080076,
      "excess_kurtosis": 0.017360275731713504,
      "ks_statistic": 0.016567140480435893,
      "ks_pvalue_approx": 0.00232609083267171,
      "rms_variation": 0.01668042342405299
    }
  },
  "detectors": [
    "H1",
    "L1"
  ],
  "reproduction": {
    "event": "GW150914",
    "published_snr": 25.2,
    "measured_snr": 21.046522970711145,
    "published_gps": 1126259462.4,
    "time_offset_s": 0.02626943588256836,
    "snr_difference_percent": -16.4820517035272,
    "differences": [],
    "reproduced": true,
    "reference": "GWOSC API v2 event-versions, release GWTC-1-confident (CC BY 4.0), transcribed 2027-01-01",
    "caveat": "published SNRs use spinning templates and longer data; this is a screening comparison"
  }
}
```

![EXP-9a00bb446c](../../reports/EXP-9a00bb446c.png)

## Validation

No validation was run within this experiment.

## Remaining uncertainties

Non-spinning IMRPhenomA-style bank, 14-100 Msun; H1 and L1 only; 32 s segments. Time slides within one segment cannot resolve false-alarm probabilities below about 1/240, so this is screening, not a detection significance. PSD assumed stationary within the segment; calibration uncertainty ignored. A statistically unusual result is not by itself astrophysically meaningful.

