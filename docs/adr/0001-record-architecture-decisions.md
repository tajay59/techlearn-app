# ADR-0001: Record architecture decisions

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built |
| **Date** | 2026-12-15 |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | Documentation index #3 |
| **Related** | TAD, [EngSpec v2](../../TechLearn_EngSpec_v2_final.md) §5 |

## Context

TechLearn's design was written down before the build, in the EngSpec ("all design decisions confirmed"). The build then changed many of those decisions: nine services instead of one application, Kafka, Kong, e-mail over SMTP, per-block styling, a 10-minute lock instead of 30 minutes. The reasons for those changes exist only in the code and in people's memory. New maintainers can't tell a deliberate choice from an accident, and the EngSpec now misleads as often as it helps.

## Options considered

1. **Keep updating the EngSpec.** One document, but it mixes intent with current state, and a decision's history is lost each time it is edited.
2. **Record decisions only in the TAD.** The TAD describes the system as it is; it would grow long, and the reasons behind each choice would be buried.
3. **One short file per decision (ADR).** Each decision keeps its context and its consequences, and a later change gets its own record.

## Decision

Option 3. Each significant decision gets a Markdown file in `docs/adr/`, following the rules and template in [README.md](README.md). The TAD lists all ADRs (section 16) and links to them where they apply.

The EngSpec stays as the record of the original intent. Where an ADR replaces an EngSpec decision, the ADR names the section.

## Consequences

- A pull request that makes a significant change (README, "When to write one") adds or supersedes an ADR. Reviewers check for it.
- ADRs 0002 to 0020 are written after the fact. Their reasons are reconstructed and may be incomplete; they say so.
- Questions like "why do we have Kafka?" get an answer with its trade-offs, so they can be revisited on facts rather than taste.
