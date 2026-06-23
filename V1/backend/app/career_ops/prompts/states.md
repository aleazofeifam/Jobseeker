# Application States

Source of truth for application status. In V1 these map onto the Kanban stages.

## State Machine

| State | Description | Can Transition To |
|---|---|---|
| Evaluated | JD scored, no action yet | Resume Ready, Skipped |
| Resume Ready | Resume tailored for this role | Applied, Skipped |
| Applied | Application submitted | Responded, Interview, Rejected, Withdrawn |
| Responded | Company sent a response | Interview, Rejected |
| Interview | Interview scheduled or in progress | Offer, Rejected, Withdrawn |
| Offer | Received an offer | Accepted, Withdrawn |
| Accepted | Accepted the offer | (terminal) |
| Rejected | Application rejected at any stage | (terminal) |
| Withdrawn | You withdrew from the process | (terminal) |
| Skipped | Decided not to apply after evaluation | (terminal) |

## V1 Kanban mapping

| Career Ops state | V1 Kanban slug |
|---|---|
| Evaluated | interested |
| Resume Ready | saved |
| Applied | applied |
| Responded | recruiter-contacted |
| Interview | interviewing |
| Offer | offer |
| Rejected | rejected |
| Skipped | not-relevant |
| Withdrawn / Accepted | archived |

## Rules

1. The status must contain EXACTLY one of these values.
2. Withdrawn can be reached from any non-terminal state.
3. Only update status with user confirmation.
