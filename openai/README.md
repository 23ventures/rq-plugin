# Runqueue for ChatGPT

Runqueue is a work queue and AI code reviewer for software teams and the coding agents they run. Each project keeps one queue of items (bugs, features, tasks, docs, questions), always sorted by priority, and Runqueue reviews every pull request against the item behind it.

This plugin connects ChatGPT to your Runqueue account. You can see the top of a project's queue, what's blocked and why, project goals and what's waiting for your review. You can also file and update items, comment on them, post daily or weekly updates and record time off.

## What's in the plugin

- **Runqueue MCP server** (`mcp.json`): a remote server at `https://api.runqueue.ai/mcp`. Nothing runs on your device.
- **`runqueue-workflow` skill**: how the assistant works items in the queue, from filing and claiming them to releasing anything it won't finish.

## Sign-in and permissions

The first time a Runqueue tool runs, ChatGPT opens Runqueue's sign-in and consent page (OAuth 2.1 with PKCE and dynamic client registration). No API key or password is stored in the plugin. ChatGPT then acts as you, with exactly your Runqueue permissions, and every change is recorded in Runqueue's activity log as made through MCP.

| Scope | Allows |
| --- | --- |
| `pr0.read` | Read projects, items, docs, goals and activity you can see |
| `pr0.write` | Create and edit items, comment, and propose goal changes as you |
| `pr0.claim` | Claim, heartbeat and release work items as you |
| `pr0.admin` | Administer your organization (tokens, actors, settings), only if you grant it |

Revoke the connection any time in Runqueue under **Settings → Tokens**.

## Data

The plugin sends data only to Runqueue (`api.runqueue.ai`): what you ask for, such as item titles and descriptions, comments, acceptance criteria, updates and time-off dates. Runqueue stores it in your organization's workspace. The plugin itself stores nothing and runs no local code.

- Privacy policy: https://www.runqueue.ai/privacy
- Support: https://www.runqueue.ai/support
