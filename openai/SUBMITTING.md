# Submitting Runqueue to the ChatGPT directory

This folder holds the source for the ChatGPT plugin. `scripts/build-openai.py` checks it against OpenAI's published rules and builds `dist/runqueue-openai.zip`.

```bash
python3 scripts/build-openai.py                                   # check and build
DEMO_RECORDING_URL=https://… python3 scripts/build-openai.py      # with the demo video link
```

The ZIP holds `plugin.json` and `mcp.json` at its root, plus `assets/`, `skills/`, `README.md` and `LICENSE`. The Claude files (`.claude-plugin/`, `.mcp.json`) stay out so the portal reads only the OpenAI manifest. Test cases, release notes and countries live in `plugin.json` under `extensions["com.openai"].review` and `.publication` and are imported with the ZIP.

## Before uploading

These need the Runqueue server (pr0) or a person, not this repo:

1. **Terms, privacy and support pages.** `termsOfServiceURL`, `privacyPolicyURL` and `supportURL` are all required for MCP review; they point at www.runqueue.ai/terms, /privacy and /support (live).
2. **Docs URL.** The OAuth metadata advertises `https://app.runqueue.ai/docs/mcp`, which returns 404 (RUN-271).
3. **Domain verification route.** The portal gives a token to serve as plain text at `https://api.runqueue.ai/.well-known/openai-apps-challenge`. The route has to exist before the MCP step can pass.
4. **Organization verification** on platform.openai.com (business, as 23ventures), and an owner or a member with the Apps Management Write role.
5. **Demo recording.** A real screen recording of Runqueue working in ChatGPT Developer Mode against the demo org, at a link reviewers can open. Rebuild with `DEMO_RECORDING_URL`.

## Portal steps

1. platform.openai.com/plugins → **Upload new or existing plugin** → choose the verified developer identity → upload `dist/runqueue-openai.zip`.
2. **Metadata & Skills**: clear any issues, rebuild and re-upload if needed.
3. **MCPs**: select `runqueue` → **Connect**, check the server URL and OAuth settings, complete domain verification, wait for the tool scan.
4. **Review information → Review details**: enter the reviewer account (below), then **Save details**.
5. **Submit for review**, complete the policy attestations. Feedback arrives by email. After approval, choose **Publish plugin**.

## Reviewer account (enter in the portal, never in the ZIP)

Use the email-and-password demo account that owns the "Demo Runqueue" org (see RUN-262). Its Acme Mobile App project (ACM) has goals, items in every state, a blocked item with an open question, a published QA plan, updates and time off, which is what the test cases use. Reviewers get rejected flows when sign-up or 2FA is needed, so sign in with that account once before submitting to confirm it works without either.

Suggested reviewer note for the portal:

> Sign in with the demo account below. Its "Demo Runqueue" org has one project, Acme Mobile App (ACM), with sample data for every test case. Writes (filing a bug, recording time off) change only that demo org. Runqueue asks for confirmation before creating, changing or deleting anything.
