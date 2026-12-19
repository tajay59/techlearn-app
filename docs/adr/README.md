# Architecture Decision Records

An architecture decision record (ADR) is a short file that records one significant design decision: the situation that called for it, the options considered, what was decided, and what follows from it. TechLearn's ADRs live in this folder, one file per decision.

**The list of all ADRs, with their status, is in the TAD, section 16.** How the parts fit together is in the TAD itself.

## When to write one

Write an ADR, in the same pull request as the change, when a change:

- is hard or expensive to reverse (data format, storage, a new service, a protocol);
- affects more than one service, or the deployment;
- changes a security property (who can do what, how tokens or secrets work);
- adds, replaces or removes a technology (library, server, image).

Bug fixes and changes inside one component don't need one.

## Rules

- Files are named `NNNN-short-title.md` and numbered in order. Numbers are never reused or changed.
- An accepted ADR is not rewritten. To change a decision, write a new ADR and set the old one's status to "Superseded by ADR-NNNN". Fixing typos, links or the implementation status is fine.
- ADRs 0002 to 0020 record decisions taken while TechLearn was built, before its git history starts (2026-12-15). Their reasons were reconstructed from the code, the [EngSpec](../../TechLearn_EngSpec_v2_final.md) and the commit messages, and each says so.

## Status

| Status | Meaning |
|---|---|
| **Proposed** | Written up and awaiting a decision |
| **Accepted** | Decided; this is how TechLearn is or will be built |
| **Superseded** | Replaced by a later ADR, which is named |
| **Rejected** | Considered and not adopted; kept so the question isn't reopened without new facts |

Each ADR also states its **implementation**: Built, Partly built or Not built.

## Template

Copy this into `NNNN-short-title.md`:

```markdown
# ADR-NNNN: Title in sentence case

| | |
|---|---|
| **Status** | Proposed |
| **Implementation** | Not built |
| **Date** | YYYY-MM-DD |
| **Deciders** | Names or roles |
| **Requirements** | PRD and TRD IDs this decision serves |
| **Related** | Other ADRs, EngSpec sections, code |

## Context

The situation and the forces at play: what must be true, what hurts today, what constrains the choice. Facts, not the answer.

## Options considered

1. **Option A.** What it is; its main advantages and drawbacks.
2. **Option B.** …

## Decision

What was decided, stated plainly enough to check the code against it.

## Consequences

What becomes easier or harder. Include the costs and the risks, and what has to happen next.
```
