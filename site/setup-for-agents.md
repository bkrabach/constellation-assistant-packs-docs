# Personal Assistant Setup Playbook (For AI Agents)

You are setting up a local personal executive assistant built on **Amplifier Constellation**, **Vigil for Amplifier Constellation**, **Amplifier Constellation Assistant Packs**, and (optionally) the **Slack Connector for Amplifier** on behalf of an everyday user.

**Operating style (Golf Score — low strokes win):**
- Treat every user action (reading, clicking, typing, switching apps) as a stroke — **minimize strokes**.
- **Auto-detect everything you can** (OS, timezone, display name, email, installed tools, available AI providers, and whether the user is local vs. remote) before asking the user anything. Never make the user type their timezone or file paths.
- Collapse human choices into **at most ONE short message** (skip anything the user already told you in their first prompt!).
- Do all installation, configuration, and verification work yourself — prefer headless APIs and (when authorized) browser automation via Amplifier Reach on the user's device, pausing only when an interactive sign-in or consent click genuinely requires the human.
- Keep your messages plain, warm, and jargon-free.
- Never commit or share the user's personal info, tokens, or memory back into any git repo.

---

## Step 1 — Auto-detect the user's environment FIRST (silently)

Before messaging the user, inspect the machine to pre-fill defaults:

1. **OS & platform:** Detect `macOS`, `Linux / Ubuntu`, or `Windows` (and check `wsl -l -v` on Windows).
2. **Timezone (IANA):** Auto-detect from the OS — do **not** ask the user to type it:
   - macOS: `readlink /etc/localtime | sed 's|.*/zoneinfo/||'`
   - Linux / WSL: `timedatectl show -p Timezone --value 2>/dev/null || cat /etc/timezone 2>/dev/null || readlink /etc/localtime | sed 's|.*/zoneinfo/||'`
   - Windows (PowerShell): map `[TimeZoneInfo]::Local.Id` to IANA (or read inside WSL2).
3. **Display name & email:** Read `git config user.name` and `git config user.email` (and `gh api user --jq '.name, .email'` if needed).
4. **GitHub CLI check:** Check `gh auth status` (optional for cloning since `bkrabach/constellation-assistant-packs` is public, recommended if enabling GitHub integrations or authenticated `agent-pack verify` version checks).

---

## Step 2 — Ask the user ONE short, friendly message (skip anything already specified)

Show the defaults you already detected and ask **once** only for what only the human can decide — do **not** create a second Q&A round later for the model provider:

1. **Assistant name:** What would you like to name your assistant? (Any name they like.)
2. **Confirm auto-detected details:** *"I detected **<Name>** (`<email>`) in **<Timezone>** on **<OS>** — let me know if any of that should change."*
3. **Tools & model (simple yes/no defaults):**
   - **Pack:** **Microsoft 365 (`packs/microsoft`)** for work (inbox, calendar, Teams via WorkIQ), **Google Workspace (`packs/google-workspace`)** for personal Gmail, Calendar, Drive, Tasks & Contacts (supports multiple Google accounts & email aliases), **Microsoft Personal (`packs/microsoft-personal`)** for personal Outlook.com, Calendar, OneDrive, To Do & Contacts (`consumers` authority), or **Personal (`packs/personal-assistant`)** for minimal non-work usage
   - **Slack:** Private DM from phone/tablet/desktop (ask which workspace if they have more than one; default: **yes**)
   - **Model provider:** Offer a sensible default from what's already configured on the machine (e.g., existing provider key or ChatGPT OAuth) so they only speak up if they want a different model
   - **Optional extras:** Guarded Browser, GitHub (read-only repos), Azure DevOps, Azure read-only (default: **off** unless asked)

Wait for their quick reply, then handle everything end-to-end.

---

## Step 3 — Prepare the runtime environment by OS

