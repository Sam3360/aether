# Research journal

Stored in SQLite (`notes`, append-only) and exported to `journal/<kind>/<ref>.r<revision>.md`.

| Kind | Written | Content |
|---|---|---|
| experiment | after each experiment | notebook: objective, hypotheses, observed, learned, surprising, failed, uncertain, next, full report |
| daily, weekly | at UTC day change and engine stop | sessions, experiments, datasets, hypothesis changes, validations, decisions, errors, next plan |
| hypotheses, datasets | same | progress and provenance registers |

A changed summary is a new revision; old ones stay. Text is assembled from records by fixed rules
(`journal/writer.py`). "Learned" and "surprising" mean specific rules fired (failed reproduction, residual
p <= 0.05, failed checks), not insight.

    aether --home work journal list | show N | summarise | export
    aether --home work memory GW151226
    aether --home work backup
