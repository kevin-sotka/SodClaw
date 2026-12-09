# Routine: Weekly SodClaw Sweep (cloud, always-on)

> The cloud-resident twin of the local `portfolio-sweep` skill. Runs on Anthropic-managed infrastructure as a Claude Code Routine, fires on a schedule whether Kevin's Mac is open or shut, posts a Doc-voiced summary to `#sodclaw` in Slack, and proposes any tracker updates as a `claude/sweep-...` branch for Kevin to review on his phone.

This is the piece that makes the "agents kept working while my laptop was closed" claim honest.

## What's different from the local sweep

The local `portfolio-sweep` skill (still useful, still runnable on demand) crawls Kevin's whole `Meatbag_Labs/` folder on his Mac. It sees all 16 projects, including the 11 that aren't in Git.

The cloud Routine can only see what's in Git — currently five `kevin-sotka` repos: SodClaw, train_lore, thegridirongazette, Riventide, AI-company-trail. So its sweep is structurally narrower. It tells the truth about what it can see and is explicit about what it can't. The implicit nudge: the more projects in Git, the fuller the Friday report.

Division of labor:
- **Cloud Routine (this file):** Friday 6pm Pacific, always-on, git-and-portfolio-truth report.
- **Local sweep (`workflows/portfolio_sweep.md`):** on-demand from Kevin's Mac, fills in filesystem activity for the non-git projects, deeper crawl when Kevin wants it.

When the Routine has run cleanly for a couple of weeks, the local Cowork `weekly-portfolio-sweep` scheduled task can be disabled — the Routine replaces it for the recurring case. The local sweep skill stays available for on-demand runs.

## Configuration

| Field | Value |
|---|---|
| Name | `sodclaw-friday-sweep` |
| Description | Weekly portfolio sweep — Friday 6pm Pacific, posts as Doc to #sodclaw |
| Schedule | Weekly, **Friday 18:00 America/Los_Angeles** |
| Repositories | `kevin-sotka/SodClaw` (primary), plus every other repo named in a project's `repo` field in `projects/portfolio.json` (read-only, for git-state checks). Attach each one to the Routine, and to the GitHub token if it is fine-grained. Do not grant the whole account. |
| Branch policy | Default — push only to `claude/sweep-YYYY-MM-DD` branches (Routines enforces this) |
| Webhook URL | Pasted inline into the Routine's short stub prompt (see below), replacing `<PASTE_DOC_WEBHOOK_URL_HERE>`. Routines has no secrets store, so this lives in the Routine config (Anthropic-side, only Kevin's account sees it). Nothing in Git contains the real URL. |
| Connectors | **DO NOT add Slack as a connector to this Routine.** Posting goes via curl-to-webhook to preserve Doc's identity. If Slack is connected, Claude inside the Routine may pick the connector tool over the curl path, which posts as Kevin (the wrong identity). GitHub is mounted automatically via the repos list and is fine. |
| Run cap impact | 1 run / week against Kevin's Pro budget of 5 runs / day. Negligible. |

## The prompt

**The Routine does not pull prompt files by itself.** Its prompt is a static copy stored in the Routine config, so editing a prompt file in Git changes nothing on its own. To make Git the real source, the Routine's prompt is a short stub that tells each run to read [`prompts/routine_weekly_sweep_prompt_v2.md`](../prompts/routine_weekly_sweep_prompt_v2.md) from `main` and follow it. The stub text is at the bottom of that file.

### Outage, 2026-09-20 to 2026-12-09 (what broke, so it doesn't again)

On 2026-09-20 the **entire v2 draft** was pasted into the Routine instead of the stub. v2 said "if no webhook URL was given, stop before pushing anything". The only webhook in the pasted text was the `<PASTE_DOC_WEBHOOK_URL_HERE>` placeholder. So every Friday the Routine ran for about 4 minutes, cost about $1.30, read the portfolio, and stopped without pushing a branch or reporting. The run status still said SUCCEEDED, which is why nobody noticed. The last sweep branch is `claude/sweep-2026-09-05`.