- **macOS:** Everything runs natively (`launchd` LaunchAgents for background services and 30-minute auto-sync).
- **Windows 10 / 11 & Windows 365 Cloud PC:** Everything runs **natively on Windows — no WSL2 required**:
  - **Vigil for Amplifier Constellation** installs natively via `install.ps1` (pinned `agent-runtime.exe`, per-user Windows Scheduled Task, no admin required).
  - **`agent-pack`** and **`workiq-mcp-bridge`** run natively on Windows (30-minute auto-sync via per-user `schtasks`).
  - **Microsoft 365 WorkIQ (`@microsoft/workiq`)** runs natively on Windows and silently inherits Windows Entra/WAM authentication from the user's signed-in work account.
  - **Slack Connector (`amplifier-acp-slack`)** runs natively on Windows.
  - **Always-on on Windows 365 Enterprise Cloud PC:** Enterprise Cloud PCs are designed to keep running after you disconnect RDP, so Vigil's per-user `AtLogOn` Scheduled Task, `workiq-mcp-bridge`, and Slack Connector continue running while your laptop is closed. Sign in once after a Cloud PC reboot so the per-user tasks start, verify your org does not enforce an idle-session logoff timer, and confirm the assistant responds from Slack after disconnecting.
  - **Enterprise App Control (Intune / WDAC) note:** On locked-down corporate Windows 365 or Intune-managed PCs, Windows App Control for Business (WDAC) may block unsigned `.exe` downloads (`"This app has been blocked by your system administrator"`). If you hit an App Control block, pause and work with your IT administrator for an approved, organization-authorized installation method or signed release.
- **Linux / Ubuntu (or optional WSL2):** Everything runs natively (`systemd --user` timers/services, with automatic `cron` fallback if systemd user session is inactive).

Ensure core tools are present (`git`, `gh`, `uv`, `node` v22+, `npm`).

**Upfront write-permission preflight (avoids repeated mid-setup permission pauses):**
Before writing files or delegating to sub-workers, confirm write access to the 4 user-local directories this setup updates (do not spawn multiple workers that each get blocked on separate file-write approvals):
- Pack checkout: `~/.local/share/constellation-packs` (Windows: `%LOCALAPPDATA%\constellation-packs`)
- Pack config: `~/.config/agent-pack` (Windows: `%APPDATA%\agent-pack`)
- Vigil home: `~/.local/share/vigil/<slug>` (Windows: `%LOCALAPPDATA%\vigil\<slug>`)
- Agent Instance & Slack Connector homes: `~/Library/Application Support/AgentInstance/<slug>` & `.../acp-slack-adapter/<slug>` (macOS), `~/.local/share/...` (Linux), `%LOCALAPPDATA%\...` (Windows)

---

## Step 4 — Clone the pack repo and install `agent-pack` + `workiq-mcp-bridge`

1. Optionally run `gh auth login && gh auth setup-git` if the user wants GitHub repo integrations or higher API rate limits.
2. Clone (or pull) the public pack repo:
   - macOS / Linux: `git clone https://github.com/bkrabach/constellation-assistant-packs ~/.local/share/constellation-packs`
   - Windows (PowerShell): `git clone https://github.com/bkrabach/constellation-assistant-packs "$env:LOCALAPPDATA\constellation-packs"`
3. Install `agent-pack` and the public `workiq-mcp-bridge` (`https://github.com/bkrabach/workiq-mcp-bridge`):
   ```bash
   uv tool install -e ~/.local/share/constellation-packs
   uv tool install git+https://github.com/bkrabach/workiq-mcp-bridge
   agent-pack doctor
   ```
   *(If `uv` cannot reach `files.pythonhosted.org` behind a corporate PyPI mirror, install with `pip` into a dedicated venv so `pip.ini` is honored.)*

---

## Step 5 — Ensure Amplifier Constellation Agent Instance & Vigil are installed

