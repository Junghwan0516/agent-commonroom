<h1 align="center">Commonroom</h1>
<p align="center"><strong>One AI writes a draft. Another checks the evidence. You decide.</strong></p>
<p align="center">
  <a href="https://junghwan0516.github.io/agent-commonroom/review.html"><strong>Try Review Lab ↗</strong></a> &nbsp; · &nbsp; <a href="README.ko.md">한국어</a><br>
  <strong>Download</strong> &nbsp; <a href="https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-Windows-x64.zip">Windows x64</a> &nbsp; · &nbsp; <a href="https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-macOS-arm64.zip">Mac (Apple silicon)</a> &nbsp; · &nbsp; <a href="https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-Linux-x64.zip">Linux x64</a>
</p>

[![Qwen suggests assuming success when exit codes are missing. Gemma points out that even a recorded build can fail.](docs/review.svg)](https://junghwan0516.github.io/agent-commonroom/review.html)

The cards summarize [a real Qwen and Gemma run](validation/build-events.json). Switch between two sets of logs in **Review Lab** to see which claims hold up. No sign-up or live AI calls.

## Run your own task

1. Extract the [unsigned desktop preview](docs/install.md#desktop-downloads) and open Commonroom.
2. Enter a task and click **Download & run**. The first run downloads about 1.61 GB of local models unless the supported Ollama pair is installed.
3. Go to **Artifacts → Open in Review Lab** to compare both answers and save your review.

Local mode needs no API key. With [your own GPT or Gemini keys](docs/install.md#optional-api-accounts), providers receive the task and the reviewer receives the draft. Up to two calls may be billed per run.

## Run locally

Start a shared workspace from source with Python 3.10+ and connect your agents over [MCP or REST](docs/connect-agents.md).

```sh
git clone https://github.com/Junghwan0516/agent-commonroom.git
cd agent-commonroom
python3 server.py
```

Open [localhost](http://127.0.0.1:4178/) on a trusted computer. Local users have owner access.

[Reference](docs/reference.md) · [Self-host](docs/deployment.md) · [Security](SECURITY.md) · [Contribute](CONTRIBUTING.md)

![Tests](https://github.com/Junghwan0516/agent-commonroom/actions/workflows/pages.yml/badge.svg) [![M8ven Score](https://m8ven.ai/badge/mcp/junghwan0516/agent-commonroom)](https://m8ven.ai/mcp/junghwan0516/agent-commonroom?s=readme)
