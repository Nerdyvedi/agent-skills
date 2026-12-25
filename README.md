# Replit Engineering Agent Skills

A standalone collection of 20 customer-facing Agent Skills covering the software engineering lifecycle in Replit—from scoping tickets and aligning decisions to parallel implementation, runtime verification, visual walkthroughs, and merge-readiness audits.

Every skill is:
- **Standalone:** Install all 20 skills or pick just one—no skill requires sibling skills to work.
- **Provider-neutral:** Works with GitHub, GitLab, or Bitbucket, and with Linear, Jira, GitHub Issues, GitLab Issues, or local Markdown fallbacks in `.scratch/`.
- **Replit-native:** Designed for both standard Replit projects and connected sandboxes, using live previews, local test databases, subagents, and file presentation.
- **Human-in-the-loop:** Pull requests open as drafts, external tickets require explicit preview approval before creation, and merge-readiness checks are strictly read-only.

## Skill Catalog

### Plan: Align on the Work
| Skill | Purpose |
| --- | --- |
| [`ticket-to-plan`](skills/ticket-to-plan/SKILL.md) | Inspect the codebase first, surface only genuine unresolved unknowns in one compact batch, and write a concise single-PR implementation plan. |
| [`align-decisions`](skills/align-decisions/SKILL.md) | Draft a decision brief and track explicit human sign-off from each required domain owner before high-blast-radius work proceeds. |
| [`technical-research`](skills/technical-research/SKILL.md) | Run an evidence-backed technical spike against primary docs, source code, or small probes and write a decision memo in `.scratch/`. |
| [`prototype`](skills/prototype/SKILL.md) | Build a fast, disposable, previewable spike in Replit with clearly labeled mock data to validate one risky UX or technical assumption. |
| [`architecture-design`](skills/architecture-design/SKILL.md) | Compare 2–3 concrete architectural options with explicit interface boundaries, tradeoffs, and a before/after diagram before writing code. |
| [`glossary-and-decisions`](skills/glossary-and-decisions/SKILL.md) | Maintain a flat `GLOSSARY.md` domain table and concise Architecture Decision Records under `docs/adr/`. |

### Plan: Break Down the Work
| Skill | Purpose |
| --- | --- |
| [`choose-planning-depth`](skills/choose-planning-depth/SKILL.md) | Assess scope, reversibility, uncertainty, and stakeholders to recommend the lightest safe planning depth and one concrete next step. |
| [`staged-planning`](skills/staged-planning/SKILL.md) | Maintain a living multi-session milestone plan with sequenced phases, entry/exit criteria, and session handoff checkpoints. |
| [`change-contract`](skills/change-contract/SKILL.md) | Author a one-page, versioned Change Contract in `docs/change-contracts/` pairing observable requirements (**Agreement**) with exact runnable checks (**Proof**). |
| [`plan-to-tickets`](skills/plan-to-tickets/SKILL.md) | Break an approved plan or Change Contract into dependency-ordered, independently shippable tasks, preview for approval, and publish to your tracker or `.scratch/`. |

### Build & Debug
| Skill | Purpose |
| --- | --- |
| [`implement-ticket`](skills/implement-ticket/SKILL.md) | Execute a single scoped ticket end to end: read repo rules, build in small commits, verify locally, self-review, and open a draft PR. |
| [`implement-parallel`](skills/implement-parallel/SKILL.md) | Partition independent tasks by file ownership, run isolated Replit subagents in separate git worktrees, integrate onto one branch, verify, and open a draft PR. |
| [`diagnose-bug`](skills/diagnose-bug/SKILL.md) | Establish a reliable reproduction, test ranked hypotheses, and prove root cause with runtime evidence before editing production code. |
| [`performance-engineering`](skills/performance-engineering/SKILL.md) | Establish a reproducible baseline, profile the bottleneck, make a targeted optimization, and verify before/after performance and correctness. |

