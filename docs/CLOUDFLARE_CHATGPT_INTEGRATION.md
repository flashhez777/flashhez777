# Connect Cloudflare to ChatGPT and deploy FLASH

This guide separates two credentials that serve different purposes:

- **ChatGPT ↔ Cloudflare:** the official Cloudflare remote MCP server uses Cloudflare OAuth. It authorizes ChatGPT to operate Cloudflare tools, subject to the permissions you grant.
- **GitHub Actions → Cloudflare:** the repository deployment workflow needs a Cloudflare API token stored as the GitHub Actions secret `CLOUDFLARE_API_TOKEN`. A ChatGPT OAuth connection does not automatically copy its credential into GitHub Actions.

## Connect the official Cloudflare MCP server

Cloudflare's official API MCP endpoint is:

```text
https://mcp.cloudflare.com/mcp
```

When your ChatGPT account/workspace supports custom MCP apps:

1. Open ChatGPT's **Plugins / Apps** management on the web.
2. Choose **Add custom MCP server** (or **Create app**, depending on the available UI).
3. Name it `Cloudflare`.
4. Set the public HTTPS endpoint to `https://mcp.cloudflare.com/mcp`.
5. Choose the OAuth connection option and authorize the Cloudflare account you intend to manage.
6. Review the discovered actions and enable only the access you need.

OAuth is preferred over pasting a long-lived Cloudflare API token into a ChatGPT connector. Cloudflare's MCP server can inspect and manage account resources, but ChatGPT can only use the actions allowed by the authorized account and the ChatGPT workspace's app controls.

**Availability:** OpenAI currently documents full custom-MCP write/modify support for ChatGPT Business and Enterprise/Edu workspaces. Pro support is limited to read/fetch actions; Free accounts are not listed as supporting custom MCP connections. Availability and controls are determined by the current ChatGPT plan and workspace policy. If the custom MCP option is absent, it cannot be enabled from this repository or by a GitHub commit.

## Create the separate deployment token

The GitHub Actions deploy workflow cannot borrow the OAuth session from ChatGPT. Create a Cloudflare API token for CI/CD in Cloudflare's dashboard:

- Cloudflare token page: https://dash.cloudflare.com/profile/api-tokens
- Cloudflare token instructions: https://developers.cloudflare.com/fundamentals/api/get-started/create-token/

Use an account-scoped token restricted to the account that will host FLASH. Grant these permissions:

| Permission | Why it is needed |
|---|---|
| Workers Admin | Create the Worker on first deploy and manage its script/deployment. |
| D1 Edit | List/create the D1 database and apply migrations. |
| Account Settings Read | Discover the account ID automatically when the repository variable is omitted. |

If you set the account ID explicitly in GitHub Actions, Account Settings Read is not needed for account discovery. Keep the token scoped to only the target account. Do not use the global API key.

In GitHub, open:

https://github.com/flashhez777/flashhez777/settings/secrets/actions/new

Create a repository secret with the exact name:

```text
CLOUDFLARE_API_TOKEN
```

Paste the Cloudflare token into GitHub's secret-value field and save it. The value is write-only after saving; neither this assistant nor GitHub's repository-content API can read it back.

## Account ID discovery

The deploy bootstrap now calls the Cloudflare Accounts API when `CLOUDFLARE_ACCOUNT_ID` is absent:

- Exactly one accessible account: it selects that account automatically and writes its ID into the generated, ignored Wrangler configuration.
- No accessible accounts: deployment stops with a permission/configuration diagnostic.
- More than one accessible account: deployment stops and asks for an explicit `CLOUDFLARE_ACCOUNT_ID` repository variable; it does not guess.

If you prefer an explicit setting, add `CLOUDFLARE_ACCOUNT_ID` under **Settings → Secrets and variables → Actions → Variables**.

## GitHub owner token and follower visibility

For the owner-private follower values, create a GitHub fine-grained personal access token issued by `flashhez777` and add it as:

```text
PROFILE_GITHUB_TOKEN
```

A token authenticated as the profile owner is required when the profile's privacy setting makes unauthenticated follower/following totals ambiguous. The collector checks the `/user` identity before trusting the returned numbers. A token for `github-actions[bot]` or another user cannot reveal `flashhez777`'s private-profile totals. GitHub documents that a private profile's follower/following values may otherwise appear as zero.

The deploy workflow prefers `PROFILE_GITHUB_TOKEN`, then falls back to `TELEMETRY_GITHUB_API_TOKEN` for Worker polling. The profile snapshot workflow also tries those tokens in that order. Never paste the GitHub token into chat or commit it to the repository.

## Run deployment and verify

1. Save the Cloudflare token and the chosen GitHub polling token as repository Actions secrets.
2. Optionally add `CLOUDFLARE_ACCOUNT_ID` as a repository Actions variable when more than one Cloudflare account is accessible.
3. Open **Actions → Deploy FLASH Live Telemetry → Run workflow** and run it on `main`.
4. Confirm the deploy job passes the credential check, resolves the Cloudflare account, applies D1 migrations, builds the Worker, and reports its `workers.dev` URL.
5. Set `TELEMETRY_WORKER_URL` to that URL and configure repository webhooks as documented in [LIVE_TELEMETRY.md](./LIVE_TELEMETRY.md).

No Cloudflare token, GitHub token, or generated Worker secret belongs in source control or an ordinary chat message.
