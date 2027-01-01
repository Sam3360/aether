# Notebook EXP-55d6a32f9a: SUCCESS

## What was investigated
Numerical stability of light deflection in bardeen.

## Hypotheses tested
None linked.

## What was observed
- deflection errors by tolerance: ['5.8e-07', '7.3e-09', '5.7e-11', '8.6e-13']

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

# Experiment EXP-55d6a32f9a

**State:** SUCCESS  
**Conclusion:** Known behaviour reproduced

## Experiment information

- Programme: convergence
- Started: 2027-01-01T11:17:40+00:00
- Finished: 2027-01-01T11:17:40+00:00

## Methodology

Numerical stability of light deflection in bardeen.

Configuration:

```json
{
  "model": "bardeen",
  "param": 0.5,
  "reference_rtol": 1e-13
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

Assumptions and limitations: Numerical accuracy only; says nothing about whether a model describes nature.

## Results

```json
{
  "b": 20.0,
  "parameter": 0.5,
  "reference_deflection": 0.23574798109695294,
  "rows": [
    {
      "rtol": 1e-05,
      "error": 5.820926523014691e-07
    },
    {
      "rtol": 1e-07,
      "error": 7.322076722715565e-09
    },
    {
      "rtol": 1e-09,
      "error": 5.6554316785195624e-11
    },
    {
      "rtol": 1e-11,
      "error": 8.619771563189715e-13
    }
  ],
  "converges": true
}
```

## Validation

No validation was run within this experiment.

## Remaining uncertainties

Numerical accuracy only; says nothing about whether a model describes nature.

