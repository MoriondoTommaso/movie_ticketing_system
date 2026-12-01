# T01 — Contributions and contract review

14 November 2026. Submission: **6 December 2026**.

The final division of work and the cross-reviews are recorded in the README
[Team contributions](../README.md#team-contributions) section.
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

## Joint review — T01-r1

The T01 review covered SPEC §§4–7 and SC1–SC13 against the three design
documents. Who reviewed whom is recorded in the README
[Team contributions](../README.md#team-contributions) section.

## Verification record

T01 uses documentation review and whitespace/consistency checks, not application
TDD: no executable behavior is changed. Build/lint/type tooling belongs to T02.
The PR/ledger records commands and actual results; live MySQL and future feature
tests are not claimed by this task.

## Handover and submission record (T27, T29)

Individual contributions and cross-reviews are recorded in the README
[Team contributions](../README.md#team-contributions) section, following the task
plan in [tasks/assignments.md](../tasks/assignments.md). Attributable pull
requests include [PR #47](https://github.com/MoriondoTommaso/movie_ticketing_system/pull/47)
(schema and lifecycle) and [PR #50](https://github.com/MoriondoTommaso/movie_ticketing_system/pull/50)
(conceptual ER diagram). The project is submitted on **6 December 2026**.