Fixed 2026-12-09:
- The prompt is now v2.1. A missing webhook, inbox, local snapshot, or unreachable repo narrows the report and never stops the run. A verifier stop still pushes a `-FAILED` log, so a failure can't be silent either.
- The report always lands in two places that can't fail: the run's final message (read it in the Claude app) and `workflows/logs/YYYY-MM-DD-sweep.md` on the sweep branch. Slack is optional on top.
- **Not done yet, and only Kevin can do it:** replace the Routine's prompt with the stub (bottom of the v2 prompt file). The Routine was created through the API, so agents can't edit it. Until the stub is pasted *and* the fix PR is merged, Fridays keep stopping silently.
- `skills/sweep-verifier/verify.py` gained a CLI, so the run doesn't have to write its own harness before it can verify.

**A SUCCEEDED run status only means the session ended without crashing. It doesn't mean a sweep happened.** The real signal is a new `claude/sweep-*` branch each Friday. If a Friday passes without one, something is wrong.

### Still on Kevin (Routine settings, not fixable from Git)

- **Merge the sweep branches**, or nothing reaches `main` and the live dashboard. Seven sweep branches from 2026-06-13 to 2026-09-05 were never merged. v2.1 opens a draft PR per sweep when it can, and its report counts the unmerged ones.
- **Webhook**: to get Doc in `#sodclaw` again, add the bracketed sentence from the stub with a fresh webhook URL. Rotate the old one first, since it was pasted into a chat.
- **Repos**: attach `the-wall`, `hr-derby`, `factory-cats`, `kalevala-runo`, `splice-lab`. Detach `lifesgr8`, which isn't in the portfolio. Until then those five report as "Couldn't reach".
- **Two Friday sweeps**: the Cowork `Weekly portfolio sweep` task on the MacBook also fires Fridays. It writes to the Mac's local copy and never commits, which is likely where SodClaw's 29 uncommitted files come from. Either retire it (this doc's original plan) or repoint it at writing `projects/local_state.json`, which v2.1 already knows how to read.
- **Schedule**: the cron is `0 1 * * 6` UTC, which is 6pm Friday during daylight time and 5pm in winter. Use `CRON_TZ=America/Los_Angeles` if the hour matters.

## Setup steps (one-time, in the Routines UI / CLI)

1. Open Claude Code Routines and create a new routine named `sodclaw-friday-sweep`.
2. Add the repositories above. `kevin-sotka/SodClaw` is the primary; the others are read-only context.
3. Schedule: **Weekly, Friday 18:00, America/Los_Angeles**.
4. Paste **only the stub** from the bottom of `prompts/routine_weekly_sweep_prompt_v2.md` into the Routine's prompt field. Never paste the full prompt file. That's what caused the 2026-09-20 outage.
5. Optional, for Slack: add the bracketed webhook sentence from the stub, with the real Doc incoming-webhook URL from the Slack app's Incoming Webhooks page in place of the placeholder. **Only edit the live Routine config. Do not put the real URL into the Git file.** Without it the sweep still runs and reports in the Claude app.
6. Save and enable. The first run will fire next Friday at 6pm Pacific — or trigger one manually now to confirm Doc speaks correctly end-to-end before Friday.

## What to watch for

- **First-run sanity:** The first Friday post should look like a normal sweep summary in Doc's voice. If it looks off, check the branch the Routine pushed — that's the receipt for what it actually wrote.
- **Double sweeps:** Once the Routine has run cleanly twice, disable the local Cowork `weekly-portfolio-sweep` task so Kevin doesn't get two pings.
- **Webhook leak:** If the real webhook URL ever lands in a commit, in the Git copy of the prompt, in a commit message, or anywhere else in the repo — rotate it immediately from the Slack app's Incoming Webhooks page and re-paste the new one into the Routine prompt. (Routines has no secrets store, so the URL lives in the Routine config; only Kevin's account can read it.)
- **Cap math:** Pro tier is 5 runs/day. Friday weekly = 1. Even with occasional manual API triggers, well under cap.
