# Notebook EXP-e773238dfb: SUCCESS

## What was investigated
Validate the bardeen model and compare its predictions.

Execution time: 7 s. Random seed: none (deterministic).

## Hypotheses tested
- HYP-dd2b1fbdac: parameter study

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

# Experiment EXP-e773238dfb

**State:** SUCCESS  
**Conclusion:** Known behaviour reproduced

## Experiment information

- Programme: theory
- Started: 2027-01-02T09:27:45+00:00
- Finished: 2027-01-02T09:27:52+00:00

## Methodology

Validate the bardeen model and compare its predictions.

Configuration:

```json
{
  "model": "bardeen",
  "f(r)": "-2*M*r**2/(p**2 + r**2)**(3/2) + 1",
  "parameter": "core g",
  "values": [
    0.1,
    0.3,
    0.5,
    0.75
  ],
  "mass": 1,
  "assumptions": "phenomenological regular black hole; needs a non-standard matter source",
  "equations": "G_ab = 8 pi T_ab",
  "validity": "g <= 4M/(3 sqrt 3) for a horizon",
  "reference": "Bardeen 1968",
  "limitations": "not derived from established field equations",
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
      "parameter": 0.1,
      "photon_sphere_r": 2.9916363652757614,
      "shadow_b": 5.187465547425237,
      "shadow_change_percent": -0.167178992737671,
      "isco_r": 5.984122714826087,
      "deflection_b20": 0.23612045339072996,
      "solver_sensitivity": 3.43447936757002e-10
    },
    {
      "parameter": 0.3,
      "photon_sphere_r": 2.922398879423355,
      "shadow_b": 5.115942908552649,
      "shadow_change_percent": -1.5436328196123839,
      "isco_r": 5.85376441371818,
      "deflection_b20": 0.23599618182288307,
      "solver_sensitivity": 7.44198480617797e-10
    },
    {
      "parameter": 0.5,
      "photon_sphere_r": 2.7687119946751166,
      "shadow_b": 4.960036554204932,
      "shadow_change_percent": -4.54405200797996,
      "isco_r": 5.572224824120202,
      "deflection_b20": 0.23574798109609096,
      "solver_sensitivity": 5.599116725818476e-10
    },
    {
      "parameter": 0.75,
      "photon_sphere_r": 2.357451574782289,
      "shadow_b": 4.5721239318000935,
      "shadow_change_percent": -12.009433906896195,
      "isco_r": 4.897727641530603,
      "deflection_b20": 0.23526452640499995,
      "solver_sensitivity": 4.6157788702316793e-10
    }
  ]
}
```

## Validation

- PASS: reduces to Schwarzschild at g = 0
- PASS: Kretschmann finite at the centre (ratio r=1e-4 / r=1e-5)

## Remaining uncertainties

Static, spherically symmetric test-field calculations; results do not test any model against data.

