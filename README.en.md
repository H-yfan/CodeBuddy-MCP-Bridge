# CodeBuddy MCP Bridge

[中文](README.md) · Windows · STDIO · v1.0.3

Ask Tencent CodeBuddy for a second opinion from ChatGPT Desktop or another MCP client. The bridge uses your signed-in local CLI and provides four tools. Your main assistant compares the answers.

## Upgrading from v0.1.0

Replace `server.cjs` in place, restart `codebuddy-local` and check that four tools appear. If the folder changed, run `setup.ps1` again and update the launch path.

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

Confirm that four tools appear. In a new conversation try the following.

> Call check_codebuddy with model=true and return the raw tool result. Report a missing tool explicitly.

An actual tool result containing `MODEL_VERIFIED` confirms the exact random code was returned. A chat reply of OK alone proves nothing.

## Tools

- `check_codebuddy` with `{"model":false}` only checks local MCP. With `{"model":true}` it sends a random code to the model and consumes quota.
- `ask_codebuddy` with `{"text":"How would you test this hypothesis?"}` uses your CLI default model and consumes quota. Input is limited to 30,000 UTF-16 code units. Output is truncated after 50,000.

Only submit text authorized for Tencent. Prompts may appear in CLI logs even when sent via stdin. Keep credentials and confidential material out of prompts. Each CLI call uses a temporary working directory with session persistence disabled. Tools are disabled by default. Opt-in search allows WebSearch only. Global CLI settings and logging may still apply. Treat model output as untrusted text.

## Long jobs

Call `submit_codebuddy` with `{"text":"...","search":false}`. Poll `read_codebuddy` with the returned job ID, using each numeric nextOffset as offset until null. Each read waits up to 10 seconds. Completed jobs expire after 30 minutes or on process exit. Use search=true only for authorized public queries. This permits WebSearch alone. Check sources independently, including when the CLI records a tool call.

## Troubleshooting

Check server paths and session tool availability if the tools are missing. For 401 use `/login` in the same CLI. For 502 or EACCES check network access from the client process. A mismatch means the reply differed from the code. The FIFO accepts up to eight waiting calls. Each process handles one model request at a time with a 300-second execution timeout and a 16 MiB output buffer limit.

Run `node --test test.cjs` for offline tests with simulated responses. This version passed live model verification and asynchronous web search on Windows. Verify your own account after setup.

Independent project under the [MIT License](LICENSE). Tencent software and services are supplied separately.
