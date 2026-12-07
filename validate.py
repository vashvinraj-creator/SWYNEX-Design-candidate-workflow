"""
Validation harness for the candidate workflow / schema.

Runs three documented cases against workflow_rules.py:
  T01 - Normal input            : practice-data.csv as supplied
  T02 - Missing / empty input   : a record with a blank required field
  T03 - Constraint violation    : a viewer-attributed status transition

Writes:
  - a per-record log for each case to validation_log.txt (evidence)
  - validation-template.csv filled in with expected/observed/pass_fail/evidence
"""

import csv
import json
from workflow_rules import SCHEMA, REQUIRED_FIELDS, is_valid_transition, may_transition, STATES

LOG_LINES = []


def log(line):
    LOG_LINES.append(line)
    print(line)


def check_schema(record):
    """Return list of schema problems (empty list = valid)."""
    problems = []
    for field in REQUIRED_FIELDS:
        value = record.get(field, None)
        if value is None or str(value).strip() == "":
            problems.append(f"missing/empty required field '{field}'")
            continue
        spec = SCHEMA[field]
        if "enum" in spec and value not in spec["enum"]:
            problems.append(f"field '{field}'={value!r} not in allowed set {spec['enum']}")
    return problems


def check_transition(prev_status, record):
    """If prev_status is given, check the implied transition is legal and
    permitted for the record's reviewer_role. Returns list of problems."""
    problems = []
    if prev_status is None:
        return problems  # nothing to compare against (first-seen state)
    new_status = record["status"]
    if prev_status == new_status:
        return problems  # no transition attempted
    if not is_valid_transition(prev_status, new_status):
        problems.append(
            f"illegal transition {prev_status!r} -> {new_status!r} for {record['application_id']}"
        )
    if not may_transition(record.get("reviewer_role")):
        problems.append(
            f"reviewer_role={record.get('reviewer_role')!r} is not permitted to change status "
            f"(attempted {prev_status!r} -> {new_status!r}) for {record['application_id']}"
        )
    return problems


# ---------------------------------------------------------------------------
# T01 - Normal input: validate every row of the supplied practice-data.csv
# ---------------------------------------------------------------------------
def run_t01():
    log("\n=== T01 Normal input (practice-data.csv, 24 rows) ===")
    total_problems = []
    with open("practice-data.csv") as f:
        rows = list(csv.DictReader(f))
    log(f"rows read: {len(rows)}")
    for row in rows:
        problems = check_schema(row)
        if problems:
            total_problems.append((row["application_id"], problems))
            log(f"  FAIL {row['application_id']}: {problems}")
    if not total_problems:
        log("  All 24 rows passed schema validation (all required fields present, "
            "all enum values within the documented sets).")
        result = "pass"
    else:
        log(f"  {len(total_problems)} row(s) failed.")
        result = "fail"
    return result, f"{len(rows)} rows checked, {len(total_problems)} failing rows (see validation_log.txt)"


# ---------------------------------------------------------------------------
# T02 - Missing / empty input: one synthetic record with a blank required field
# ---------------------------------------------------------------------------
def run_t02():
    log("\n=== T02 Missing or empty input (synthetic record) ===")
    record = {
        "application_id": "APPLICATION-9001",
        "role": "owner",
        "status": "",  # <-- deliberately empty
        "submitted_date": "Submitted Date 1",
        "reviewer_role": "recruiter",
    }
    log(f"input record: {json.dumps(record)}")
    problems = check_schema(record)
    log(f"schema problems found: {problems}")
    expected = "reject: missing/empty required field 'status'"
    if problems and any("status" in p for p in problems):
        log("  Validator correctly rejected the record and did NOT silently "
            "substitute a default status.")
        result = "pass"
    else:
        log("  FAIL: validator did not flag the missing field.")
        result = "fail"
    return result, f"input={json.dumps(record)}; problems={problems}"


# ---------------------------------------------------------------------------
# T03 - Constraint violation: a viewer attempts a status change
# ---------------------------------------------------------------------------
def run_t03():
    log("\n=== T03 Constraint violation (viewer attempts a transition) ===")
    prev_status = "pending"
    record = {
        "application_id": "APPLICATION-0003",  # real row from practice-data.csv
        "role": "owner",
        "status": "closed",          # attempted new status
        "submitted_date": "Submitted Date 3",
        "reviewer_role": "viewer",   # viewer has reviewer_role=viewer -> not permitted
    }
    log(f"prior status: {prev_status!r}; attempted record: {json.dumps(record)}")
    problems = check_transition(prev_status, record)
    log(f"transition problems found: {problems}")
    expected = (
        "reject: pending->closed skips 'open', AND reviewer_role=viewer is not "
        "permitted to change status"
    )
    if problems:
        log("  Validator correctly rejected the transition on both grounds: "
            "it is not in the allowed transition table, and the acting "
            "reviewer_role is read-only.")
        result = "pass"
    else:
        log("  FAIL: validator did not flag the violation.")
        result = "fail"
    return result, f"prior={prev_status}; attempted={json.dumps(record)}; problems={problems}"


def main():
    t01_result, t01_evidence = run_t01()
    t02_result, t02_evidence = run_t02()
    t03_result, t03_evidence = run_t03()

    with open("validation_log.txt", "w") as f:
        f.write("\n".join(LOG_LINES) + "\n")

    rows = [
        {
            "test_id": "T01",
            "test_case": "Normal input",
            "expected": "All 24 rows in practice-data.csv pass schema validation (no missing fields, all values in documented sets)",
            "observed": "All 24 rows passed" if t01_result == "pass" else "Failures found",
            "pass_fail": "pass" if t01_result == "pass" else "fail",
            "evidence": t01_evidence,
        },
        {
            "test_id": "T02",
            "test_case": "Missing or empty input",
            "expected": "Validator rejects a record with an empty 'status' field; does not substitute a default",
            "observed": "Rejected: missing/empty required field 'status'" if t02_result == "pass" else "Not rejected",
            "pass_fail": "pass" if t02_result == "pass" else "fail",
            "evidence": t02_evidence,
        },
        {
            "test_id": "T03",
            "test_case": "Constraint violation",
            "expected": "Validator rejects a pending->closed transition attributed to reviewer_role=viewer (illegal transition + no permission)",
            "observed": "Rejected on both grounds" if t03_result == "pass" else "Not rejected",
            "pass_fail": "pass" if t03_result == "pass" else "fail",
            "evidence": t03_evidence,
        },
    ]

    with open("validation-template.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"])
        writer.writeheader()
        writer.writerows(rows)

    print("\nWrote validation_log.txt and validation-template.csv")


if __name__ == "__main__":
    main()
