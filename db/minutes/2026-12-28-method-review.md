---
title: "What the earlier project's real work says about the method"
status: "closed"
downstream:
  - activities/a-committed-name-stays.md
  - activities/amend-the-first-commit.md
  - activities/measure-the-method.md
  - activities/one-diagram.md
  - activities/proofs-run-at-once.md
  - activities/refuse-an-unlinked-part.md
  - activities/say-how-to-install-mdql.md
  - activities/settle-open-rules.md
  - activities/state-at-any-date.md
  - decisions/a-decision-is-upstream-of-what-it-binds.md
  - decisions/a-group-waits-for-its-parts.md
  - decisions/a-minute-is-upstream-of-what-came-out-of-it.md
  - decisions/acting-links-stay-separate.md
  - decisions/dropped-not-a-sixth-status.md
  - decisions/one-diagram-every-part.md
  - decisions/the-method-is-measured.md
held: "2026-12-28"
created: "2026-12-28T20:02:11"
modified: "2026-12-28T21:11:52"
---

## Discussed

- The earlier project this method came from was read for what its real use has settled. It has not moved to this method: its rows still carry `phase`, `parent`, `activities.goal` and `decisions.components`, and upstream and downstream sit on activities alone and point only at activities. On the method romyko is ahead and there is nothing to bring back. What it has is two months of running: 59 components, 60 activities, 51 decisions, over 600 commits and an overnight agent run.
- The founder settled the diagram: every part, coloured by status. That leaves one chart, because a second over the same parts in the same colours is the same chart. `decisions/one-diagram-every-part.md`, built under `activities/one-diagram.md`.
- The founder asked that a reader be told to install MDQL, both the Rust CLI and the Python wheel. Written into the README and both guides under `activities/say-how-to-install-mdql.md`.
- It measured the commit gate: about 2.5 minutes a landing, so landing and not agent work set the pace, with about 20 landings queued at once. Measured here: `romyko check` 0.1s, `romyko prove` 33.4s, `make check` 18.1s. `prove` starts a pytest for each of ten proofs and so re-runs, slower, what `make check` runs once. The proofs stay shell commands, because that is what lets a part in any language have one; they should run at the same time.
- Its checker refuses a part with no relationships at all. Romyko's does not.
- It built two things romyko has only as proposed rows: row history read from git (`measurement/history.py`, 48 lines, `git log -p -- db/` into events) and DORA over those events with Wilson intervals and stated censoring. Behind the second is a decision romyko has no equivalent of: the method's own claim is wrong if work undone within 30 days has not fallen after three months.
- Its duplicate work is measured: four duplicates in about 75 finder runs, because nothing stops two agents walking the same ground. That is the case for `components/claims.md`, which it does not solve either.
- LikeC4 was left alone. It needs npm, `node_modules` and a Makefile that strips five API keys so it does not start a billed chat. Mermaid draws on GitHub with none of that.
- The founder said yes to all three of the questions this reading left open, and all three were built in the same session.
- The gate went from about 52 seconds to about 19. `prove` now runs every proof at once, and `make check` no longer runs the suite a second time: every test file is some part's proof, which a test now holds to.
- Running the proofs at once broke them first. Failure was read from a proof's output, and the guide's own proof is `grep -q`, which says nothing when it fails, so a silent failure read as a pass. A proof now reports None when it passed, and a test covers the silent case.
- The checker refuses a part joined to nothing. Six parts of this repository were joined to nothing and now say how they connect; a fresh project already passed.
- `romyko state` and `romyko measure` read the history from git. Nothing is stored: the same window recomputed later gives the same answer, so a stored figure would only be a second source that can disagree.
- The work was committed and pushed. The repository went up private, because the rows named the earlier project. The founder then settled `decisions/other-projects-go-unnamed.md`: the findings stay, the name goes, and it goes from the commits as well. This minute was renamed and the only commit rewritten, so no commit ever held the name.

## Open questions

- The repository now has commits, so `romyko measure` has a sample. It still has no rates: one commit is one instant, so no activity has a span and nothing has stood for the thirty days the stability figures need. Time, not more commits, is what it wants.
- Lead time counts a row written as closed in one edit as censored rather than fast. Most rows here are written that way.
- `romyko rename` refused a closed row, but setting it back to open, renaming it and closing it again did the same thing with the tool's blessing. This minute was renamed through that hole. Settled under `activities/a-committed-name-stays.md`: the refusal now reads git rather than a status, so an activity a commit names keeps its name whatever the row says, and a closed row no commit names can be renamed, because nothing outside db/ cites it.
- A force-push left the commit it replaced on the remote, reachable by its id; the probe that proved it is in the session. The founder granted the scope, the repository was deleted and recreated, and the same probe now answers "not our ref". It is public.
- The gate could not tell an amendment of the first commit from the second commit after it. Both see the activity closed at HEAD and no HEAD~1, and the gate read both as closed before this commit, so the README's promise that the closing commit can be amended did not hold for the first one. Rewriting it named only the activity that did the rewriting. Settled under `activities/amend-the-first-commit.md`: a commit that is not there closed nothing, so a missing HEAD~1 now answers no. The second commit of a repository may name what the first one closed, which is the same window every other commit gets.
- The five rules assumed while building are settled, each as its own decision, under `activities/settle-open-rules.md`.
- Four of those five carry no Why. A reason is never invented, and theirs were never stated; only the group rule had one on record, in the first session's minutes. The rules hold, but an agent meeting an edge case has the rule and no reason to read it by.
- An agent can still edit a row out of proposed by hand, and `git commit --no-verify` skips both hooks. Both have a proposed activity.
- The package is not published, so a project installs it from this folder.
