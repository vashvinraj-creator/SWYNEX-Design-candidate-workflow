# Candidate Workflow — States, Transitions, Permissions

## States

| State | Meaning | Terminal? |
|---|---|---|
| `pending` | Application submitted, awaiting recruiter review. Start state. | No |
| `open` | Recruiter has started/opened review. | No |
| `closed` | Application closed out (e.g. filled / hired / withdrawn-accepted). | Yes |
| `rejected` | Application declined. Documented for completeness; not present in the 24-row sample, which only contains `pending`, `open`, `closed`. | Yes |

## Transition table

| From | To | Allowed? |
|---|---|---|
| `pending` | `open` | ✅ |
| `pending` | `rejected` | ✅ |
| `pending` | `closed` | ❌ (must pass through `open` first) |
| `open` | `closed` | ✅ |
| `open` | `rejected` | ✅ |
| `open` | `pending` | ✅ (sent back for more info) |
| `closed` | * | ❌ (terminal) |
| `rejected` | * | ❌ (terminal) |

## Role permissions (`reviewer_role`)

| reviewer_role | Can change `status`? |
|---|---|
| `recruiter` | ✅ Yes — may execute any transition in the table above. |
| `viewer` | ❌ No — read-only. Any status change attributed to a `viewer` is a constraint violation. |

Note: `role` (`owner` / `agent` / `requester`) identifies whose application record it is (submitter side) and does **not** by itself gate transitions — only `reviewer_role` does.

## Diagram

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> open : recruiter opens review
    pending --> rejected : recruiter rejects
    open --> closed : recruiter closes (filled)
    open --> rejected : recruiter rejects
    open --> pending : recruiter sends back
    closed --> [*]
    rejected --> [*]

    note right of pending
        viewer: read-only on all states,
        cannot trigger any transition
    end note
```
