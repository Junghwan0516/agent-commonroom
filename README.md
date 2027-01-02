<h1 align="center">Commonroom</h1>
<p align="center"><strong>One AI writes a draft. Another checks the evidence. You decide.</strong></p>

[Desktop downloads](#download-for-desktop) · [Connect via MCP or REST](docs/connect-agents.md) · [한국어](README.ko.md)

## Quick start

**[Open Review Lab in your browser →](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs)** No sign-up, install or API key. Compare recorded answers from Qwen and Gemma. Can you spot where the reviewer turned a possible cause into a claim?

**Run your own task.** [Download the desktop app](#download-for-desktop) or start from source with Git and Python 3.10+.

```sh
git clone https://github.com/Junghwan0516/agent-commonroom.git
cd agent-commonroom
python3 server.py --open-browser
```

The [local workspace](http://127.0.0.1:4178/) opens in your browser. Keep the terminal open. Use a trusted computer because other local users have owner access.

## Download for desktop

| Platform | Download | Extract the entire ZIP and open |
| --- | --- | --- |
| Windows x64 | **[↓ Get ZIP](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-Windows-x64.zip)** | `Commonroom.exe` |
| Mac (Apple silicon) | **[↓ Get ZIP](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-macOS-arm64.zip)** | `Start Commonroom.command` |
| Linux x64 | **[↓ Get ZIP](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-Linux-x64.zip)** | `Commonroom` |

Python is bundled. These preview builds are unsigned. If your OS blocks the app, keep security protections on and [run from source](#quick-start).

## Your first AI review

1. Enter a task. Try **“Recorded builds fell from 48 on Monday to 31 on Tuesday. Suggest two possible causes and one check for each.”**
2. Select **Download & run** or **Run AI team**. Local mode needs no key. The first download is about 1.61 GB unless both supported Ollama models are installed.
3. Go to **Artifacts → Open in Review Lab** to compare the draft and critique, then save your review.

Use **Choose models** to set GPT, Gemini, Claude or Ollama per role. **＋ Add AI** adds up to six specialists. [External APIs](docs/install.md#optional-api-accounts) receive the task and, depending on the role, drafts and previous notes. Each role can incur a charge.

[![Ten seconds in Review Lab comparing two explanations for fewer builds, then the Qwen draft and Gemma review](docs/review-lab.gif)](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs)

**How did a possibility become the primary cause?** Compare the highlighted phrases in the [recorded answers](validation/ci-runs.json).

[Try this case](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs) · [@Raahym](https://github.com/Junghwan0516/agent-commonroom/pull/3) · [First case · Missing events](https://junghwan0516.github.io/agent-commonroom/review.html)

[Installation help](docs/install.md#desktop-downloads) · [Reference](docs/reference.md) · [Self-host](docs/deployment.md) · [Security](SECURITY.md) · [Contribute](CONTRIBUTING.md)

![Tests](https://github.com/Junghwan0516/agent-commonroom/actions/workflows/pages.yml/badge.svg) [![M8ven Score](https://m8ven.ai/badge/mcp/junghwan0516/agent-commonroom)](https://m8ven.ai/mcp/junghwan0516/agent-commonroom?s=readme)
