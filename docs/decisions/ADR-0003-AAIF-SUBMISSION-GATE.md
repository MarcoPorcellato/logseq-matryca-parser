---
type: ArchitectureDecisionRecord
title: ADR-0003 AAIF submission gate
description: Evidence-based NO-GO decision for AAIF submission while governance, adoption, legal, and externally verified assurance prerequisites remain incomplete.
status: stable
classification: active
audience: maintainers
owner: logseq-matryca-parser
authority: source_repository
execution_mode: reviewed
last_verified: 2026-12-20
verified: 2026-12-20
stale_after: 2027-03-20
okf_profile: matryca_okf_inspired_quality
okf_spec_version: null
supersedes: null
superseded_by: null
---

# ADR-0003: AAIF submission gate

The 2026-11-14 source review retains the NO-GO and reconsideration gate; it
does not establish current legal, adoption, sponsorship or external qualification.

On 2026-12-20 the [maintainer list](../../MAINTAINERS.md) still named one
maintainer. The [release evidence policy](../reference/DEPENDENCY_LICENSE_POLICY.md)
and [published v1.11.4 release](https://github.com/MarcoPorcellato/logseq-matryca-parser/releases/tag/v1.11.4)
are relevant to the release gate. Publication alone cannot satisfy
the dossier below. This review did not verify live repository protections,
independent oversight, adoption, sponsorship or legal terms.

## Status and decision

Accepted — **NO-GO for submission; continue AAIF-aligned repository hardening
without claiming membership, certification, sponsorship, or official OKF
conformance**.

## Evidence behind the 2026-08-19 decision

The repository has a credible technical foundation, a public permissive
license, automated tests and releases, contributor guidance, a roadmap, and an
agent-facing contract. Submission is still premature because current evidence
does not prove:

- a second active maintainer or independent security/release reviewer;
- multi-organization maintainership or broad production adoption;
- a Technical Committee sponsor or completed proposal discussion;
- a completed legal review of contribution, trademark, charter, sponsorship,
  and infrastructure commitments;
- live GitHub security/ruleset settings from an authenticated current receipt;
- a successful real release carrying the new GitHub attestations, SBOM, and
  license inventory;
- official OKF v0.2 conformance—the dated source audit had 38 findings; a
  current count requires a fresh exact-source audit.

These are the evidence gaps at the decision checkpoint, not a claim that every
item remains unfulfilled today. Current receipts and a new decision are needed
before changing the NO-GO.

## Reconsideration gate

The maintainer may move from **defer** to **discuss sponsor** only when a dated
dossier contains:

1. current public `main`, ruleset, Actions-permission, security-feature,
   issue/PR/project, and release receipts;
2. six months of privacy-preserving community-health evidence;
3. at least one independent maintainer with accepted responsibilities and a
   demonstrated review path;
4. permissioned integration/adoption evidence with versions and limitations;
5. a completed dependency/license inventory and successful release artifact
   verification;
6. a legal review outcome for the exact AAIF lifecycle and submission terms;
7. a completed requirement matrix with links to evidence, not aspirations.

Moving from **discuss sponsor** to **submit** requires a new explicit maintainer
authorization after sponsor and legal review. No agent, workflow, roadmap item,
or repository document may submit a project or accept external terms.

## Consequences

- AAIF alignment remains a useful engineering lens, not a marketing badge.
- Protocol adapters remain optional and gated by their own threat model and
  conformance tests.
- Missing adoption, reviewer, and legal evidence stays visible rather than
  being inferred from stars, downloads, or local files.
- This decision is revisited by evidence, not by a calendar deadline alone.
