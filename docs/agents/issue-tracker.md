# Issue tracker: Local Markdown

Issues and specs for this repo live as markdown files in `.scratch/`, committed with the code. Create them there and not as GitHub issues.
GitHub issues are only an inbox for reports from other people: when one is accepted, write its ticket here and link the issue.

**The repository is public.** Write specs and tickets with synthetic account IDs, names and ARNs. Keep scan results, customer details and
credentials out. Describe an unfixed vulnerability of this product only in general terms, and tell the owner the details in the session.

`ScoutSuite_AWS_Codex_Tasks_Fork.md`, `docs/modernization/ROADMAP.md` and `docs/modernization/IMPROVEMENT_PLAN_2026-12.md` are the backlog
from before this tracker. When you pick up an open item from them, write its spec here and name the item's ID (for example P6-G). Finished
work is still recorded in `MODERNIZATION_PROGRESS.md`.

**PCI work** follows the [programme charter](../../.scratch/pci-programme/spec.md). Every PCI spec, ticket, architecture decision and acceptance
report links it and names the charter requirements it implements. A phase starts only after the owner has reviewed the roadmap and asked for it.

## Conventions

- One feature per directory: `.scratch/<feature-slug>/`
- The spec is `.scratch/<feature-slug>/spec.md`
- Implementation issues are one file per ticket at `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01`, never a single combined tickets file
- Triage state is recorded as a `Status:` line near the top of each issue file (see `triage-labels.md` for the role strings). A finished ticket gets `Status: done`
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## When a skill says "publish to the issue tracker"

Create a new file under `.scratch/<feature-slug>/` (creating the directory if needed).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the issue number directly.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a file with one **child** file per ticket.

- **Map**: `.scratch/<effort>/map.md` (the Notes / Decisions-so-far / Fog body).
- **Child ticket**: `.scratch/<effort>/issues/NN-<slug>.md`, numbered from `01`, with the question in the body. A `Type:` line records the ticket type (`research`/`prototype`/`grilling`/`task`); a `Status:` line records `claimed`/`resolved`.
- **Blocking**: a `Blocked by: NN, NN` line near the top. A ticket is unblocked when every file it lists is `resolved` (or `done` for an implementation ticket).
- **Frontier**: scan `.scratch/<effort>/issues/` for files that are open, unblocked, and unclaimed; first by number wins.
- **Claim**: set `Status: claimed` and save before any work.
- **Resolve**: append the answer under an `## Answer` heading, set `Status: resolved`, then append a context pointer (gist + link) to the map's Decisions-so-far in `map.md`.
