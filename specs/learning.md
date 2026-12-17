# Private, portable practice

## Why

When a coding assistant helps solve a problem, I want to check what I can
still explain and apply. I need to change assistants without losing a lesson,
and update the software without moving my history between machines.

## What

A learner predicts an outcome, explains why and applies the idea elsewhere.
The tutor records a short assessment and an open question. The learner can
inspect their map, retry an attempt, and return later for independent recall.

## Acceptance criteria

- Unsafe storage inside a checkout, linked databases and stale answers are rejected.
- A release contains only reviewed public files. It excludes local progress, keys,
  credentials, Git metadata and untracked files.
- Two independent installations can use the same release with different histories.
  Replacing the engine keeps a learner's current question.
- Local coding clients can resume each other's turns. A text-only client can
  suggest one assessment, which the learner reviews before saving.
- The private map distinguishes demonstrations from untested or suggested topics.
  Future review questions stay hidden. Access requires a temporary local link.
- A separate, explicit update check can identify a newer release without reading
  lesson data. A changed or unsigned package fails signature verification.
- Lessons work without a hosted Atlas account, Git or Internet access from Atlas.

## Out of scope

Cloud sync, access to project files, credential management, automated installation,
background network checks, and direct AI provider connections.
