---
name: software-practices
description: Well-founded beliefs, values and principles that guide software development, each stated with its basis, its scope and when it does not apply. Use when designing or reviewing a change and a judgement call turns on a general principle, such as whether to copy, cache, mirror or restate something that already exists elsewhere, or when the user asks "is this a good practice", "should we duplicate this", "is a second source of truth justified", "what principle applies here", or asks for the reasoning behind a design rule.
---

# Software practices

This skill holds principles for software development that are **well-founded**: each one
states why it holds (its basis), where it applies (its scope), and when it does not apply.
A principle here is a default with reasons, not a law. Apply it by its reasons: when a
case falls outside its scope or matches one of its exceptions, say so and decide on the
merits.

## How to apply a principle

1. Find the principle that governs the decision in the index below and read its
   reference file before advising.
2. Check the scope: does the case fall inside it? If not, the principle is silent; do
   not stretch it.
3. Check the stated exceptions and justifications. If one fits, name it, and carry what
   the principle says a justified exception must carry.
4. When you recommend against a design on a principle's grounds, name the principle and
   the specific cost it predicts for this case, not the principle alone.
5. When no principle here fits, reason from first principles and say that none applied.

## Principles

| Principle | In short | Reference |
|---|---|---|
| Creating a second source of truth needs a good justification | Every copy of a fact can drift from its original; make one only for a named reason, and give it a named original, a sync or check, and a rule for which wins | `references/second-source-of-truth.md` |

### Adding a principle

Each principle gets one file, `references/<short-name>.md`, and one row in the table
above. A principle file has these sections, in this order:

- **Statement**: the principle in one sentence.
- **What it covers**: the terms it uses, defined, with examples.
- **Basis**: why it holds; cite only sources actually read, with a URL.
- **Scope**: where it applies.
- **When it does not apply**: exceptions and justifications, each with what a justified
  case must carry.
- **In practice**: how to check a design or change against it.

State each principle once, in its file. Anything else that needs it points to the file
rather than restating it (this is the second-source principle applied to this skill).

## Platform skills

Platform-specific practices (Go, TypeScript, Vue, shell, Python) will live in their own
skills in this plugin. They defer to this core skill: a platform skill adds how a
principle plays out on its platform and points back here for the principle itself, never
restating or overriding it.
