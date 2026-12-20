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

| Principle | Read it when | Reference |
|---|---|---|
| Creating a second source of truth needs a good justification | a change copies, caches, mirrors or restates something already held elsewhere | `references/second-source-of-truth.md` |

The "Read it when" column is a pointer for choosing a file, not the principle; where it
and the reference file differ, the reference file wins.

### Adding a principle

Each principle gets one file, `references/<short-name>.md`, and one row in the table
above; the row says when to read the file, not what the principle says. A principle file
has these sections, in this order:

- **Statement**: the principle in one sentence.
- **What it covers**: the terms it uses, defined, with examples.
- **Basis**: why it holds; cite only sources actually read, with a URL.
- **Scope**: where it applies.
- **When it does not apply**: exceptions and justifications, each with what a justified
  case must carry.
- **In practice**: how to check a design or change against it.

State each principle once, in its file. Anything else that needs it points to the file
rather than restating it (this is the second-source principle applied to this skill).

## Example

A change adds `MAX_UPLOAD_MB = 25` to a web client's form validation; the server's
configuration already holds the upload limit, also 25.

1. **Find.** The client now holds a fact the server config already holds, so the
   second-source principle governs; read `references/second-source-of-truth.md`.
2. **Scope.** A constant duplicated across files is inside it. It is one fact, not two
   values equal by coincidence: both are the server's upload limit and change together.
3. **Exceptions.** Checking in the browser saves uploading a large file only to have it
   rejected, but that needs the value in the client, not a second copy of it: the client
   can read the limit from the server at load time, or from a constant generated from the
   server config. No justification fits. Had the build had no way to get the value, "the
   tooling requires it" would fit, and the copy could stay, carrying a comment naming the
   server config as the original, a test that fails when the two differ, and the rule
   that the server wins.
4. **Recommend.** Advise dropping the copy for one of those, naming the principle and the
   cost it predicts here: when the server limit is raised, the client keeps rejecting
   files the server would accept.
5. **None fits.** Not reached here. Had the question been the colour of the upload
   button, no principle here would govern it, and the advice would say so.

## Platform skills

Platform-specific practices (Go, TypeScript, Vue, shell, Python) will live in their own
skills in this plugin. They defer to this core skill: a platform skill adds how a
principle plays out on its platform and points back here for the principle itself, never
restating or overriding it.