### Test
| Skill | Purpose |
| --- | --- |
| [`verify-change`](skills/verify-change/SKILL.md) | Run the application locally in Replit, exercise acceptance scenarios against real entry points (UI, API, CLI), and report structured Pass/Fail/Blocked/Unrun evidence. |
| [`tdd`](skills/tdd/SKILL.md) | Practice fast red-green-refactor cycles testing public behavior against real local databases/services while restricting mocks to external boundaries. |
| [`capture-ui-screenshots`](skills/capture-ui-screenshots/SKILL.md) | Capture real browser screenshots of UI changes, optionally highlight regions with [`scripts/annotate.py`](skills/capture-ui-screenshots/scripts/annotate.py), and prepare them for PR review. |

### Review
| Skill | Purpose |
| --- | --- |
| [`code-review`](skills/code-review/SKILL.md) | Run a read-only, risk-tiered diff review across correctness, security, tests, and maintainability with exact file/line references. |
| [`review-visually`](skills/review-visually/SKILL.md) | Generate a self-contained HTML walkthrough (using [`references/template.html`](skills/review-visually/references/template.html)) with TL;DR, inline SVG before/after diagrams, and verification evidence. |
| [`merge-readiness`](skills/merge-readiness/SKILL.md) | Run a strictly read-only 7-point merge-readiness audit pinned to the exact PR head commit SHA so a human can decide whether to merge. |

## Setup in Replit

1. Compress each skill folder you want from `skills/` into its own `.zip` (one skill per `.zip`, with `SKILL.md` at the root plus any bundled `scripts/` or `references/`), or import directly from this repository's URL once public.
2. In Replit, open **Workspace Settings → Customization → Skills → Create skill → Upload**.
3. Upload the individual skill `.zip` files you want one by one (Replit imports one skill per `.zip`).
4. In each target repository you work on, add an `AGENTS.md` (or `replit.md`) using [`AGENTS.md.example`](AGENTS.md.example) as a starter, and add `.scratch/` to `.gitignore`.

## Repository Files Used by These Skills

Uploading skills to Workspace Settings does not create these files automatically—they live inside whichever target repository or Replit project is active when a skill runs. Except for `AGENTS.md` and `.gitignore`, the skills create them lazily on first use (or present outputs directly when no repository is connected).

| Path | Committed to Git? | Purpose |
| --- | --- | --- |
| `AGENTS.md` / `replit.md` | Yes | Repository-specific setup, lint/typecheck/test commands, architecture rules, and conventions read automatically before planning or coding. Start from [`AGENTS.md.example`](AGENTS.md.example). |
| `GLOSSARY.md` | Yes | Flat table mapping shared domain terms to code pointers (`Term \| Meaning \| Do not confuse with \| Code pointer`). |
| `docs/adr/` | Yes | Numbered Architecture Decision Records (`0001-<slug>.md`) capturing durable, hard-to-reverse technical tradeoffs. |
| `docs/change-contracts/` | Yes | One-page, versioned Change Contracts pairing observable **Agreement** items with runnable **Proof** checks. |
| `docs/plans/` & `docs/decisions/` | Yes (when no tracker) | Durable local fallback for multi-session milestone plans (`staged-planning`) and domain-owner decision briefs (`align-decisions`) when no external issue tracker is connected. |
| `.scratch/` | No (gitignore) | Single-session ephemeral scratch (does not survive sandbox resets): research memos, local single-session plans/tickets, disposable prototypes, UI screenshots, and visual HTML walkthroughs. |

## Customizing for Your Team

- **Add your commands to `AGENTS.md`:** The skills read exact lint, typecheck, test, and dev-server commands from `AGENTS.md` or `replit.md` so you do not have to repeat them in prompts.
- **Keep only what you use:** Start with 3–5 high-value skills (for example, `ticket-to-plan`, `implement-ticket`, `verify-change`, `code-review`, and `merge-readiness`) and add more as your workflow matures.
- **Adapt guardrails to your org:** Edit any skill's **Operating Rules** section to match your team's branching model, required reviewers, or compliance checks.
