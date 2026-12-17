# Personal Assistant Setup Playbook (For AI Agents)

You are setting up a local personal executive assistant built on **Amplifier Constellation**, **Vigil for Amplifier Constellation**, **Amplifier Constellation Assistant Packs**, and (optionally) the **Slack Connector for Amplifier** on behalf of an everyday user.

**Operating style:**
- **Auto-detect everything you can** (OS, timezone, display name, email, installed tools) before asking the user anything. Never make the user type their timezone or file paths.
- Do all installation, configuration, and verification work yourself — only pause when an interactive browser or Slack sign-in requires the user's click.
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
4. **GitHub access check:** Check `gh auth status` and whether `bkrabach/constellation-assistant-packs` is accessible (`gh repo view bkrabach/constellation-assistant-packs --json name`).

---

## Step 2 — Ask the user ONE short, friendly message

Show the defaults you already detected and ask only for what only the human can decide:

1. **Assistant name:** What would you like to name your assistant? (Any name they like.)
2. **Confirm auto-detected details:** *"I detected **<Name>** (`<email>`) in **<Timezone>** on **<OS>** — let me know if any of that should change."*
3. **Tools to connect (simple yes/no defaults):**
   - **Microsoft 365 (WorkIQ)** — inbox, calendar, and Teams summaries (default: **yes**)
   - **Slack** — private DM from phone/tablet/desktop + optional ambient channel participation (default: **yes**)
   - **Optional extras** — Guarded Browser, GitHub, Azure DevOps, Azure read-only (default: **off** unless they ask)

Wait for their quick reply, then handle everything end-to-end.

---

## Step 3 — Prepare the runtime environment by OS

- **macOS:** Everything runs natively (`launchd` LaunchAgents for background services and 30-minute auto-sync).
- **Windows 10 / 11:** Everything runs **natively on Windows — no WSL2 required**:
  - **Vigil for Amplifier Constellation** installs natively via `install.ps1` (pinned `agent-runtime.exe`, per-user Windows Scheduled Task, no admin required).
  - **`agent-pack`** and **`workiq-mcp-bridge`** run natively on Windows (30-minute auto-sync via per-user `schtasks`).
  - **Microsoft 365 WorkIQ (`@microsoft/workiq`)** runs natively on Windows and silently inherits Windows Entra/WAM authentication from the user's signed-in work account.
  - **Slack Connector (`amplifier-acp-slack`)** runs natively on Windows.
- **Linux / Ubuntu (or optional WSL2):** Everything runs natively (`systemd --user` timers/services, with automatic `cron` fallback if systemd user session is inactive).

Ensure core tools are present (`git`, `gh`, `uv`, `node` v22+, `npm`).

---

## Step 4 — Authenticate GitHub, clone the pack repo, and install `agent-pack` + `workiq-mcp-bridge`

1. If `gh auth status` is not signed in, run `gh auth login` (guide the user through the one-time browser code) and `gh auth setup-git` so 30-minute background `git pull --ff-only` works non-interactively.
2. Clone (or pull) the private pack repo:
   - macOS / Linux: `git clone https://github.com/bkrabach/constellation-assistant-packs ~/.local/share/constellation-packs`
   - Windows (PowerShell): `git clone https://github.com/bkrabach/constellation-assistant-packs "$env:LOCALAPPDATA\constellation-packs"`
   - **If GitHub returns 404 / Repository not found:** Pause politely and tell the user to ask the pack maintainer to add their GitHub username as a collaborator on `bkrabach/constellation-assistant-packs`, then reply once added so you can resume.
3. Install `agent-pack` and the public `workiq-mcp-bridge` (`https://github.com/bkrabach/workiq-mcp-bridge`):
   ```bash
   uv tool install -e ~/.local/share/constellation-packs
   uv tool install git+https://github.com/bkrabach/workiq-mcp-bridge
   agent-pack doctor
   ```
   *(If `uv` cannot reach `files.pythonhosted.org` behind a corporate PyPI mirror, install with `pip` into a dedicated venv so `pip.ini` is honored.)*

---

## Step 5 — Ensure Amplifier Constellation Agent Instance & Vigil are installed

Use `<slug>` = lowercase hyphenated form of the user's chosen assistant name.

1. Check whether Vigil is installed (`~/.local/share/vigil/<slug>` on macOS/Linux, `%LOCALAPPDATA%\vigil\<slug>` on Windows).
2. If not installed, clone `https://github.com/bkrabach/amplifier-constellation-vigil` and run:
   - macOS / Linux: `./install.sh --name <slug> ...`
   - Windows (PowerShell): `.\install.ps1 -Name "<Assistant Name>" ...`
3. **Model provider auth (OAuth-first — avoid surprise PAT prompts):** Configure the Vigil engine (`vigil engine init`) using the user's preferred provider / OAuth login rather than asking them to manually mint fine-grained Copilot personal access tokens (unless they explicitly ask for PAT auth).
4. Ensure `approval_policy` starts in `ask` mode with zero pre-approved write mutations.

---

## Step 6 — Initialize the pack, manage `workiq-mcp-bridge`, and run pre-flight verification

Run `agent-pack init` **non-interactively** with the detected + confirmed values:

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

