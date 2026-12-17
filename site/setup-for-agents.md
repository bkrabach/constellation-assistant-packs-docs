# Personal Assistant Setup Playbook (For AI Agents)

You are setting up a local personal executive assistant built on **Amplifier Constellation**, **Vigil**, **Constellation Assistant Packs**, and (optionally) the **Slack Connector for Amplifier** on behalf of an everyday user.

**Operating style:**
- Do all installation, configuration, and verification work yourself — do **not** hand the user lists of shell commands to run unless an interactive OS/browser sign-in requires their click.
- Keep your messages plain, warm, and jargon-free. Ask for all user choices in **one** concise message up front.
- Never commit or share the user's personal info, tokens, or memory back into any git repo.

---

## Step 1 — Gather the user's choices in one short message

Ask the user these 5 questions together (offer sensible defaults so they can reply briefly):

1. **Assistant name:** What would you like to name your assistant? (Any name they like; default `Assistant`.)
2. **Your display name & work email:** Used only locally in your assistant's personal config.
3. **Timezone:** Detect from their OS if possible and ask them to confirm (e.g. `America/Los_Angeles`).
4. **Which tools do you want connected?**
   - **Microsoft 365 (WorkIQ)** — inbox, calendar, and Teams summaries (default: **yes**)
   - **Slack DM (recommended)** — chat with your assistant from your phone, tablet, or any browser (default: **yes**)
   - **Optional dev/browser tools:** Guarded Browser, GitHub, Azure DevOps, Azure read-only (default: **off** unless requested)
5. **Pack repo access check:** Confirm they have GitHub access to the private pack repo `https://github.com/bkrabach/constellation-assistant-packs` (you will verify this in Step 3).

Wait for their answers before running `agent-pack init`. You can inspect OS and prerequisites in parallel.

---

## Step 2 — Detect the OS and prepare the runtime environment

Detect the host platform:

- **macOS (`Darwin`):** Everything runs natively (`launchd` LaunchAgents for background services and 30-minute auto-sync).
- **Linux / Ubuntu:** Everything runs natively (`systemd --user` timers/services, with automatic `cron` fallback if systemd user session is inactive).
- **Windows 10 / 11:**
  - The **Slack Connector** (`amplifier-acp-slack`) runs **natively on Windows**.
  - **Vigil** (`amplifier-constellation-vigil`) and **`agent-pack`** run inside **WSL2 (Ubuntu)**.
  - Check `wsl -l -v`. If Ubuntu is not installed yet, run `wsl --install -d Ubuntu` (tell the user if a reboot or initial Ubuntu username prompt is needed), then run the Linux steps below inside `wsl -d Ubuntu`.
  - Keep `systemd=true` enabled in `/etc/wsl.conf` when supported, or fall back cleanly to `cron` for the 30-minute `agent-pack sync` job.

Ensure these core tools are installed on the execution environment (`macOS`, `Linux`, or `WSL2 Ubuntu`):
- `git`
- `gh` (GitHub CLI)
- `uv` (Python tool runner)
- `node` (v22+) and `npm` (required if WorkIQ, Azure DevOps, or Azure MCP integrations are enabled)

---

## Step 3 — Authenticate GitHub and clone the private pack repo

1. Check `gh auth status`.
   - If not signed in, run `gh auth login` (or guide the user through the one-time browser device code) and then run `gh auth setup-git` so 30-minute background `git pull --ff-only` works non-interactively.
2. Clone (or update) the pack repository:
   ```bash
   git clone https://github.com/bkrabach/constellation-assistant-packs ~/.local/share/constellation-packs
   ```
   - **If GitHub returns 404 / Repository not found:** Pause politely and tell the user to ask the pack maintainer to grant their GitHub account collaborator access to `bkrabach/constellation-assistant-packs`, then reply when access is granted so you can continue.
3. Install the `agent-pack` CLI and run diagnostics:
   ```bash
   uv tool install -e ~/.local/share/constellation-packs
   agent-pack doctor
   ```

---

## Step 4 — Install Constellation Agent Instance & Vigil (if not already present)

Use `<slug>` = lowercase hyphenated form of the user's chosen assistant name.

