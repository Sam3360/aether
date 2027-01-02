# Notebook EXP-d0fb4d7f2b: SUCCESS

## What was investigated
Validate the schwarzschild model and compare its predictions.

Execution time: 1 s. Random seed: none (deterministic).

## Hypotheses tested
None linked.

## What was observed
- 6 of 6 reference checks passed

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

# Experiment EXP-d0fb4d7f2b

**State:** SUCCESS  
**Conclusion:** Known behaviour reproduced

## Experiment information

- Programme: theory
- Started: 2027-01-02T09:26:34+00:00
- Finished: 2027-01-02T09:26:35+00:00

## Methodology

Validate the schwarzschild model and compare its predictions.

Configuration:

```json
{
  "model": "schwarzschild",
  "f(r)": "-2*M/r + 1",
  "parameter": "none",
  "values": [
    0.0
  ],
  "mass": 1,
  "assumptions": "vacuum, static, spherical, asymptotically flat",
  "equations": "R_ab = 0",
  "validity": "r > 2M (exterior)",
  "reference": "Schwarzschild 1916; textbook GR",
  "limitations": "no rotation or charge",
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
      "name": "Ricci tensor vanishes",
      "value": 0.0,
      "expected": 0.0,
      "error": 0.0,
      "tolerance": 1e-12,
      "passed": true
    },
    {
      "name": "Kretschmann = 48 M^2/r^6",
      "value": 0.00040799326811107614,
      "expected": 0.00040799326811107614,
      "error": 0.0,
      "tolerance": 1e-12,
      "passed": true
    },
    {
      "name": "photon sphere r = 3M",
      "value": 3.000000000008317,
      "expected": 3.0,
      "error": 2.7723009073573244e-12,
      "tolerance": 1e-06,
      "passed": true
    },
    {
      "name": "shadow b = 3 sqrt3 M",
      "value": 5.196152422706632,
      "expected": 5.196152422706632,
      "error": 0.0,
      "tolerance": 1e-09,
      "passed": true
    },
    {
      "name": "light deflection, 2nd-order series",
      "value": 0.004011822677711052,
      "expected": 0.004011780972450962,
      "error": 1.0395697167020451e-05,
      "tolerance": 0.0001,
      "passed": true
    },
    {
      "name": "perihelion advance 6 pi M / a(1-e^2)",
      "value": 0.01038270623372295,
      "expected": 0.01035689885798833,
      "error": 0.002491805325946034,
      "tolerance": 0.005,
      "passed": true
    }
  ],
  "study": [
    {
      "parameter": 0.0,
      "photon_sphere_r": 3.000000000008317,
      "shadow_b": 5.196152422706632,
      "shadow_change_percent": 0.0,
      "isco_r": 6.000000000912043,
      "deflection_b20": 0.23613599537335173,
      "solver_sensitivity": 3.7079450621035903e-10
    }
  ]
}
```

## Validation

- PASS: Ricci tensor vanishes
- PASS: Kretschmann = 48 M^2/r^6
- PASS: photon sphere r = 3M
- PASS: shadow b = 3 sqrt3 M
- PASS: light deflection, 2nd-order series
- PASS: perihelion advance 6 pi M / a(1-e^2)

## Remaining uncertainties

Static, spherically symmetric test-field calculations; results do not test any model against data.

