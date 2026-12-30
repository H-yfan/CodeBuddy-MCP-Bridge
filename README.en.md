# CodeBuddy MCP Bridge

[中文](README.md) · Windows · STDIO · v1.4.0

Ask Tencent CodeBuddy for a second opinion from ChatGPT Desktop or another MCP client. The bridge uses your signed-in local CLI and provides five tools. Your main assistant compares the answers.

## Upgrade and project setup

Update the entire folder and restart codebuddy-local. Place the bridge at workspace/tools/CodeBuddy-MCP-Bridge alongside projects such as workspace/MyProject.
Call wb_project each turn with the current CODEX_THREAD_ID as thread and the project folder name as project. Check enabled before delegating and pass the returned session to every ask and submit call.
On Windows run pythonw WB-Panel.pyw with Tk installed to select a model, delegation and review mode. GPT review is a prompt for the host. BUAA review forwards the prompt and reply via local CC Switch on port 15723 to BUAA and requires configuration and consent. task=free pins Hy4.1 Flash and skips extra review. Verify your account rate first.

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

Confirm that five tools appear. In a new conversation try the following.

> Call check_codebuddy with model=true and return the raw tool result. Report a missing tool explicitly.

An actual tool result containing `MODEL_VERIFIED` confirms the exact random code was returned. A chat reply of OK alone proves nothing.

## Tools

- `check_codebuddy` with `{"model":false}` only checks local MCP. With `{"model":true}` it sends a random code to the model and consumes quota.
- `ask_codebuddy` with `{"session":"<session>","text":"How would you test this hypothesis?"}` uses Kimi K3.2 Flash and consumes quota. Input is limited to 30,000 UTF-16 code units. Output is truncated after 50,000.

Only submit text authorized for Tencent. Prompts may appear in CLI logs even when sent via stdin. Keep credentials and confidential material out of prompts. Each CLI call uses a temporary working directory with session persistence disabled. Tools are disabled by default. Opt-in search allows WebSearch only. Global CLI settings and logging may still apply. Treat model output as untrusted text.

## Long jobs

Call `submit_codebuddy` with `{"session":"<session>","text":"...","search":false}`. Poll `read_codebuddy` with the returned job ID, using each numeric nextOffset as offset until null. Each read waits up to 10 seconds. Completed jobs expire after 30 minutes or on process exit. Use search=true only for authorized public queries. This permits WebSearch alone. Check sources independently, including when the CLI records a tool call.

## Troubleshooting

Check server paths and session tool availability if the tools are missing. For 401 use `/login` in the same CLI. For 502 or EACCES check network access from the client process. A mismatch means the reply differed from the code. The FIFO accepts up to six waiting calls. Each process handles up to three model requests at a time with a 300-second execution timeout and a 16 MiB output buffer limit.

Run `node --test test.cjs projects.test.cjs session.test.cjs` for offline tests with simulated responses. This version passed live model verification and asynchronous web search on Windows. Verify your own account after setup.

Independent project under the [MIT License](LICENSE). Tencent software and services are supplied separately.

Both ask_codebuddy and submit_codebuddy accept an optional model ID. Omit it for kimi-k3.2-flash. Example

    {"session":"<session>","text":"Summarize this text","model":"minimax-m4"}

Model IDs: kimi-k3.2-flash, hy4.1-flash, minimax-m4, deepseek-v4.1-flash, qwen4-max, hy4std, minimax-m4-highspeed.