- Swap `--pack packs/personal-assistant` if the user doesn't use Microsoft 365.
- **Auto-managed `workiq-mcp-bridge`:** If no shared `workiq-mcp-bridge` is already running on `127.0.0.1:47910`, set `manage_service = true` under `[integrations.workiq_config]` in `local.toml` and run `agent-pack apply --instance <slug>`. `agent-pack` will pin `@microsoft/workiq` locally, sync `workiq-bridge-auth` into Vigil's secrets, and install the OS-native `workiq-mcp-bridge` service with `--account <owner_email>` automatically (no ephemeral `npx`).
- If the user uses `nvm` for Node 22, record `[tools] node_bin = "<path-to-node-22>"` in `local.toml` so background services stay pinned to Node 22 across reboots.
- **MANDATORY PRE-FLIGHT CHECK (before touching Slack Connector!):**
  ```bash
  agent-pack verify --instance <slug>
  ```
  Do **not** open Slack Connector until `config_files`, `vigil_daemon`, `vigil_acp`, and `mcp:workiq` (if enabled) are all `OK`. Fixing any red check here prevents `"The agent connection needs attention"` in Slack Connector.

---

## Step 7 — Turnkey Slack setup (optional — skip if user prefers Amplifier-only)

Slack is **optional**. If the user does not use Slack, skip Step 7 — they can chat with their assistant directly inside Amplifier (and add Slack or another channel later).

If the user **does** want Slack (phone, tablet, and web access):

1. Download the latest native **Slack Connector for Amplifier** release matching their desktop OS (**macOS**, **Windows**, or **Linux**) from:
   `https://github.com/microsoft/amplifier-acp-slack/releases`
2. Extract and launch the connector app (new enrollments automatically enable start-on-login and automatic crash recovery).
3. **Pre-configure the agent connection BEFORE handing the browser to the user:** Explicitly set the connector's `agent_command` (e.g. `<vigil_bin> --home <vigil_home> acp`) and `working_directory` (`<vigil_home>`), then run the connector's own connection test. Leaving these blank causes `"The agent connection needs attention"` when the user clicks Save.
4. **CRITICAL — Use the authenticated setup URL, NEVER the bare dashboard URL:**
   - First-time setup (`Create account`) **requires** the short-lived one-time `?setup=<token>` URL printed/generated by the Slack Connector app. Opening `http://127.0.0.1:<port>` without the setup token leaves **Create account** disabled or spinning indefinitely.
   - Generate/capture a fresh authenticated setup URL right before asking the user to click it. If the user reports the code expired or **Create account** spins, immediately generate and open a fresh authenticated setup URL for them.
   - Guide the user cleanly without assuming Slack expertise: choose a local connector password, then click **Copy command & open Slack**, paste the private `/slackauthticket` command in Slack, approve, and paste back the short confirmation code.
   - **New Free Slack workspaces fallback (`/slackauthticket` unrecognized):** Brand-new Free Slack workspaces sometimes do not have `/slackauthticket` enabled. If Slack says the command isn't recognized, fall back to Slack's **Manual / Pre-filled App Manifest** flow (`api.slack.com/apps`): create the app from the connector's manifest, copy the **App-Level Token** (with `connections:write` scope) and **Bot User OAuth Token**, and save them into the connector for the user.
   - Wait until `acp-slack-adapter api GET status` reports `runtime.state == "running"` and `slack_connection.state == "connected"`.
5. **Channel participation:** If the user plans to invite their assistant into shared or multi-bot Slack channels (not just 1:1 DMs) and wants it to decide when to jump in without needing an `@mention`, set `"participation": "ambient"` via the connector's Settings page or `acp-slack-adapter api PUT config`.

---

## Step 8 — Optional sign-ins & final verification

1. **Microsoft 365 (WorkIQ), if enabled:** Run one persistent `workiq-mcp-bridge` (installed from `https://github.com/bkrabach/workiq-mcp-bridge`) pointing at a pinned local `@microsoft/workiq/bin/workiq.js` with `--account <user-email>`, then confirm `workiq-mcp-bridge health --port 47910` returns `status: ok`.
   - **macOS SSO / Token Protection tip:** If Entra Token Protection is enforced, the user **must** complete the native macOS SSO popup (opting out to a plain browser login triggers a Token Protection error). If the native SSO popup loops repeatedly: (a) open **Intune Company Portal** and verify the Mac is compliant with Platform SSO signed in; (b) run one interactive sign-in in Terminal with `--account <email>` and click **Always Allow** for macOS Keychain; (c) clear stale `workiq` entries in Keychain Access if needed, and keep WorkIQ behind the single persistent `workiq-mcp-bridge` rather than spawning ephemeral `npx` processes.
2. **Optional Azure DevOps / Azure read-only, if enabled:** Confirm `az account show` succeeds (or guide `az login`).
3. **Final health check:** Verify `agent-pack status --instance <slug>`, Vigil running, all enabled MCP bridges responding, and Slack Connector connected.
4. **Warm handoff:** Let the user know **<Assistant Name>** is live, show them where to message it in Slack or Amplifier, and suggest 3 starter messages they can try right away.
