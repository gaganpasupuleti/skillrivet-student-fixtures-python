# Validation report schema

See `schemas/validation-report.schema.json` and factory `VALIDATOR_SECURITY.md`.

Key fields: `reportSchemaVersion`, `validatorVersion`, `projectId`, `summary.overallLocalStatus`, `results[].status`.

Statuses: `PASS`, `FAIL`, `BLOCKED`, `SKIPPED`, `NOT_IMPLEMENTED`.