1. Check whether Vigil is already installed at `~/.local/share/vigil/<slug>`.
2. If not installed:
   - Follow the Vigil installer from `https://github.com/bkrabach/amplifier-constellation-vigil` (`./install.sh --name <slug> ...`).
   - Confirm the Vigil engine and Agent Instance home directory exist (default `~/Library/Application Support/AgentInstance/<slug>` on macOS, `~/.local/share/agent-instance/<slug>` on Linux/WSL2).
3. Ensure `approval_policy` starts in `ask` mode with zero pre-approved write mutations.

---

## Step 5 — Initialize the pack & enable 30-minute automatic updates

Run `agent-pack init` **non-interactively** with the user's answers from Step 1 (adjusting flags to match their choices):

```bash
agent-pack init \
  --repo ~/.local/share/constellation-packs \
  --pack packs/microsoft \
  --name "<Assistant Name>" \
  --owner-name "<User Display Name>" \
  --owner-email "<User Email>" \
  --timezone "<IANA Timezone>" \
  --workiq \
  --no-reach \
  --no-ado \
  --no-azure-readonly \
  --no-github \
  --yes
```

- Swap `--pack packs/personal-assistant` if the user wants the vendor-neutral base pack without Microsoft 365.
- Enable `--reach`, `--ado --ado-org <org>`, `--azure-readonly`, or `--github` only for integrations the user opted into.
- Verify the result:
  ```bash
  agent-pack status --instance <slug>
  ```
- Confirm the 30-minute auto-sync scheduler is active:
  - **macOS:** `io.constellation.agent-pack-sync.<slug>` LaunchAgent loaded in `launchctl`.
  - **Linux / WSL2:** `agent-pack-sync-<slug>.timer` enabled in `systemctl --user` (or cron entry added if systemd user bus is unavailable).

---

## Step 6 — Turnkey Slack setup (chat from phone, tablet, or any browser)

If the user wants Slack access (recommended):

1. Download the latest native **Slack Connector for Amplifier** release matching the user's desktop OS (**macOS**, **Windows**, or **Linux**) from:
   `https://github.com/microsoft/amplifier-acp-slack/releases`
2. Extract the archive and launch the Slack Connector app.
   - New enrollments automatically enable **start on login** (`autostart: true`) and **automatic crash recovery** (`restart_on_failure: true`).
3. Point the connector at the user's Vigil ACP endpoint (`~/.local/share/vigil/<slug>/venv/bin/vigil acp --home ~/.local/share/vigil/<slug>` — on Windows, invoke via `wsl.exe -d Ubuntu -- ...` if Vigil runs in WSL2).
4. Open the connector's local browser setup page and guide the user through the **turnkey Slack flow** (zero Slack Developer Portal steps needed):
   - Have the user choose a local connector password on first launch.
   - Have the user click **Copy command & open Slack**, paste the private `/slackauthticket` command into their Slack workspace, approve, and paste the short confirmation code back into the connector page.
   - Wait until the connector reports `connection_running: true` and shows **Open in Slack**.

---

## Step 7 — Optional sign-ins & final verification

1. **Microsoft 365 (WorkIQ), if enabled:** Guide the user through signing into their Microsoft 365 work account when prompted, then confirm the WorkIQ MCP health endpoint responds cleanly.
2. **Optional Azure DevOps / Azure read-only, if enabled:** Verify `az account show` succeeds (or run `az login`).
3. **Final health check:**
   - Confirm `agent-pack status --instance <slug>` shows the synced pack and 30-minute auto-sync.
   - Confirm Vigil is running and healthy.
   - Confirm Slack Connector is running and connected (if enabled).
4. **Friendly handoff to the user:**
   - Tell them their assistant **<Assistant Name>** is live, private to their machine, set to ask before external writes, and automatically synced every 30 minutes.
   - Point them to their Slack DM (or Amplifier) and suggest 3 starter prompts they can send right now:
     - *"What's on my calendar today and what unread messages actually need me?"*
     - *"Remember my quiet hours are 7 PM to 8 AM and keep updates brief."*
     - *"Track my follow-up on [project] and remind me Thursday morning."*
