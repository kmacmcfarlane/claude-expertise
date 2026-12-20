# Creating a second source of truth needs a good justification

## Statement

Do not create a second source of truth for a fact unless a named reason makes it worth the
cost; when one is justified, it carries a named original, a way to keep or check it in
sync, and a rule for which copy wins when they disagree.

## What it covers

A **source of truth** is the place a fact is authoritatively held: the record that is
updated when the fact changes and that everything else should agree with.

A **second source of truth** is any other place the same fact is held in a form that can
change, or fail to change, independently of the original, and so can drift from it.
Examples:

- a copy of data in another store, file or service;
- a cache of a computed or fetched value;
- a mirror or replica of a repository, dataset or document;
- a constant, list or configuration value duplicated in several files;
- a rule, convention or explanation restated in a second document, comment or prompt;
- a hand-written schema, type or client that repeats what another definition already says;
- a derived artifact (generated code, a built index, a summary) checked in beside its input.

Not every repetition is a second source of truth. Two values that are equal by
coincidence, and would change for different reasons, are two facts, not one fact held
twice; merging them couples things that should stay apart. A pointer or link to the
original is not a second source: it holds no copy of the fact.

## Basis

- **Drift.** Two places that hold one fact will disagree as soon as one is updated and the
  other is not. Nothing in the copy itself signals that it is stale, so readers act on
  wrong information without knowing it.
- **Divergence becomes ambiguity.** Once the copies differ, a reader cannot tell which is
  right without going back to some authority. If no copy is named as the original, there
  is no authority, and the disagreement has to be resolved by investigation each time.
- **Update burden.** Every change to the fact must be made in every copy, by someone who
  knows all the copies exist. That cost recurs for the life of the copy, and the
  knowledge of where the copies are is itself easy to lose.
- **Restatement loses meaning.** A rule restated in other words tends to lose qualifiers,
  scope and exceptions, so the copy says something subtly different from the original
  even on the day it is written.

The same idea appears as the DRY principle in Hunt and Thomas's *The Pragmatic
Programmer*: "Every piece of knowledge must have a single, unambiguous, authoritative
representation within a system"
([Wikipedia, Don't repeat yourself](https://en.wikipedia.org/wiki/Don%27t_repeat_yourself)).
The difficulty of keeping copies correct is the subject of the saying attributed to Phil
Karlton, "There are only two hard things in Computer Science: cache invalidation and
naming things" ([Martin Fowler, TwoHardThings](https://martinfowler.com/bliki/TwoHardThings.html)).

## Scope

Any fact a system, codebase or body of documentation holds: data, configuration,
constants, schemas and types, rules and conventions, and instructions written for people
or agents. It applies when creating a copy, and when reviewing a change that creates one.

## When it does not apply: justifications

A second source of truth is worth its cost when a reason like one of these holds and is
stated:

- **Performance.** Reading the original is too slow or too costly for the access pattern,
  so a cache, index, denormalised copy or precomputed value serves reads.
- **Availability and resilience.** The copy must be readable when the original is not: a
  replica, a backup, an offline copy, a vendored dependency.
- **Decoupling across an ownership boundary.** Another team, service or repository should
  not depend on the original's internals or release schedule, so it keeps its own copy
  and takes changes on its own terms.
- **A stable published snapshot.** Consumers need a fixed version that does not move when
  the original does: a release, a published API document, a pinned dataset, an audit
  record. Here divergence over time is the point.
- **A different audience or form.** The fact must appear where its readers are, in a form
  the original cannot take, and a link is not enough; for example a short summary at the
  point of use. Keep it as short as the purpose allows, so there is less to drift; for a
  rule, the summary item in the restated-rule list below says what a summary must carry.
- **The tooling requires it.** A format or tool must have the value in its own place and
  cannot reference the original.

A justified second source still carries:

1. **A named original.** The copy says, or its surroundings make plain, where the fact is
   authoritatively held.
2. **A sync or a check.** Either it is generated or refreshed from the original
   (a build step, invalidation, replication), or a check fails when they disagree (a
   test, a lint, a review step). A copy with neither will drift unnoticed.
3. **A rule for which wins.** When the two disagree, the original wins, unless the copy is
   a deliberate snapshot, in which case the snapshot is right for its version and the
   original is right for the present.

A rule can be restated in one of two ways:

- **In full**, for readers to follow in place of the original. The restatement keeps
  every scope-bearing noun, restriction and exception of the original; if it cannot,
  write a summary or point to the original instead.
- **As a summary**, for readers to recognise when the original applies. A summary may
  leave parts of the rule out, but it says it is a summary, and like every justified copy
  it carries the three things above: it points to the original, it is checked by being
  reviewed against the original whenever the original changes, and it says the original
  wins where they differ. What it does state, it never states more broadly than the
  original: it does not drop a scope-bearing noun or a restriction from a part it keeps,
  so "the reviewer may approve its own fix" never becomes "anyone may approve a fix"; and
  it does not drop an exception from a part it keeps when that would widen the part, as a
  prohibition stated without its exception forbids more than the original does, so
  "never commit generated files, except the lockfile" never becomes "never commit
  generated files".

## In practice

When a change adds a copy, a cache, a mirror, a duplicated constant or a restated rule:

- Ask what the original is and why a pointer, import, reference or generated value
  would not do.
- If the answer is one of the justifications above, check that the three things a
  justified copy carries are present. If one is missing, add it or drop the copy.
- If there is no such answer, replace the copy with a reference to the original.
- When you find two sources that already disagree, do not just fix the value: name the
  original, make the other derive from or point to it, or add the check that would have
  caught the drift.