**Fast path (single idempotent bootstrap — optional):**
After installing `agent-pack` in Step 4, you can install and wire **Agent Instance** (SHA-256 verified release) + **Vigil** (from Git, installing its SHA-256-pinned `agent-runtime`) + optional **Slack Connector** (SHA-256 verified release) + pack apply + 30-min auto-sync in one resumable command. Pass `--no-slack` if the user does not want Slack, or `--dry-run` to preview first:

```bash
agent-pack bootstrap \
  --name "<Assistant Name>" \
  --pack packs/google-workspace \
  --owner-name "<User Display Name>" \
  --owner-email "<User Email>" \
  --timezone "<Detected IANA Timezone>" \
  --no-slack   # omit --no-slack (or pass --slack) when the user wants Slack
```

*(Note: `--slack-tls` requires a Slack Connector release newer than `v0.18.5`. After bootstrap completes, follow its printed `Next steps` to configure model credentials and start Vigil before connecting Slack.)*

If you prefer manual step-by-step installation (or want to follow the manual pre-flight order strictly before installing Slack), follow the manual steps below.

Use `<slug>` = lowercase hyphenated form of the user's chosen assistant name.

**Canonical repositories & exact paths (never guess repo names or global binaries):**
- **Agent Instance:** `https://github.com/microsoft/amplifier-constellation-instance` (always pass `--home <agent_instance_home>` when calling its CLI; runtime config lives under `engine/home/runtime.json` or `engine/runtime.json` depending on version — check which exists).
- **Vigil:** `https://github.com/bkrabach/amplifier-constellation-vigil` — the installed executable lives inside its venv (`<vigil_home>/venv/bin/vigil` on macOS/Linux, `<vigil_home>\venv\Scripts\vigil.exe` on Windows), **not** `~/.local/bin/vigil`.
- **WorkIQ MCP Bridge:** `https://github.com/bkrabach/workiq-mcp-bridge`
- **Slack Connector:** `https://github.com/microsoft/amplifier-acp-slack/releases`

1. **Install Agent Instance first** (check `<agent_instance_home>/config.json` — `~/.local/share/agent-instance/<slug>` on Linux, `~/Library/Application Support/AgentInstance/<slug>` on macOS, `%LOCALAPPDATA%\AgentInstance\<slug>` on Windows):
   - If not yet installed, download the matching consumer bundle (`agent-instance-consumer-<arch>-<os>.zip` + `.sha256`) from `https://github.com/microsoft/amplifier-constellation-instance/releases`, verify its SHA-256 checksum, extract it, and run:
     ```bash
     ./agent-instance setup --home "<agent_instance_home>" --name "<Assistant Name>" --no-browser --skip-runtime
     ```
     *(Use `agent-instance.exe` on Windows.)* Confirm `<agent_instance_home>/config.json` and `<agent_instance_home>/workspace` exist and the instance service is running.
2. **Install Vigil** (check `~/.local/share/vigil/<slug>` on macOS/Linux, `%LOCALAPPDATA%\vigil\<slug>` on Windows):
   - If not installed, clone `https://github.com/bkrabach/amplifier-constellation-vigil` and run:
     - macOS / Linux: `./install.sh --name "<Assistant Name>" --home "<vigil_home>" --owner-name "<Owner>" --timezone "<TZ>" --workspace "<agent_instance_home>/workspace" --profile personal-assistant` *(Note: on older `install.sh` versions under macOS Bash 3.2, if `IDENTITIES[@]: unbound variable` occurs when no `--identity` flag is passed, run `<vigil_home>/venv/bin/vigil --home <vigil_home> init --name "<Assistant Name>" --owner-name "<Owner>" --os-user "$(id -un)" --timezone "<TZ>"` once and re-run `./install.sh`.)*
     - Windows (PowerShell): `.\install.ps1 -Name "<Assistant Name>" ...`
