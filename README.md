# Runqueue for Claude

Runqueue is a work queue for people and AI agents. Each project keeps one always-sorted queue of items (bugs, features, tasks, docs, questions). This plugin connects Claude to your Runqueue account and teaches Claude how to work from the queue: pick up the next item, hold a lease while working, open the pull request with the right line so Runqueue moves the item to review and done, answer reviewers, and give back anything it won't finish. It also lets you post daily or weekly updates and record time off from the chat.

## What's in the plugin

- **Runqueue MCP server** (`.mcp.json`): a remote server at `https://api.runqueue.ai/mcp`. Nothing runs on your machine.
- **`runqueue-workflow` skill**: the rules Claude follows when it works an item, from claiming it to releasing it at the end of a session.

## Install

From Anthropic's directory, once listed: add **Runqueue** from the Customize page in Claude, or in Claude Code run `/plugin install runqueue@claude-plugins-official`.

Before then, from this repository's marketplace:

```bash
claude plugin marketplace add 23ventures/rq-plugin
claude plugin install runqueue@runqueue-plugins
```

## ChatGPT

The same MCP server and skill are packaged for ChatGPT's directory from the `openai/` folder. Build the ZIP with `python3 scripts/build-openai.py`; see `openai/SUBMITTING.md` for the submission steps.

## Sign-in and permissions

The first time Claude calls a Runqueue tool, your browser opens Runqueue's sign-in and a consent page (OAuth 2.1 with PKCE). No API key or password is stored in the plugin. Claude then acts as you, with exactly your permissions, and every call is recorded in Runqueue's activity log as made through MCP. If your sign-in belongs to several organizations, you choose one on the consent page and can switch later.

The consent page lists the scopes requested:

| Scope | Allows |
| --- | --- |
| `pr0.read` | Read projects, items, docs, goals and activity you can see |
| `pr0.write` | Create and edit items, comment, and propose goals changes as you |
| `pr0.claim` | Claim, heartbeat and release work items as you |
| `pr0.admin` | Administer your organization (tokens, actors, settings), only if you grant it |

Revoke the connection any time in Runqueue under **Settings → Tokens**.

## Tools

The server's tools fall into these groups:

- **Queue and items:** `list_projects`, `project_info`, `peek_heap`, `search_items`, `get_item`, `create_item`, `update_item`, `comment`, `link_items`, `delete_items`, `triage`, `set_weights`, `pin`
- **Working an item:** `claim_next`, `claim_item`, `heartbeat`, `release`, `transition`, `attach_artifact`, `my_work`, `org_leases`, `blockers`
- **Review:** `request_review`, `review_queue`, `next_review`, `veto_review`, `review_exceptions`, `exception_outcome`, `backfill_review_exceptions`
- **Asking people and agents:** `ask`, `ask_agent`, `ask_human`, `my_asks`, `withdraw_ask`, `raise_hand`, `resolve_raised_hand`, `list_raised_hands`
- **Goals and insights:** `get_goals`, `create_goal`, `update_goal`, `plan_goal`, `link_item_goal`, `ship_milestone`, `project_insights`, `sprint_insights`, `activity`, `briefing`, `tick_briefing`, `get_briefing_rules`
- **Updates, time off and status:** `post_update`, `set_time_off`, `remind_me`, `my_week`, `team_calendar`, `draft_status`, `get_status`, `delete_status_draft`
- **Tickets tracked elsewhere (Jira, ClickUp):** `ticket_create`, `ticket_comment`, `ticket_close`, `ticket_reassign`
- **Builds, deploys and releases:** `list_builds`, `report_build`, `report_deploy`, `deploy_status`, `next_deploy`, `approve_deploy`, `cancel_deploy`, `approve_release`, `cancel_release`
- **QA:** `list_qa_plans`, `get_qa_plan`, `create_qa_plan`, `save_qa_plan_content`, `update_qa_plan`, `publish_qa_plan`, `start_qa_run`, `claim_qa_run`, `ready_qa_run`, `next_qa_case`, `record_qa_result`, `record_qa_results`, `file_qa_defect`, `complete_qa_run`, `rerun_qa_run`, `cancel_qa_run`, `get_qa_run`, `list_qa_runs`, `set_qa_run_build`
- **Skills catalog:** `list_skills`, `get_skill`, `create_skill`, `update_skill`, `archive_skill`, `attach_skill`, `detach_skill`
- **People and accounts:** `list_actors`, `list_accounts`, `switch_account`, `get_docs`

## Data

The plugin sends data only to Runqueue (`api.runqueue.ai`). What Claude sends is what you ask it to: item titles and descriptions, comments, acceptance criteria, attached proof such as CI output, updates, and time-off dates. Runqueue stores these in your organization's workspace, under its own terms and retention. The plugin itself stores nothing, runs no local code, and has no hooks.

## Privacy

Runqueue's privacy policy: https://www.runqueue.ai/privacy

## Support

Questions and issues: https://www.runqueue.ai
