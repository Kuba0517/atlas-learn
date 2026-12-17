# Atlas Learn roadmap

**Can I make the same engineering decision a week later, in a different
system, without hints?** Each release should make that question easier
to answer. The order below is a proposal. Release gates describe what
needs to work before each version ships.

## Available now

| Version | What you can do | What the record means |
|---|---|---|
| [0.1 · Private lessons](specs/learning.md) | Predict, explain and transfer a decision. Switch assistants or inspect the map. | A tutor accepted an answer in that context. |
| [0.2 · Daily practice](specs/daily-practice.md) | Run `next` and try a fresh scenario before opening past feedback. Check the latest delayed result in Activity. | A lesson can have an initial pass and a later miss. Pending means we have no delayed evidence yet. |

### Try the loop

Practice a request that times out after the server saves a change. Explain
what a retry could do. Apply the idea to a queue that redelivers a message.
Come back two days later in a fresh session and try the next question.
After a pass, return in seven days and then in another 21. A miss restarts
the two-day interval. Keep the scenarios fictional.

## Next · 0.3 · Check predictions against an execution trace

The tutor can accept a confident mistake. Start with one offline exercise
about message delivery. Predict the number of writes before revealing the
event sequence and its computed result. Then explain which event mattered.

- Record the checked prediction and the tutor’s assessment of the explanation
  separately. A correct number with a wrong explanation still needs practice.
- Include two cases that differ by one event. The expected count must change.
  Keep the event order available after the attempt so a learner can dispute a grade.
- **Release gate.** Identical cases replay identically across clients. A wrong
  prediction cannot pass via a tutor override. No arbitrary code execution.

## Then · 0.4 · Find recurring mistakes across lessons

A learner may handle retries in one context and miss them in another.
Let them link those attempts under one concept and open a practice question
in a third context. Show the exact dated attempts behind the suggestion.

- **Release gate.** A learner can correct a mistaken link without losing
  history. Suggested topics never count as passes. Unrelated lessons with
  similar names stay separate unless the learner links them.

## Later · Decide whether scheduling needs to change

Keep the fixed intervals as a baseline. Measure the first independent
attempt in each delay range, separating tutor grades from checked outcomes.
Show the elapsed days, numerator, denominator and unanswered reviews.
Retries must never overwrite that first result.

**Decision gate.** Compare a proposed schedule with the baseline on unseen
cases at comparable delays and practice time. Keep the baseline if evidence
is sparse or the new approach only improves immediate repeats. Current
Activity counts show the latest result and cannot establish learning gains.

## Release checks

- Keep work and personal histories separate. No repository ingestion,
  telemetry, cloud account or transfer of records between machines.
- Verify the signed package with the previous release. Reopen a copy of
  existing lessons and check the pending question, history and dates.
- Test the local command, assistant handoff and dashboard against the same
  turns. Report which clients were actually exercised in release notes.
