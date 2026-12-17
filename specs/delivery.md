# Message delivery lab

## Why

A tutor can accept an incorrect prediction. Learners need a way to test
their reasoning against an observable result and inspect what went wrong.

## What

Predict the number of committed writes in two runs of a message queue.
Only the first acknowledgement changes. Try both before seeing either
trace. Explain the difference, then apply the idea in a new setting.

## Acceptance criteria

- Before submission, neither expected counts nor traces are shown. Invalid
  counts, a stale turn or a tutor's attempt to skip the check record nothing.
- A run commits one row per delivery. A lost acknowledgement puts the
  message at the back of the queue once. The second run must have one more
  write than the first, with the original message ID on the last row.
- A miss preserves both predictions and offers another pair. A match opens
  a separate explanation. A failed explanation cannot pass that stage.
- A learner can switch clients mid-lesson, review any submitted trace in
  order and replay it without adding grades. Existing lessons keep their
  current questions and schedules.
- The default dashboard remains read-only. In interactive mode only the
  authorized local browser may submit counts for an open prediction.

## Out of scope

Running learner code, connecting to real queues, public grading services,
and inferring understanding from a matching number.