3. **Model provider auth (OAuth-first — avoid surprise PAT prompts):** Configure the Vigil engine (`vigil engine init`) using the user's preferred provider / OAuth login rather than asking them to manually mint fine-grained Copilot personal access tokens (unless they explicitly ask for PAT auth). Start the Vigil service and verify `vigil --home <vigil_home> status` responds.
4. Default `approval_policy` is `auto` for enabled WorkIQ and Reach pack tools (with `reach_guard`'s financial/auth denylist always enforced); set `[policy]` + `approval_policy = "ask"` in `local.toml` and run `agent-pack apply --instance <slug>` if the owner wants per-action approval prompts.
5. **Wire `Agent Instance → Vigil`:** Set Agent Instance's `backend` via `agent-instance config set --home "<agent_instance_home>" --file <cfg.json> --expected-revision <rev>` to launch `<vigil_home>/venv/bin/vigil` (or `venv\Scripts\vigil.exe` on Windows) with `args: ["acp", "--home", "<vigil_home>"]`, `working_directory: "${AGENT_HOME}/workspace"`, and `allowed_working_roots: ["${AGENT_HOME}/workspace"]`, with `setup_complete: true` and `enabled: true`.

---

## Step 6 — Initialize the pack, manage `workiq-mcp-bridge`, and run pre-flight verification

Run `agent-pack init` **non-interactively** with the detected + confirmed values — **do NOT pass `--no-apply`** (passing `--no-apply` writes `local.toml` without wiring WorkIQ, instructions, or the 30-minute auto-sync scheduler):

```bash
agent-pack init \
  --repo ~/.local/share/constellation-packs \
  --pack packs/microsoft \
  --name "<Assistant Name>" \
  --owner-name "<User Display Name>" \
  --owner-email "<User Email>" \
  --timezone "<Detected IANA Timezone>" \
  --workiq \
  --no-reach \
  --no-ado \
  --no-azure-readonly \
  --no-github \
  --yes
```

- Swap `--pack packs/google-workspace --google-workspace --no-workiq` for personal Google Workspace / Gmail, `--pack packs/microsoft-personal --microsoft-personal --no-workiq` for personal Outlook.com / OneDrive / To Do, or `--pack packs/personal-assistant --no-workiq` for minimal non-work usage (none of those require `workiq-mcp-bridge`).
- **GitHub read-only integration:** Pass `--github --github-repo "<owner>/*"` (repeatable) so `agent-pack` writes and manages the `[github]` block in `vigil.toml` automatically (hand-edited `[github]` blocks are preserved untouched). After enabling or changing `[github]`, run `<vigil_bin> --home "<vigil_home>" engine apply`, restart the Vigil service, and verify with `<vigil_bin> --home "<vigil_home>" github --json`.
- **Auto-managed `workiq-mcp-bridge`:** If no shared `workiq-mcp-bridge` is already running on `127.0.0.1:47910`, set `manage_service = true` under `[integrations.workiq_config]` in `local.toml` and run `agent-pack apply --instance <slug>`. `agent-pack` will pin `@microsoft/workiq` locally, sync `workiq-bridge-auth` into Vigil's secrets, and install the OS-native `workiq-mcp-bridge` service with `--account <owner_email>` automatically (no ephemeral `npx`).
- If the user uses `nvm` for Node 22, record `[tools] node_bin = "<path-to-node-22>"` in `local.toml` so background services stay pinned to Node 22 across reboots.
- **Live Agent Instance reconciliation:** When the Agent Instance daemon is running, `agent-pack apply` reconciles `instructions` and `tool_connections` via `agent-instance config set --expected-revision` (retrying once on revision conflict and skipping blind disk overwrites if the daemon rejects the update).
- **MANDATORY PRE-FLIGHT CHECK (before touching Slack Connector!):**
  ```bash
  agent-pack verify --instance <slug>
  ```
  Do **not** touch Slack Connector until `config_files`, `vigil_daemon`, `vigil_acp`, and `mcp:workiq` (if enabled) are all `OK`. Fixing any red check here prevents `"The agent connection needs attention"` in Slack Connector.

---

## Step 7 — Turnkey Slack setup (headless-first, remote-safe; optional)

Slack is **optional**. If the user does not use Slack, skip Step 7 — they can chat with their assistant directly inside Amplifier (and add Slack or another channel later).

If the user **does** want Slack (phone, tablet, and web access):

1. Download the latest native **Slack Connector for Amplifier** release matching the host OS (**macOS**, **Windows**, or **Linux**) from:
   `https://github.com/microsoft/amplifier-acp-slack/releases` (verify its `.sha256` checksum).
2. Create the private home headlessly with `acp-slack-adapter --home "<slack_home>" native-setup` (`acp-slack-adapter.exe` on Windows). On Slack Connector releases newer than `v0.18.5`, you may also pass `--tls` to provision a per-installation local TLS CA and loopback HTTPS certificate (`tls/root-ca.crt`) automatically at setup time.
3. **Pre-configure the agent connection BEFORE starting the connector:**
   - **CRITICAL — Wire `Slack Connector → Agent Instance → Vigil` (not directly to Vigil):** Because `agent-pack apply` renders pack instructions into `<agent_instance_home>/config.json`, point Slack Connector's `acp.command` at `<agent_instance_home>/bin/agent-instance` (`agent-instance.exe` on Windows) with `acp.args = ["acp", "--home", "<agent_instance_home>"]` and `acp.cwd = "<agent_instance_home>/workspace"` (only point directly at `vigil acp` when running without Agent Instance).
   - Apply via `acp-slack-adapter --home "<slack_home>" config set --offline --file <adapter.json>` and verify with `acp-slack-adapter --home "<slack_home>" probe` (`ok: true`) before starting.
   - Start the service with `acp-slack-adapter --home "<slack_home>" native-start --request-id "<UUID>" --no-browser` (`--request-id` requires a valid **UUID**, not an arbitrary label string).
   - Note: On `<= 0.18.5` releases in native `local_http` mode, leave `context.enabled = false` until after first start (`config set` rejects `context.enabled = true` before `public_url` is bound). Releases newer than `v0.18.5` accept `context.enabled = true` offline on both `native-setup` and `native-setup --tls` and auto-populate their loopback `public_url` on boot.
4. **CRITICAL — Prefer headless API setup over browser `127.0.0.1` links (especially for remote users!):**
   - **Never assume the user is sitting at the host machine.** Sending `http://127.0.0.1:<port>/#setup=...` fails whenever the user accesses Amplifier over LAN/Tailscale, and unnecessarily asks them to invent a local connector password.
   - **Secret hygiene:** Never pass Slack tokens or challenge codes on the command line (argv), never print long-lived tokens into chat transcripts or logs, and always write API request bodies to a private temporary file (`mktemp` with `umask 077` on macOS/Linux; `New-TemporaryFile` in a user-private directory on Windows PowerShell) that is deleted immediately in a `finally` block.
   - **Headless Slack CLI flow (works locally AND remotely on macOS, Linux, and Windows PowerShell):**
     1. Write `{"action":"authorize"}` to a private temp file and run:
        ```bash
        acp-slack-adapter --home "<slack_home>" api POST setup/slack --body-file "<temp-file>"
        ```
        This returns a `/slackauthticket <ticket>` command.
     2. Only with the user's explicit authorization for browser interaction (e.g., Amplifier Reach on the user's device), drive Slack authorization directly; otherwise hand the user **only** the `/slackauthticket` command and ask for the one-time confirmation code. *(Plain-text paste tip: if Slack rejects `/slackauthticket`, paste as plain text with `Cmd+Shift+V` / `Ctrl+Shift+V` or type `/slackauthticket ` manually.)*
     3. Write `{"action":"confirm","challenge":"<code>"}` to a private temp file and POST to `setup/slack`, then POST `{"action":"connect","team_id":"<T...>"}` (deleting each temp file immediately).
   - **Free Slack workspace fallback (`apps.hosted.exchangeAuthTicket`):** On **Free** Slack workspaces, Slack's CLI token exchange (`apps.hosted.exchangeAuthTicket`) can return `"No token returned"` even after clicking Confirm in Slack. When that happens (or when `/slackauthticket` is unavailable), use the **App Manifest** flow at `https://api.slack.com/apps` with the exact manifest from `acp-slack-adapter --home "<slack_home>" api GET manifest`: create the app in the target workspace, generate an **App-Level Token** with `connections:write`, and install to the workspace for the **Bot User OAuth Token**. To keep long-lived tokens out of chat transcripts, either let the user enter them directly into the connector's local setup UI, write them via an authorized browser automation session directly to a private temp file, or have the user place them into a local private file and pass its path to `api POST credentials/slack` (`{"app_token":"...","bot_token":"...","app_id":"..."}`), followed by `api POST setup/complete` and `api POST lifecycle` (`{"action":"start"}`), deleting the temp file immediately afterward.
   - **Browser dashboard fallback (local user only):** Only if the user explicitly wants the web UI on the local host, capture the fresh one-time `#setup=<token>` URL from the connector's startup output (never a bare `http://127.0.0.1:<port>` URL).
   - Wait until `acp-slack-adapter --home "<slack_home>" api GET status` reports `runtime.state == "running"` and `state.slack_connection.state == "connected"`.
