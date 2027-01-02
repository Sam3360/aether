# Notebook EXP-f4e15abefe: SUCCESS

## What was investigated
Numerical stability of light deflection in reissner-nordstrom.

Execution time: 0 s. Random seed: none (deterministic).

## Hypotheses tested
None linked.

## What was observed
- deflection errors by tolerance: ['6.3e-07', '5.1e-09', '6.7e-11', '7.7e-13']

## What was learned
- the integrator converges

## What was surprising
Nothing recorded.

## What did not work
Nothing recorded.

## What remains uncertain
Nothing recorded.

## Next
Nothing recorded.

## Full record

# Experiment EXP-f4e15abefe

**State:** SUCCESS  
**Conclusion:** Known behaviour reproduced

## Experiment information

- Programme: convergence
- Started: 2027-01-02T09:27:58+00:00
- Finished: 2027-01-02T09:27:58+00:00

## Methodology

Numerical stability of light deflection in reissner-nordstrom.

Configuration:

```json
{
  "model": "reissner-nordstrom",
  "param": 0.7,
  "reference_rtol": 1e-13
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

Assumptions and limitations: Numerical accuracy only; says nothing about whether a model describes nature.

## Results

```json
{
  "b": 20.0,
  "parameter": 0.7,
  "reference_deflection": 0.2318939866149159,
  "rows": [
    {
      "rtol": 1e-05,
      "error": 6.33155512463901e-07
    },
    {
      "rtol": 1e-07,
      "error": 5.119089152572087e-09
    },
    {
      "rtol": 1e-09,
      "error": 6.728750889806179e-11
    },
    {
      "rtol": 1e-11,
      "error": 7.651657085716579e-13
    }
  ],
  "converges": true
}
```

## Validation

No validation was run within this experiment.

## Remaining uncertainties

Numerical accuracy only; says nothing about whether a model describes nature.

