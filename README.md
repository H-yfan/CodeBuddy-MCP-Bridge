# CodeBuddy MCP Bridge

[English](README.en.md) · Windows · STDIO · v1.4.0

让 ChatGPT 桌面端或其他 MCP 客户端通过本机登录的腾讯 CodeBuddy CLI 获得第二份文本意见。主助手负责组织问题和比较答案。桥接程序提供项目登记、文本问答、连接检测、任务提交和结果读取五个工具。

## 升级与项目设置

完整更新仓库并重启 codebuddy-local。将仓库放在工作区下的工具目录中，例如 workspace/tools/CodeBuddy-MCP-Bridge，项目放在 workspace/MyProject。
每轮先调用 wb_project，thread 传当前 CODEX_THREAD_ID，project 传项目文件夹名。将返回的 session 传给本轮每次问答和提交。enabled 表示用户是否开启委托，客户端需自行检查。
在 Windows 上用 pythonw WB-Panel.pyw 打开浮窗（需要 Tk）。面板可选择模型、主办开关和审查方式。GPT 审查由主会话完成。BUAA 审查会将问题与回答发送至本地 CC Switch 的 15723 端口并转交北航，需预先配置并授权。task=free 固定 Hy4.1 Flash 并跳过额外审查，费率请自行核实。

## 快速开始

1. 准备 Windows、PowerShell 和已经登录的 CodeBuddy CLI。脚本优先寻找 WorkBuddy 附带的 Node.js 与 CLI。建议 Node.js 22 或更高版本。
2. 将本仓库放到长期保留的目录，在 PowerShell 里进入该目录，运行以下命令。也可在 GitHub 选择 Code → Download ZIP 并解压。

```powershell
git clone https://github.com/H-yfan/CodeBuddy-MCP-Bridge.git
cd CodeBuddy-MCP-Bridge
.\setup.ps1
```

3. 脚本执行离线检查并打印配置。打开桌面端的「设置 → 插件 → MCP → 添加服务器」，按下表**独立注册**，无需安装同名插件。其他客户端使用等效的 STDIO 设置。

| 字段 | 填写内容 |
| --- | --- |
| 名称 | `codebuddy-local` |
| 类型 | STDIO |
| 启动命令 | 脚本输出的 Command 路径 |
| 参数 | Argument 的完整路径，单独一行 |
| 环境变量 | 键为 `CODEBUDDY_CLI`，值为 Environment 中等号右侧的路径 |
| 工作目录 | Working directory 路径 |

4. 保存并确认界面列出五个工具。在新对话中发送下面的测试指令。

> 请调用 codebuddy-local 的 check_codebuddy，设置 model=true，逐字返回工具结果。工具不可用时请直接说明。

只有工具实际返回 `MODEL_VERIFIED` 才表示模型正确回传随机码。普通聊天回复 OK 无法验证调用。若脚本无法自动定位 CLI，可手动指定路径。CLI 参数指向 JavaScript 入口文件。

```powershell
.\setup.ps1 -NodePath 'C:\example\node.exe' -CliPath 'C:\example\node_modules\@tencent-ai\codebuddy-code\bin\codebuddy'
```

## 使用示例

> 请通过 ask_codebuddy 将以下问题发给 CodeBuddy，随后比较你们的答案。实验中如何区分接触电阻变化和沟道电导变化？

| 工具 | 输入 | 行为 |
| --- | --- | --- |
| `ask_codebuddy` | `{"session":"<session>","text":"你的问题"}` | 使用 Kimi K3.2 Flash，输入最多 30000 个 UTF-16 代码单元，回复超过 50000 时截断 |
| `check_codebuddy` | `{"model":false}` | 仅检查本地 MCP 响应，出现 `LOCAL_OK MODEL_NOT_RUN` |
| `check_codebuddy` | `{"model":true}` | 向模型发送随机码并核对返回值，消耗账户额度 |

## 综述与长任务

用 `submit_codebuddy` 提交 `{"session":"<session>","text":"梳理对照实验设计","search":false}`。保留返回的 job，调用 `read_codebuddy` 并传入 `{"job":"返回的编号"}`。queued 和 running 表示需要稍后再读。每次读最多等待 10 秒。done 时取回 text，若 nextOffset 是数字，下一次填入 offset，直到 nextOffset 为 null。任务结果只在同一进程内保留 30 分钟，切换服务器或重启会丢失。等待队列上限为 6，已完成和待处理的任务合计最多 64 个。

仅在授权检索公开资料时设置 `search:true`，仅提交公共关键词。此模式将工具限定为 WebSearch，并将查询交给外部服务。WEBSEARCH_CALLED 表示发现了调用记录，SEARCH_UNVERIFIED 表示未见记录。两个状态均需另行核实论文和 DOI。

## 隐私与限制

- 只发送已获准交给腾讯的文本。提示词通过标准输入传递，CLI 可能保留自己的日志。请勿提交密钥、登录凭证或保密材料。
- 桥接程序使用现有 CLI 登录状态。每次调用使用临时工作目录，关闭会话持久化，默认禁用工具，显式启用检索时只允许 WebSearch。CLI 自身的全局配置和日志策略仍然适用。模型输出应视为外部文本。
- 单进程最多并发处理三个模型请求，每次开始执行后最多等待 300 秒，输出缓冲区上限 16 MiB。配置脚本仅打印设置，不改写客户端配置。升级 WorkBuddy 或移动仓库后应重新运行脚本并更新路径。

## 排查与测试

| 现象 | 处理 |
| --- | --- |
| 工具缺失 | 确认独立服务器已启用、路径有效，检查会话中是否能找到五个工具 |
| 401 | 在使用的 CodeBuddy CLI 中通过 `/login` 重新授权 |
| 502 / EACCES | 检查启动 MCP 的运行环境能否访问腾讯服务，比较本机终端与客户端权限 |
| MODEL_REPLY_MISMATCH | 收到的文本与随机码不一致，查看默认模型是否添加了额外说明 |
| Queue full | 队列中已有 6 个请求等待，稍后再试 |

运行 `node --test test.cjs projects.test.cjs session.test.cjs` 执行离线测试。测试使用模拟回复，不消耗模型额度。本版已在 Windows 上通过模型回传与异步检索实测。安装后请用自己的账户执行在线校验。

独立开源项目，采用 [MIT 许可](LICENSE)。腾讯客户端及服务由用户自行获取。

ask_codebuddy 和 submit_codebuddy 均可传入 model，默认使用 kimi-k3.2-flash。单次切换示例

    {"session":"<session>","text":"Summarize this text","model":"minimax-m4"}

Model IDs: kimi-k3.2-flash, hy4.1-flash, minimax-m4, deepseek-v4.1-flash, qwen4-max, hy4std, minimax-m4-highspeed.