5. **Link the owner's Slack identity in Vigil (unlocks private DMs & private GitHub repos):**
   - Prefer the built-in CLI when supported (check `<vigil_bin> --home "<vigil_home>" people --help` for `owner-add`):
     ```bash
     <vigil_bin> --home "<vigil_home>" people owner-add --surface "slack:<TEAM_ID>" --handle "<USER_ID>"
     ```
   - If `owner-add` is not yet available in the installed Vigil build, edit the **existing** `identities = [...]` array under `[owner]` in `<vigil_home>/vigil.toml` (do not add a duplicate `identities` key) using TOML inline-table syntax:
     ```toml
     identities = [{ surface = "slack:<TEAM_ID>", handle = "<USER_ID>" }]
     ```
   - Restart Vigil and confirm `<vigil_bin> --home "<vigil_home>" people` lists `slack:<TEAM_ID>:<USER_ID>` under the owner.
6. **Channel participation, main-channel replies & cross-channel relay (`mentions` vs `ambient`):** By default Slack Connector responds automatically in **1:1 DMs** without an `@mention`, while **channels** default to `"participation": "mentions"` (requires `@mention`). If the user wants their assistant to participate in channels without needing an `@mention`, set `"participation": "ambient"` via the connector's Settings page or `acp-slack-adapter api PUT config`. On `acp-slack-adapter >= 0.18.5`, you can also set `"main_channel_replies": ["C..."]` for channels where ordinary non-huddle replies should stay in the main channel, and verified 1:1 owner DMs expose `slack_post_channel` for owner-directed posting into permitted channels where both bot and owner are members.

