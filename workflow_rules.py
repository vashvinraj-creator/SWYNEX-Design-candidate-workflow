"""
Candidate / recruiter workflow rules for the simulated recruitment portal.

Source of truth for:
  - allowed states
  - allowed state transitions
  - which reviewer_role may execute which transition
  - the record schema (field names, types, required-ness)

This module is imported by validate.py so the rules are defined once and
tested, not duplicated between the diagram, the schema doc and the checks.
"""

from datetime import datetime

# ---------------------------------------------------------------------------
# States
# ---------------------------------------------------------------------------
# Observed in practice-data.csv: pending, open, closed.
# "rejected" is added as a documented, reachable-but-unused state so the
# workflow has an explicit terminal path for a declined application; it does
# not appear in the 24-row sample but the transition table below allows it.
STATES = ["pending", "open", "closed", "rejected"]

START_STATE = "pending"
TERMINAL_STATES = {"closed", "rejected"}

# ---------------------------------------------------------------------------
# Submitter roles (the "role" field) -- who the application record belongs to.
# These do not gate transitions; they describe whose application it is /
# who is acting as the submitting party. Observed: owner, agent, requester.
# ---------------------------------------------------------------------------
SUBMITTER_ROLES = ["owner", "agent", "requester"]

# ---------------------------------------------------------------------------
# Reviewer roles (the "reviewer_role" field) -- who is allowed to act on the
# review side. Observed: recruiter, viewer.
#   recruiter : full permission to move an application through the workflow
#   viewer    : read-only; may see the record but may not change its status
# ---------------------------------------------------------------------------
REVIEWER_ROLES = ["recruiter", "viewer"]

TRANSITION_PERMISSIONS = {
    "recruiter": {"can_transition": True},
    "viewer": {"can_transition": False},
}

# ---------------------------------------------------------------------------
# Transition table: from_state -> set of allowed to_states
# ---------------------------------------------------------------------------
TRANSITIONS = {
    "pending": {"open", "rejected"},   # recruiter opens review, or rejects outright
    "open": {"closed", "rejected", "pending"},  # closed=hired/filled, rejected=declined,
                                                  # pending=sent back for more info
    "closed": set(),    # terminal
    "rejected": set(),  # terminal
}


def is_valid_transition(from_state, to_state):
    return to_state in TRANSITIONS.get(from_state, set())


def may_transition(reviewer_role):
    """Only a recruiter may change an application's status. A viewer is
    read-only and any attempt by a viewer to change status is a
    constraint violation."""
    return TRANSITION_PERMISSIONS.get(reviewer_role, {}).get("can_transition", False)


# ---------------------------------------------------------------------------
# Record schema, derived from data-dictionary.csv
# ---------------------------------------------------------------------------
REQUIRED_FIELDS = [
    "application_id",
    "role",
    "status",
    "submitted_date",
    "reviewer_role",
]

SCHEMA = {
    "application_id": {
        "type": "string",
        "required": True,
        "pattern": r"^APPLICATION-\d{4}$",
        "notes": "Synthetic identifier; preserved as text, not parsed as a number.",
    },
    "role": {
        "type": "string",
        "required": True,
        "enum": SUBMITTER_ROLES,
        "notes": "Submitter/application-owner role.",
    },
    "status": {
        "type": "string",
        "required": True,
        "enum": STATES,
        "notes": "Current workflow state of the application.",
    },
    "submitted_date": {
        "type": "string",
        "required": True,
        "notes": (
            "ISO date/time per the data dictionary. The supplied practice "
            "file uses placeholder text ('Submitted Date 1' ... 'Submitted "
            "Date 5') instead of real ISO-8601 values; this is treated as a "
            "known, documented deviation from the data dictionary, not "
            "silently reformatted (see README / Known deviations)."
        ),
    },
    "reviewer_role": {
        "type": "string",
        "required": True,
        "enum": REVIEWER_ROLES,
        "notes": "Role of the person permitted to act on the review.",
    },
}


def is_iso_date(value):
    """Best-effort ISO-8601 check, used only to flag (not silently fix)
    submitted_date values that don't match the data dictionary's stated
    'ISO date/time' meaning."""
    try:
        datetime.fromisoformat(value)
        return True
    except (ValueError, TypeError):
        return False
