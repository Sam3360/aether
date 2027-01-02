# Notebook EXP-da6c37b5f2: SUCCESS

## What was investigated
Validate the reissner-nordstrom model and compare its predictions.

Execution time: 2 s. Random seed: none (deterministic).

## Hypotheses tested
- HYP-52b1643cc4: parameter study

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

# Experiment EXP-da6c37b5f2

**State:** SUCCESS  
**Conclusion:** Known behaviour reproduced

## Experiment information

- Programme: theory
- Started: 2027-01-02T09:26:38+00:00
- Finished: 2027-01-02T09:26:40+00:00

## Methodology

Validate the reissner-nordstrom model and compare its predictions.

Configuration:

```json
{
  "model": "reissner-nordstrom",
  "f(r)": "-2*M/r + p**2/r**2 + 1",
  "parameter": "charge Q",
  "values": [
    0.2,
    0.5,
    0.8
  ],
  "mass": 1,
  "assumptions": "electrovacuum, static, spherical",
  "equations": "G_ab = 8 pi T_ab (Maxwell field)",
  "validity": "|Q| <= M, outside the outer horizon",
  "reference": "textbook GR",
  "limitations": "astrophysical black holes are expected to carry negligible charge",
  "integrator": "DOP853 rtol=1e-11",
  "metric": "ds^2 = -f dt^2 + dr^2/f + r^2 dOmega^2",
  "geodesic_equation": "u'' = -u f(1/u) + f'(1/u)/2, u = 1/r, equatorial null rays",
  "initial_conditions": "u = 1e-12, du/dphi = 1/b (ray from infinity), b = 20 M",
  "boundary_conditions": "integration stops when the ray returns to u = 0",
  "error_estimate": "difference between rtol 1e-11 and 1e-8 solutions"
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
      "parameter": 0.2,
      "photon_sphere_r": 2.9730919864903314,
      "shadow_b": 5.161237581803259,
      "shadow_change_percent": -0.6719364264758498,
      "isco_r": 5.9395709721313,
      "deflection_b20": 0.2357885331712679,
      "solver_sensitivity": 5.923888046766024e-10
    },
    {
      "parameter": 0.5,
      "photon_sphere_r": 2.822875619109483,
      "shadow_b": 4.967914329471483,
      "shadow_change_percent": -4.392444152288,
      "isco_r": 5.606643437053099,
      "deflection_b20": 0.23396779376734722,
      "solver_sensitivity": 4.785891682956844e-10
    },
    {
      "parameter": 0.8,
      "photon_sphere_r": 2.48488576360834,
      "shadow_b": 4.545986272128442,
      "shadow_change_percent": -12.512453401810031,
      "isco_r": 4.890766746454129,
      "deflection_b20": 0.2306016477469277,
      "solver_sensitivity": 1.0695577756791863e-10
    }
  ]
}
```

## Validation

- PASS: Ricci scalar vanishes (traceless source)
- PASS: photon sphere closed form

## Remaining uncertainties

Static, spherically symmetric test-field calculations; results do not test any model against data.

