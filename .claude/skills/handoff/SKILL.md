---
name: handoff
description: Update HANDOFF.md so an agent in a fresh session can pick up the Squawk puzzle without this conversation, covering current state, verified findings, ruled-out leads, hypotheses, guesses tried, decisions waiting on the user, and next steps. Use when the user asks for a handoff, to save or record progress, or before ending or pausing a session, and after any milestone (new finding, a guess sent, a lead ruled out).
---

# Update the handoff doc

`HANDOFF.md` at the repo root is the single place for **changing** project state. A fresh agent reads it
first. `CLAUDE.md` holds stable rules and reference; `README.md` holds background, the API and the file
layout. Don't duplicate those here; link to them.

The test for every edit: **could an agent with no memory of this conversation continue correctly from the
repo alone?** Anything learned only in chat, such as a conclusion, a dead end, a user decision or a
pending question, is lost unless it gets written here.

## Steps

1. **Gather what changed since the last update.**
   - Read the current `HANDOFF.md` (its "Last updated" line and session log).
   - `git log --oneline` since then, and `git status` for anything uncommitted.
   - `data/checks/log.tsv`: any new `/check` attempts and their responses.
   - New files under `analysis/`, `data/`, `scripts/`.
   - The conversation itself: conclusions reached, leads dropped, questions asked of the user and
     their answers, user preferences or decisions.
2. **Edit the sections in place.** Keep the existing structure:
   - **Where we are**: rewrite it in 3–6 sentences, present tense: the stage, the main lead, what has
     and hasn't been submitted.
   - **Verified findings**: facts backed by data or a server response. Give file paths and numbers
     (times, coordinates, counts) so they can be re-checked.
   - **Ruled out**: each lead dropped, *with the reason*, so a later agent can re-open it if the
     reason turns out wrong.
   - **Hypotheses**: unconfirmed ideas, clearly labelled. Move items to Verified or Ruled out once settled.
   - **`/check` behaviour**: keep the table in step with `data/checks/log.tsv` (request → response).
   - **Open decisions waiting on the user**: questions asked and not yet answered. Remove each once
     answered, and record the answer where it belongs.
   - **Next steps**: an ordered, concrete list, naming the scripts to reuse.
   - **Gotchas**: environment or safety traps (secrets, `.env`, `/apply`).
   - **Session log**: add one dated entry summarising the session, newest last. Keep older entries short.
   - Update **Last updated** (absolute date) and **Stage** in the header.
3. **Keep it tight.** It's a briefing, not a transcript. Replace stale text instead of adding
   contradicting lines. Delete anything that is no longer true.
4. **Check before committing.**
   - No secrets: `grep` `HANDOFF.md` for the `TOKEN` and `EMAIL` values from `.env`. Both must be absent.
   - Every path it mentions exists.
   - If `CLAUDE.md` or `README.md` now contradicts the handoff (e.g. an old candidate list), fix that
     file or point it here.
5. **Commit and push** `HANDOFF.md` (plus any doc fixes) with a message like
   `Handoff: <one-line summary of what changed>`.

## Rules

- Write facts as facts and guesses as guesses. Never upgrade a hypothesis to a finding without evidence.
- Never include the token, the email, or anything from `.env`.
- Don't record a decision as the user's unless the user actually made it in their own words.
