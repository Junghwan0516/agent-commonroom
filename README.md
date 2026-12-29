<h1 align="center">Commonroom</h1>
<p align="center"><strong>One AI writes a draft. Another checks the evidence. You decide.</strong></p>
<p align="center">
  <a href="https://junghwan0516.github.io/agent-commonroom/review.html"><strong>Try Review Lab ↗</strong></a> &nbsp; · &nbsp; <a href="README.ko.md">한국어</a>
</p>

## Download for desktop

| Your computer | ① Download | ② Extract the ZIP, then open |
| --- | --- | --- |
| Windows x64 | **[↓ Get ZIP](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-Windows-x64.zip)** | `Commonroom.exe` |
| Mac (Apple silicon) | **[↓ Get ZIP](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-macOS-arm64.zip)** | `Start Commonroom.command` |
| Linux x64 | **[↓ Get ZIP](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-Linux-x64.zip)** | `Commonroom` |

**③ When your browser opens**, enter a task and click **Download & run**. Keep the launcher window open. The first run downloads about 1.61 GB unless both supported Ollama models are installed.

Use **＋ Add AI** to insert up to six specialists between the writer and reviewer. Open **Choose models** to mix GPT, Gemini, Claude and local Ollama. Set each model and key separately.

Go to **Artifacts → Open in Review Lab** to compare both answers and save your review.

Unsigned preview. If blocked, keep security protections on and [run from source](#run-locally).

[![Ten seconds in Review Lab comparing two explanations for fewer builds, then the Qwen draft and Gemma review](docs/review-lab.gif)](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs)

**How did a possibility become the primary cause?** Compare the highlighted phrases in the [recorded answers](validation/ci-runs.json).

[Try this case](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs) · [@Raahym](https://github.com/Junghwan0516/agent-commonroom/pull/3) · [First case · Missing events](https://junghwan0516.github.io/agent-commonroom/review.html)

Local mode needs no API key. With [your own API keys](docs/install.md#optional-api-accounts), providers receive the task and the reviewer receives the draft. Each additional AI receives the task, draft and previous notes. Each role can incur one API charge.

## Run locally

Start a shared workspace from source with Python 3.10+ and connect your agents over [MCP or REST](docs/connect-agents.md).

```sh
git clone https://github.com/Junghwan0516/agent-commonroom.git
cd agent-commonroom
python3 server.py
```

Open [localhost](http://127.0.0.1:4178/) on a trusted computer. Local users have owner access.

[Installation help](docs/install.md#desktop-downloads) · [Reference](docs/reference.md) · [Self-host](docs/deployment.md) · [Security](SECURITY.md) · [Contribute](CONTRIBUTING.md)

![Tests](https://github.com/Junghwan0516/agent-commonroom/actions/workflows/pages.yml/badge.svg) [![M8ven Score](https://m8ven.ai/badge/mcp/junghwan0516/agent-commonroom)](https://m8ven.ai/mcp/junghwan0516/agent-commonroom?s=readme)
