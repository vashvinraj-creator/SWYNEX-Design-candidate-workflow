# Task 01 — Design Candidate Workflow

Full Stack Development Internship — Project-Based Learning (Curriculum V2)

## Scope

Simulated recruitment-portal project. All inputs (`practice-data.csv`,
`data-dictionary.csv`, `mock-input.json`) are synthetic practice data, not a
real client engagement. No credentials, personal information, or production
systems are used.

## Deliverables in this folder

| File | What it is |
|---|---|
| `WORKFLOW.md` | Candidate/recruiter state diagram, transition table, and role-permission table (the "Workflow" deliverable). |
| `schema.json` | JSON Schema for one application record, derived from `data-dictionary.csv` (the "Schema" deliverable). |
| `workflow_rules.py` | Single source of truth for states, transitions, and permissions; imported by the validator so the diagram, schema, and checks can't drift apart. |
| `validate.py` | Validation harness that runs the three required test cases against the rules above. |
| `validation-template.csv` | Filled-in validation log: test case, expected result, observed result, pass/fail, evidence. |
| `validation_log.txt` | Raw per-record console output from `validate.py` — the underlying evidence for the CSV above. |
| `practice-data.csv`, `data-dictionary.csv` | Original supplied inputs, unchanged. |

## How to reproduce

```
cd candidate-workflow
python3 validate.py
```

This reads `practice-data.csv`, runs all three test cases, and overwrites
`validation-template.csv` and `validation_log.txt` with fresh output. No
network access or external services are required.

## Input assumptions

- `application_id`, `role`, `status`, `submitted_date`, `reviewer_role` are
  the only fields present, per `data-dictionary.csv`.
- `role` values observed in the data: `owner`, `agent`, `requester`. Treated
  as describing whose application the record is (submitter side); it does
  not gate transitions.
- `reviewer_role` values observed: `recruiter`, `viewer`. Treated as the
  permission gate: only `recruiter` may change `status`; `viewer` is
  read-only.
- `status` values observed: `pending`, `open`, `closed`. A fourth state,
  `rejected`, is documented in the workflow as a reachable terminal state
  for completeness, even though it does not appear in the 24-row sample —
  this is called out explicitly rather than left implicit.

## Known deviation from the data dictionary (not silently fixed)

The data dictionary states `submitted_date` is "ISO date/time", but the
supplied `practice-data.csv` / `mock-input.json` contain placeholder text
(`"Submitted Date 1"` … `"Submitted Date 5"`) instead of real ISO-8601
timestamps. The schema and validator record this as a documented deviation
(see `schema.json` → `submitted_date.description` and
`workflow_rules.is_iso_date`) rather than reformatting the data or inventing
real dates, per the instruction to keep field names/units documented and not
silently replace values.

## Test cases (see `validation-template.csv` for full expected/observed/evidence)

1. **T01 — Normal input**: all 24 rows of `practice-data.csv` validated
   against the schema. Result: pass (0 failing rows).
2. **T02 — Missing/empty input**: a synthetic record with an empty `status`
   field. Result: pass — the validator rejects it and does not substitute a
   default.
3. **T03 — Constraint violation**: a `pending → closed` transition (skips
   `open`) attributed to `reviewer_role = viewer` (read-only). Result: pass
   — the validator rejects it on both grounds: illegal transition *and*
   insufficient permission.

## Limitations

- The transition/permission rules are a design based on the field values
  present in the sample data (24 records, no explicit "previous status" or
  audit-trail column), not derived from a real product spec — there is no
  ground truth to check this workflow against beyond internal consistency
  and the task brief's acceptance criteria.
- `validate.py` checks one record at a time; it does not model a full
  multi-step history per `application_id` since the data has no timestamped
  transition log, only a single current `status` per row.
- No real authentication/authorization system is implemented — permission
  logic is a pure function over `reviewer_role`, suitable for a design
  exercise, not production use.
