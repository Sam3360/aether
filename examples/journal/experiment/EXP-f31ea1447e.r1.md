# Notebook EXP-f31ea1447e: SUCCESS

## What was investigated
Validate the bardeen model and compare its predictions.

## Hypotheses tested
- HYP-8434b79d45: parameter study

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

# Experiment EXP-f31ea1447e

**State:** SUCCESS  
**Conclusion:** Known behaviour reproduced

## Experiment information

- Programme: theory
- Started: 2027-01-01T11:16:56+00:00
- Finished: 2027-01-01T11:17:01+00:00

## Methodology

Validate the bardeen model and compare its predictions.

Configuration:

```json
{
  "model": "bardeen",
  "f(r)": "-2*M*r**2/(p**2 + r**2)**(3/2) + 1",
  "parameter": "core g",
  "values": [
    0.2,
    0.4,
    0.7
  ],
  "mass": 1,
  "assumptions": "phenomenological regular black hole; needs a non-standard matter source",
  "equations": "G_ab = 8 pi T_ab",
  "validity": "g <= 4M/(3 sqrt 3) for a horizon",
  "reference": "Bardeen 1968",
  "limitations": "not derived from established field equations",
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
      "name": "reduces to Schwarzschild at g = 0",
      "value": 0.00040799326811107614,
      "expected": 0.00040799326811107614,
      "error": 0.0,
      "tolerance": 1e-12,
      "passed": true
    },
    {
      "name": "Kretschmann finite at the centre (ratio r=1e-4 / r=1e-5)",
      "value": 0.9999997030000589,
      "expected": 1.0,
      "error": 2.9699994108511873e-07,
      "tolerance": 0.0001,
      "passed": true
    }
  ],
  "study": [
    {
      "parameter": 0.2,
      "photon_sphere_r": 2.966171464245703,
      "shadow_b": 5.1610775772208735,
      "shadow_change_percent": -0.6750157160995696,
      "isco_r": 5.935949895747846,
      "deflection_b20": 0.23607383816194893,
      "solver_sensitivity": 8.975624687934669e-10
    },
    {
      "parameter": 0.4,
      "photon_sphere_r": 2.857978018343824,
      "shadow_b": 5.050075107598604,
      "shadow_change_percent": -2.811259240003916,
      "isco_r": 5.734342344697517,
      "deflection_b20": 0.23588753788150285,
      "solver_sensitivity": 6.211795522403918e-10
    },
    {
      "parameter": 0.7,
      "photon_sphere_r": 2.474953592130268,
      "shadow_b": 4.677193851368149,
      "shadow_change_percent": -9.987362362017894,
      "isco_r": 5.075050509027183,
      "deflection_b20": 0.23537653360480038,
      "solver_sensitivity": 4.4535619636576484e-10
    }
  ]
}
```

## Validation

- PASS: reduces to Schwarzschild at g = 0
- PASS: Kretschmann finite at the centre (ratio r=1e-4 / r=1e-5)

## Remaining uncertainties

Static, spherically symmetric test-field calculations; results do not test any model against data.

