# Validator security

- Approved operations only; no eval of student-supplied shell strings from reports.
- Path traversal blocked in file access helpers.
- Reports redact home directories and long secrets in tails.
- Platform rejects oversized or script-injected JSON on import.
- Server does not execute student code or read arbitrary filesystem paths.