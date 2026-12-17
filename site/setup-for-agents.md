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
- **Linux / Ubuntu:** Everything runs natively (`systemd --user` timers/services, with automatic `cron` fallback if systemd user session is inactive).
- **Windows 10 / 11:**
  - The **Slack Connector** (`amplifier-acp-slack`) runs **natively on Windows**.
  - **Microsoft 365 / Entra sign-in (WorkIQ):** If the user's organization enforces Windows Entra device compliance / Conditional Access, run the **WorkIQ MCP bridge natively on Windows** (bound to loopback `127.0.0.1:47910`) so it authenticates cleanly through the user's Windows Entra / Microsoft Edge work profile.
  - **Vigil for Amplifier Constellation** and **`agent-pack`** run inside **WSL2 (Ubuntu)** (Vigil uses POSIX sockets/file locks). Check `wsl -l -v`; if Ubuntu isn't installed yet, run `wsl --install -d Ubuntu` (tell the user if a reboot or initial Ubuntu username prompt is needed), then run the Linux setup steps inside `wsl -d Ubuntu`.

Ensure core tools are present (`git`, `gh`, `uv`, `node` v22+, `npm`).

---

## Step 4 — Authenticate GitHub, clone the private pack repo, and install `agent-pack`

1. If `gh auth status` is not signed in, run `gh auth login` (guide the user through the one-time browser code) and `gh auth setup-git` so 30-minute background `git pull --ff-only` works non-interactively.
2. Clone (or pull) the private pack repo:
   ```bash
   git clone https://github.com/bkrabach/constellation-assistant-packs ~/.local/share/constellation-packs
   ```
   - **If GitHub returns 404 / Repository not found:** Pause politely and tell the user to ask the pack maintainer to add their GitHub username as a collaborator on `bkrabach/constellation-assistant-packs`, then reply once added so you can resume.
3. Install `agent-pack` and check local health:
   ```bash
   uv tool install -e ~/.local/share/constellation-packs
   agent-pack doctor
   ```

---

## Step 5 — Ensure Amplifier Constellation Agent Instance & Vigil are installed

Use `<slug>` = lowercase hyphenated form of the user's chosen assistant name.

1. Check whether Vigil is installed at `~/.local/share/vigil/<slug>`.
2. If not installed, install Vigil from `https://github.com/bkrabach/amplifier-constellation-vigil` (`./install.sh --name <slug> ...`) and ensure the Agent Instance home exists (`~/Library/Application Support/AgentInstance/<slug>` on macOS, `~/.local/share/agent-instance/<slug>` on Linux/WSL2).
3. Ensure `approval_policy` starts in `ask` mode with zero pre-approved write mutations.

---

## Step 6 — Initialize the pack & enable 30-minute automatic updates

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
- If the user uses `nvm` for Node 22, record `[tools] node_bin = "<path-to-node-22>"` in `~/.config/agent-pack/<slug>/local.toml` so background services stay pinned to Node 22 across reboots.
- Verify with `agent-pack status --instance <slug>` and confirm the 30-minute auto-sync scheduler (`launchd` on macOS, `systemd --user` timer or `cron` on Linux/WSL2) is active.

---

## Step 7 — Turnkey Slack setup (chat from phone, tablet, or any browser)

If the user wants Slack access (recommended):

1. Download the latest native **Slack Connector for Amplifier** release matching their desktop OS (**macOS**, **Windows**, or **Linux**) from:
   `https://github.com/microsoft/amplifier-acp-slack/releases`
2. Extract and launch the connector app (new enrollments automatically enable start-on-login and automatic crash recovery).
3. Point it at the user's Agent Instance / Vigil ACP endpoint (on Windows, via `wsl.exe -d Ubuntu -- ...` if Vigil runs in WSL2).
4. Open the connector's local browser setup page so the user can complete the turnkey Slack flow (no Slack Developer Portal required):
   - Choose a local connector password on first launch.
   - Click **Copy command & open Slack**, paste the private `/slackauthticket` command in Slack, approve, and paste back the short confirmation code.
   - Wait until `connection_running: true`.
5. **Channel participation:** If the user plans to invite their assistant into shared or multi-bot Slack channels (not just 1:1 DMs) and wants it to decide when to jump in without needing an `@mention`, set `"participation": "ambient"` via the connector's Settings page or `acp-slack-adapter api PUT config`.

---

## Step 8 — Optional sign-ins & final verification

1. **Microsoft 365 (WorkIQ), if enabled:** Guide the user through signing into their Microsoft 365 work account when prompted, then confirm the WorkIQ MCP endpoint responds cleanly (`HTTP 200`).
2. **Optional Azure DevOps / Azure read-only, if enabled:** Confirm `az account show` succeeds (or guide `az login`).
3. **Final health check:** Verify `agent-pack status --instance <slug>`, Vigil running, all enabled MCP bridges responding, and Slack Connector connected.
4. **Warm handoff:** Let the user know **<Assistant Name>** is live, show them where to message it in Slack or Amplifier, and suggest 3 starter messages they can try right away.
