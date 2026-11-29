# SkillRivet local validator

Python 3.10+ CLI for PY-002 and JV-009 local checks. See factory `LOCAL_VALIDATOR_GUIDE.md`.

```bat
set PYTHONPATH=%cd%
python -m validator.cli --project-dir "C:\path\to\project" --project-id PY-002
```

Student packages use `CHECK.bat` with bundled `toolkit/skillrivet-validator/`.