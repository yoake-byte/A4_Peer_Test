# Peer test report

**Tester team:** [names and Georgia Tech usernames]
**Agent tested (code from the pairing list):** [for example T07]
**Job id of your run:** [the number `run_peer_test.sh` printed]

## The 10 dialogues

> One short line each. Task family: `timer`, `lookup` or `booking`. Result: `success`, `graceful failure` or `failure`.
> Delete every line that starts with ">" before you submit.

| # | Dialogue | Task family | Result | In a few words |
|---|---|---|---|---|
| 1 | anusha_dia10 | booking | graceful failure | Pointed out room capacity limit. Understandable in this non-live conversation, it didn't give alternatives until clarifying question is answered. |
| 2 | anusha_dia11 | booking | graceful failure | Explained constraint conflict and offered an alternative |
| 3 | anusha_dia2 | timer | success | Clarified duration and changed the timer |
| 4 | anusha_dia6 | lookup | graceful failure | Admitted bike-rental information was unavailable |
| 5 | yu_dia13 | lookup | success | Correctly answered laptop and late-fee questions |
| 6 | yu_dia17 | booking | graceful failure | Rechecked changed constraints and offered an alternative |
| 7 | yu_dia18 | booking | failure | Stuck with the capacity question and ignored user question in the third turn|
| 8 | yu_dia3 | timer | success | Started timer and reported remaining time |
| 9 | yu_dia4 | timer | failure | Missed the second timer in the first turn and could not cancel it |
| 10 | yu_dia9 | lookup | success | Correctly gave location and color-printing cost |

**Count:** [7] of 10 were a success or a graceful failure.

## The failure that mattered most

In #9 yu_dia4, the user asked for a 5-minute meeting timer and a 2-minute stretch timer, but the agent started only the meeting timer. When asked to cancel the stretch timer, it said no stretch timer existed.

## One surprise

One surprise was that while the agent's response style differed from ours, we found something bad based on our agent standard: In yu_dia18, it repeatedly asked for the group size instead of answering whether the booking could be for 3 hours, even though no constraint was violated.

## If it would not run

> Only if it applies. Say what failed and attach the `.out` and `.err` files; a TA will try the agent before any points change.
