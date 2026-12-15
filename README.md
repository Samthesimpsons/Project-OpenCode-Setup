# OpenCode setup

This repository holds the OpenCode config: `AGENTS.md`, agents, skills,
plugins, and `opencode.json`.

`~/.config/opencode` is this repository's working copy. OpenCode reads its
config from this same folder. There is no separate clone to keep in sync.
Edit the files here, then commit and push as usual.

## Why there are two sets of Claude models

The model picker lists each Claude model twice: once plain, and once with
the suffix `(Account 2)`. This is not a typo. I have two separate Claude
subscriptions. Each subscription has its own usage limit. The plain models
use the default login, `~/.claude`. The `(Account 2)` models use a second
login, `~/.claude-2`. `opencode.json` sets this through `settings.configDir`.
This setup lets me choose which account's limit to spend.

## New laptop setup

Clone this repository to `~/.config/opencode`. The items below do not live
in this repository. Set them up by hand.

### 1. Install OpenCode and Ollama

Install OpenCode. Install Ollama. Pull the offline model, `gpt-oss:20b`.

### 2. Sign in to both Claude accounts

- Account 1 uses the default login folder, `~/.claude`.
- Account 2 uses `~/.claude-2`. Sign in with the `CLAUDE_CONFIG_DIR`
  environment variable set to `~/.claude-2`.

`opencode.json` already points the `(Account 2)` models at `~/.claude-2`. No
further edit is needed once both logins exist.

### 3. Recreate the service password

`service.json` holds a plaintext password. It is excluded from this
repository. Copy `service.json.example` to `service.json`. Replace
`REPLACE_ME` with a new password.

### 4. Recreate the Windows Task Scheduler entry

Recreate the `OpenCode WSL` task. Set it to run at log on, hidden, running
`~/.local/bin/opencode-autostart` inside WSL. Copy this script from the old
laptop, or recreate it:

```sh
#!/bin/sh
export PATH="$HOME/.opencode/bin:$HOME/.nvm/versions/node/*/bin:$HOME/.local/bin:$PATH"
cd "$HOME" || exit 1
opencode service start >/dev/null 2>&1
exec sleep infinity
```

### 5. Set Chrome as the Windows default browser, and re-add the bookmark

Set Chrome as the default browser for `http` and `https`. Add a bookmark to
`http://127.0.0.1:49374`.

### 6. Pair the iPhone again

Run `opencode pair --remote`. Follow its prompts.

## Not carried over, by design

- `~/.local/share/opencode/` — session history and the database. This is
  history, not config.
- `~/.claude/.credentials.json` and `~/.claude-2/.credentials.json` — Claude
  account logins. Sign in again. Do not copy these files.
