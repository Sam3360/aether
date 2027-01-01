# Experiment EXP-415ca9cf01

**State:** SUCCESS  
**Conclusion:** Known behaviour reproduced

## Experiment information

- Programme: theory
- Started: 2027-01-01T07:30:14+00:00
- Finished: 2027-01-01T07:30:17+00:00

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
  "integrator": "DOP853 rtol=1e-11"
}
```

Environment:

```json
{
  "aether": "0.1.0",
  "python": "3.14.2",
  "os": "Windows-11-10.0.26300-SP0",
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
      "value": 2.8228756549633873,
      "expected": 2.8228756555322954,
      "error": 2.0153492438819948e-10,
      "tolerance": 1e-06,
      "passed": true
    }
  ],
  "study": [
    {
      "parameter": 0.2,
      "photon_sphere_r": 2.973091987488401,
      "shadow_b": 5.161237581803259,
      "shadow_change_percent": -0.6719364264758498,
      "deflection_b20": 0.23578853317128523,
      "solver_sensitivity": 5.924087886910456e-10
    },
    {
      "parameter": 0.5,
      "photon_sphere_r": 2.8228756549633873,
      "shadow_b": 4.9679143294714825,
      "shadow_change_percent": -4.392444152288011,
      "deflection_b20": 0.23396779376733257,
      "solver_sensitivity": 4.785754015301791e-10
    },
    {
      "parameter": 0.8,
      "photon_sphere_r": 2.4848858023736327,
      "shadow_b": 4.545986272128442,
      "shadow_change_percent": -12.512453401810031,
      "deflection_b20": 0.23060164774697434,
      "solver_sensitivity": 1.0700196284574304e-10
    }
  ]
}
```

## Validation

- PASS: Ricci scalar vanishes (traceless source)
- PASS: photon sphere closed form

## Remaining uncertainties

Static, spherically symmetric test-field calculations; results do not test any model against data.
