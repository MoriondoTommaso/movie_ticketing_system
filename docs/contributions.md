# T01 — Contributions and contract review

14 November 2026. Submission: **23 November 2026**.
This is a review ledger, not an assertion that students performed generated work.

## Named responsibilities

| Member | Responsibility | T01 review scope |
|---|---|---|
| Tommaso | Core/contracts, schema, screening and booking services | ER keys, lifecycle, transactions, lock ordering |
| Eleonora | Runtime, interval rules, seeds, CLI integration, verification | Connections, clocks, fixtures, adapter contracts; T01 reviewer |
| Alessandro | Identity/payment lifecycle | Principal trust, credentials, ownership and active-state rules |
| Deniz | Analytics/five-query artifact | Query bindings, report types, zero-sale policy and numeric oracles |
| Bianca | Pricing, documentation, submission administration | Anniversary/rounding boundaries, assumptions and delivery records |

## Actual work recorded

- User completed the policy/design interview on 14 November; decisions are
  recorded in SPEC §12 and tasks/plan.md.
- Coding assistant drafted assumptions.md, contracts.md, fixtures.md and this
  review record for T01. No runtime implementation, database setup or student
  approval is claimed.

## Required joint review — T01-r1

Review SPEC §§4–7 and SC1–SC13 against all three design documents. Record a
review reference, date and requested amendments for each person, then freeze
the accepted revision. Silence, generated names and automated checks are not signoff.

| Reviewer | State | Review reference/date |
|---|---|---|
| Tommaso | Pending | — |
| Eleonora | Pending | — |
| Alessandro | Pending | — |
| Deniz | Pending | — |
| Bianca | Pending | — |

At T01, the proposed gate was: until it passes, contracts remain draft and dependent
implementation tasks are not ready. Subsequent schema/contract changes require
affected-owner agreement and updated tests/evidence.

## Verification record

T01 uses documentation review and whitespace/consistency checks, not application
TDD: no executable behavior is changed. Build/lint/type tooling belongs to T02.
The PR/ledger records commands and actual results; live MySQL and future feature
tests are not claimed by this task.

## Handover evidence (T27)

Assignments above describe responsibilities, not verified authorship or
attendance. The repository records the following attributable references;
a commit or PR record does not establish who performed unrecorded work.

| Member | Recorded work | Cross-review evidence |
|---|---|---|
| Tommaso | Schema and lifecycle delivery, [PR #47](https://github.com/MoriondoTommaso/movie_ticketing_system/pull/47) | Pending owner reference |
| Eleonora | Final conceptual ER diagram, [PR #50](https://github.com/MoriondoTommaso/movie_ticketing_system/pull/50) | Pending owner reference |
| Alessandro | Identity/payment assignment; completed-work reference pending | Pending owner reference |
| Deniz | Analytics/query assignment; completed-work reference pending | Pending owner reference |
| Bianca | Pricing/documentation assignment; completed-work reference pending | Pending owner reference |

For each pending entry, the owner should provide a commit, PR, or artifact for
their work and a review link or dated review note identifying what they
checked. See [demo-script.md](demo-script.md) for proposed cross-lane rehearsal
topics. Those topics are not evidence of a completed review or rehearsal.

## T29 submission record

The confirmed submission target was **23 November 2026** (SPEC §12).
The actual submission date is not recorded. Individual ownership and
contribution confirmation were excluded from the T29 closeout at the user's
direction; this record does not attest to individual contributions.
