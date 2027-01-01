# Notebook EXP-a642f0de24: SUCCESS

## What was investigated
Validate the reissner-nordstrom model and compare its predictions.

## Hypotheses tested
- HYP-f92388c4d1: parameter study

## What was observed
- 2 of 2 reference checks passed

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

# Experiment EXP-a642f0de24

**State:** SUCCESS  
**Conclusion:** Known behaviour reproduced

## Experiment information

- Programme: theory
- Started: 2027-01-01T11:17:24+00:00
- Finished: 2027-01-01T11:17:25+00:00

## Methodology

Validate the reissner-nordstrom model and compare its predictions.

Configuration:

```json
{
  "model": "reissner-nordstrom",
  "f(r)": "-2*M/r + p**2/r**2 + 1",
  "parameter": "charge Q",
  "values": [
    0.1,
    0.4,
    0.7,
    0.95
  ],
  "mass": 1,
  "assumptions": "electrovacuum, static, spherical",
  "equations": "G_ab = 8 pi T_ab (Maxwell field)",
  "validity": "|Q| <= M, outside the outer horizon",
  "reference": "textbook GR",
  "limitations": "astrophysical black holes are expected to carry negligible charge",
  "integrator": "DOP853 rtol=1e-11"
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

Assumptions and limitations: Static, spherically symmetric test-field calculations; results do not test any model against data.

## Results

```json
{
  "checks": [
    {
      "name": "Ricci scalar vanishes (traceless source)",
      "value": 0.0,
      "expected": 0.0,
      "error": 0.0,
      "tolerance": 1e-12,
      "passed": true
    },
    {
      "name": "photon sphere closed form",
      "value": 2.822875619109483,
      "expected": 2.8228756555322954,
      "error": 1.2902733512318932e-08,
      "tolerance": 1e-06,
      "passed": true
    }
  ],
  "study": [
    {
      "parameter": 0.1,
      "photon_sphere_r": 2.993318452372902,
      "shadow_b": 5.187475261674174,
      "shadow_change_percent": -0.1669920419297144,
      "isco_r": 5.984973418982117,
      "deflection_b20": 0.23604911013702212,
      "solver_sensitivity": 8.783995752992269e-10
    },
    {
      "parameter": 0.4,
      "photon_sphere_r": 2.88924439919176,
      "shadow_b": 5.052977288294313,
      "shadow_change_percent": -2.7554067464737764,
      "isco_r": 5.752780373531533,
      "deflection_b20": 0.23474740466139776,
      "solver_sensitivity": 6.063736179839907e-10
    },
    {
      "parameter": 0.7,
      "photon_sphere_r": 2.626942752950564,
      "shadow_b": 4.720682331901133,
      "shadow_change_percent": -9.150426163939018,
      "isco_r": 5.185227406953197,
      "deflection_b20": 0.23189398661415073,
      "solver_sensitivity": 4.779603379745367e-10
    },
    {
      "parameter": 0.95,
      "photon_sphere_r": 2.167083203006405,
      "shadow_b": 4.1761632516808636,
      "shadow_change_percent": -19.62970074874102,
      "isco_r": 4.280117118801581,
      "deflection_b20": 0.22834702792153472,
      "solver_sensitivity": 4.6352965910045896e-10
    }
  ]
}
```

## Validation

- PASS: Ricci scalar vanishes (traceless source)
- PASS: photon sphere closed form

## Remaining uncertainties

Static, spherically symmetric test-field calculations; results do not test any model against data.

