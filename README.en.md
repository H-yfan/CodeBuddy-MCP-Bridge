# CodeBuddy MCP Bridge

[中文](README.md) · Windows · STDIO · v0.1.0

Ask Tencent CodeBuddy for a second opinion from ChatGPT Desktop or another MCP client. The bridge uses your signed-in local CLI and provides two tools. Your main assistant compares the answers.

## Setup

Install and sign in to CodeBuddy CLI. Node.js 22 or later is recommended. Run these commands in PowerShell, or download and extract the ZIP and run the script in the extracted folder.

```powershell
git clone https://github.com/H-yfan/CodeBuddy-MCP-Bridge.git
cd CodeBuddy-MCP-Bridge
.\setup.ps1
```

The script looks for the WorkBuddy runtime, runs a local check and prints settings. It leaves your client configuration unchanged. For a custom installation specify the Node executable and the CLI JavaScript entry point.

```powershell
.\setup.ps1 -NodePath 'C:\example\node.exe' -CliPath 'C:\example\node_modules\@tencent-ai\codebuddy-code\bin\codebuddy'
```

In ChatGPT Desktop open Settings → Plugins → MCP → Add server. Register a standalone STDIO server named `codebuddy-local`. Use the printed command, one argument containing the full server path, the working directory and the `CODEBUDDY_CLI` environment variable. Other clients can use the equivalent STDIO fields. Keep the checkout in place. Update paths after moving it or upgrading the runtime.

Confirm that two tools appear. In a new conversation try the following.

> Call check_codebuddy with model=true and return the raw tool result. Report a missing tool explicitly.

An actual tool result containing `MODEL_VERIFIED` confirms the exact random code was returned. A chat reply of OK alone proves nothing.

## Tools

- `check_codebuddy` with `{"model":false}` only checks local MCP. With `{"model":true}` it sends a random code to the model and consumes quota.
- `ask_codebuddy` with `{"text":"How would you test this hypothesis?"}` uses your CLI default model and consumes quota. Input is limited to 8,000 UTF-16 code units. Output is truncated after 16,000.

Only submit text authorized for Tencent. Prompts may appear in local process arguments and CLI logs. Keep credentials and confidential material out of prompts. Each CLI call uses a temporary working directory with tools and session persistence disabled via flags. Global CLI settings and logging may still apply. Treat model output as untrusted text.

## Troubleshooting

Check server paths and session tool availability if the tools are missing. For 401 use `/login` in the same CLI. For 502 or EACCES check network access from the client process. A mismatch means the reply differed from the code. Busy means another model call is running. Each process handles one model request at a time with an 85-second timeout and a 1 MiB output buffer limit.

Run `node --test test.cjs` for offline tests with simulated responses. The original local prototype passed a live check. Verify this build separately after setup.

Independent project under the [MIT License](LICENSE). Tencent software and services are supplied separately.
