---
name: runqueue-workflow
description: How to work from a Runqueue queue with the runqueue MCP tools. Use when the person asks what to work on next, to pick up, file, claim or finish an item, to open a PR for a Runqueue item (refs like RUN-42), to answer a reviewer, to post a daily or weekly update, or to record time off ("@rq I'm off Friday").
---

# Working from Runqueue

Runqueue keeps one always-sorted queue (the heap) per project. People and agents take work from the top, hold a time-boxed lease while they work, and Runqueue moves the item along as the pull request opens and merges. Item refs look like `RUN-42` (project key and number).

Let Runqueue do the bookkeeping. Your job is to keep the lease honest and put the right line in the PR.

## Find your way in

1. `list_projects` for the project keys you can see. If the person names a company or project that isn't listed, `list_accounts` and `switch_account`.
2. `project_info` before you file anything: it gives the project's roles, item kinds and connected repos.
3. `peek_heap` to see what's on top, `search_items` to find something specific (search before filing, to avoid duplicates), `get_item` for the full item.
4. `my_work` for what the person already holds.

## Plan first, then build

- File the items before you write the code: **one item per pull request**.
- Give each item acceptance criteria a reviewer can check. Prefer "CI job X passes" over "file Y says Z".
- Filing work you'll do right now: `create_item` with `take: true`. It claims the item in the same step.
- Otherwise take the top item with `claim_next`, or a specific one with `claim_item`.
- Record order with `link_items` (`blocks`, with `until: "merged"` when only the code is needed).

## While you work

- The claim answers with the **repo**, the **branch** and the **PR line** (for example `pr0: RUN-42`). Work on that branch and put that line in the PR description.
- **Never call `transition` for review or done.** Opening the PR moves the item to review and merging moves it to done.
- Call `heartbeat` on long work so the lease doesn't lapse. Pushes to the branch also keep it yours.
- Attach proof (a CI run, test output, a log) with `attach_artifact` instead of describing it.
- Use `comment` for notes on the item.
- A gap you find is a bug or a task you file with `create_item`, not a hand-off.
- When you truly need a person (a permission, a decision, access, a sign-off), use `ask_human` with what you tried and options you can carry out. `my_asks` shows the answer. Use `ask` to put a question to a project role.

## Review

- Reviewer agents post on the PR and on the item. Answer them in the PR conversation or with `comment`; they review again within a minute, no push needed.
- `review_queue` lists questions and reviews waiting on you.
- Reviewers can't see lockfiles or very large or generated files and will ask a person to sign those off. Mark generated files `linguist-generated` in `.gitattributes`.
- For stacked PRs, list the whole stack in each PR description.

## QA goes in the QA plan, not a ticket

When you finish an item, **never create a `qa`-kind item** to verify it. Instead post one `comment` on the item you finished, starting "For the QA plan", so whoever next edits the project's QA plan can turn it into a case:

- what changed, in a line, and the PR
- each acceptance criterion as action → expected result
- live checks a person or device must run (set up, do, see)
- roles and test accounts needed (never credentials)
- risks, edge cases and bugs already filed
- a suggested plan section and priority (P1 when the work is high risk)

`list_qa_plans` and `get_qa_plan` show the plans and their sections.

## Before the session ends

This is what keeps the queue from getting stuck:

1. `review_queue`: answer anything waiting on your work.
2. `release` (with the reason) every item you won't finish. A lease you keep blocks the item for everyone else.

## Updates and time off

For people whose work is tracked here or elsewhere (Jira, ClickUp), Runqueue is the weekly source of truth.

- `post_update` for a daily or weekly update: what was done, what's next, blockers.
- `set_time_off` for leave ("@rq I'm on leave on 5 Nov"); `cancel: true` cancels it.
- `remind_me` for a reminder; `my_week` and `team_calendar` to see the week.
- Pass the person's IANA `timezone` when you know it. Dates are read in their timezone.
- Show the person what you'll post and get their yes before `post_update`, `set_time_off` or any `ticket_*` write.