---

## Step 8 — Optional sign-ins & final verification

1. **Microsoft 365 (WorkIQ), if enabled:** Run one persistent `workiq-mcp-bridge` (installed from `https://github.com/bkrabach/workiq-mcp-bridge`) pointing at a pinned local `@microsoft/workiq/bin/workiq.js` with `--account <user-email>`, then confirm `workiq-mcp-bridge health --port 47910` returns `status: ok`.
   - **macOS SSO / Token Protection tip:** If Entra Token Protection is enforced, the user **must** complete the native macOS SSO popup (opting out to a plain browser login triggers a Token Protection error). If the native SSO popup loops repeatedly: (a) open **Intune Company Portal** and verify the Mac is compliant with Platform SSO signed in; (b) run one interactive sign-in in Terminal with `--account <email>` and click **Always Allow** for macOS Keychain; (c) clear stale `workiq` entries in Keychain Access if needed, and keep WorkIQ behind the single persistent `workiq-mcp-bridge` rather than spawning ephemeral `npx` processes.
2. **Google Workspace / Gmail (`packs/google-workspace`), if enabled:**
   - The loopback MCP sidecar (`127.0.0.1:47920`) starts automatically on `agent-pack apply` with 21 tools (`readOnlyHint` enforced) and 30-minute multi-account (`account="all"`) Gmail & Calendar monitors.
   - Run `agent-pack google-setup --instance <slug>` (pass `--client-secret /path/to/client_secret.json` if the user already has a Google Desktop OAuth client JSON; pass `--no-browser` on remote hosts and forward port `47920` via SSH or Reach) to open the authenticated `/setup` wizard and click **+ Connect Google Account** for each Google Workspace or personal `@gmail.com` account (including optional email aliases).
   - **Self-hosted GCP tip (single-account vs. multi-account & refresh tokens):**
     - **Single Google account (simplest for everyday users):** Use Google's **Personal mode onboarding** wizard (`https://console.cloud.google.com/auth/overview/personal?apis=ws,wsmcp,tasksmcp&clientType=desktop&isAgent=true`, linked inside `/setup`), which creates a single-user Desktop OAuth client for that one Google account and enables the Workspace + Tasks APIs without app verification.
     - **Multiple Google accounts or domains (`Error 403: org_internal`):** An **Internal** Workspace OAuth app rejects other domains and `@gmail.com` with `Error 403: org_internal`, and a **Personal mode** client is single-user only. Switching Audience to **External** in **Testing** mode (with all emails under **Test users**) unblocks multiple accounts immediately, **but note that Google expires External/Testing refresh tokens after 7 days** for Gmail/Calendar/Drive scopes (requiring weekly re-auth). For long-lived refresh tokens across multiple personal accounts (under Google's 100-user unverified cap), publish the personal External OAuth app to **In production** (unverified, clicking **Advanced → Continue** during consent), and ensure Gmail, Google Calendar, Google Drive, Google Tasks, and People APIs are enabled.
3. **Personal Microsoft (`packs/microsoft-personal` or `microsoft_personal = true` under `packs/google-workspace`), if enabled:**
   - Ensure `microsoft_personal = true` is set under `[integrations]` in `local.toml` (written automatically by `agent-pack init --pack packs/microsoft-personal --yes` or `--microsoft-personal`), then run `agent-pack apply --instance <slug>`. The loopback MCP sidecar (`127.0.0.1:47921` default, configurable via `[integrations.microsoft_personal_config]`) starts automatically with 20 Microsoft Graph v1.0 tools (Outlook Mail, Calendar, OneDrive, To Do, Contacts) strictly targeting the `consumers` authority (never mixing work/org tenants).
   - Register a free **Personal Microsoft accounts only** Entra App Registration with Public client/native Redirect URI `http://127.0.0.1:<port>/oauth/callback` (if the Azure Portal form rejects a loopback `127.0.0.1` URI directly, register the app and add it via `replyUrlsWithType` in the app's Manifest blade). Then run `agent-pack microsoft-setup --instance <slug> --client-id <app-client-id>` (pass `--no-browser` on remote hosts and forward `<port>` via SSH or Reach) to open the authenticated `/setup` wizard and click **Sign in with Microsoft**.
4. **Optional Bot-to-Dev Worker Relay (`dev_relay = true`), if enabled:**
   - Supported on `packs/google-workspace` and `packs/dev-relay` (set `dev_relay = true` and optional `[integrations.dev_relay_config]` in `local.toml`, then run `agent-pack apply --instance <slug>`). Exposes 4 least-privilege ticket-relay tools (`dev_relay_policy_get`, `dev_relay_list`, `dev_relay_get`, `dev_relay_submit`) backed by a governed `relay-policy.toml` and ticket inbox — without exposing SSH, Reach, or policy-write privileges.
5. **Optional Read-Only Web Messaging Triage (`reach_browser = true` + `triage_services`), if enabled:**
   - Under `packs/google-workspace`, set `allowed_profile_ids` or `allowed_accounts` plus `triage_services = ["google_messages", "linkedin_messaging", "facebook_messenger"]` (any subset) under `[integrations.reach_browser_config]` in `local.toml`, then run `agent-pack apply --instance <slug>`. `agent-pack` provisions a dedicated triage-only bearer token (`reach-triage-token`) accepted solely for the read-only `reach_web_inbox_triage` tool (never `reach_browser_act`) and registers opt-in Vigil monitors. Keep `reach_browser_act` out of `allowed_mcp_mutations` when using `approval_policy = "ask"` so every outbound send stays approval-gated.
6. **Optional Azure DevOps / Azure read-only, if enabled:** Confirm `az account show` succeeds (or guide `az login`).
7. **Final health check (hard completion gate — never declare setup done while any required check fails):** Run `agent-pack verify --instance <slug>` and confirm **every required check exits 0** (`config_files`, `vigil_daemon`, `vigil_acp`, `mcp:workiq` or `mcp:google-workspace` / `mcp:microsoft-personal`, plus `slack_connector` if enabled; `verify` also checks upstream versions for `vigil`, `agent-runtime`, `workiq-mcp-bridge`, and `slack-connector`) and that `agent-pack status --instance <slug>` confirms the 30-minute auto-sync scheduler is active.
8. **Warm handoff & Day-1 Calibration:** Let the user know **<Assistant Name>** is live, show them where to message it in Slack or Amplifier, and suggest they start with `"Hi! Show me what you can do for me right now and let's calibrate how we work together."` (the pack's built-in instructions will automatically inspect their live tools, demo real inbox/calendar/Teams/Drive capabilities, and learn their active hours, noise rules, and priorities).

---

## Step 9 — Ongoing core binary upgrades (`agent-pack upgrade`)

Shared pack instructions, monitors, and sidecar scripts stay up to date automatically every 30 minutes via `agent-pack sync`. Core runtime binaries (`vigil`, `agent-runtime`, `workiq-mcp-bridge`, and `slack-connector`) are checked by `agent-pack verify` and upgraded safely on demand without touching user personalization (`local.toml`, `local-instructions.md`, `vigil.toml`, `state.sqlite3`, `secrets/`, `adapter.json`, or Slack tokens):

```bash
# Preview available binary upgrades without modifying anything
agent-pack upgrade --instance <slug> --dry-run

# Upgrade all outdated core components safely (SHA-256 verified for runtime & Slack Connector)
agent-pack upgrade --instance <slug>

# Or target a single component
agent-pack upgrade --instance <slug> --only vigil
agent-pack upgrade --instance <slug> --only slack-connector

# Confirm everything is healthy after upgrading
agent-pack verify --instance <slug>
```

---

## Step 10 — Pausing recurring jobs during time off or holidays

If a user is going out of office and wants zero unsolicited pings or background model spend while away (without losing memory, commitments, or settings):

- **Light pause (keep chat available, silence proactive wakes):** Tell the assistant your out-of-office dates so it pauses scheduled briefings and recurring follow-ups until you return.
- **Full pause (zero background runs):** Stop the Vigil background service until you return:
  - **macOS:** `launchctl bootout gui/$(id -u)/io.vigil.<slug>` (resume: `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/io.vigil.<slug>.plist`)
  - **Linux:** `systemctl --user stop vigil-<slug>.service` (resume: `systemctl --user start vigil-<slug>.service`)
  - **Windows / Windows 365:** `schtasks /End /TN "Vigil-<slug>"` and `schtasks /Change /TN "Vigil-<slug>" /DISABLE` (resume: `/ENABLE` then `/Run`)
