# Install Commonroom

Commonroom has two installation experiences. The public example is a browser-only demonstration. A connected workspace needs a running backend: your own desktop server or an HTTPS deployment. Installing an icon does not supply hosted AI or keep a computer running.

## Phone and browser installation

Open the public example or **your own HTTPS room address** in a supporting browser. Use **Install / 설치** in the header. If the browser supplies an installation prompt, follow it. Otherwise:

- iPhone/iPad: open in Safari, Share, Add to Home Screen.
- Android: Chrome menu, Install app or Add to Home screen.
- Desktop Chrome/Edge: use the browser's install option when available.

The manifest uses a relative start URL and scope, so it works under GitHub Pages and your own root-hosted room. Platform UI and availability vary. Browser installation is not an App Store/Play Store listing.

**Public example:** installs the example. Its public shell can be cached for offline viewing; example edits remain in memory and vanish after reload. No AI calls occur. **Connected room:** installs a shortcut to that server; it must stay online. Tokens are entered again after relaunch. Connected rooms register no service worker, and no room data, API response or access token is intentionally cached offline.

Your phone cannot run the bundled Python server or a desktop Ollama instance just by installing the web app. To use real agents from your phone, install your **HTTPS room** after following the [deployment guide](deployment.md). A computer's 127.0.0.1 URL refers to that computer, not the phone.

## Desktop downloads

Download the matching portable ZIP from [v0.9.0](https://github.com/Junghwan0516/agent-commonroom/releases/tag/v0.9.0). Each package bundles Python; users do not need a separate Python installation. Extract the **entire** directory before launching:

| Platform | Start |
| --- | --- |
| Windows | `Commonroom.exe` |
| macOS | `Start Commonroom.command` |
| Linux | `Commonroom` or `start-commonroom.sh` |

The app opens your default browser and runs the real local backend in a console. Keep that console open; close it or Ctrl+C to stop. It is a portable server launcher, not a native embedded-browser window or background service. Use the architecture in the asset filename; no cross-architecture compatibility is assumed.

These preview builds are unsigned and not notarized. If the OS blocks them, do not disable security checks; use the documented source installation or wait for signed distribution. Windows/macOS store distribution and mobile native binaries are not provided.

Data is in `~/.commonroom`, separate from the extracted program, unless `COMMONROOM_DATA_DIR` overrides it. Back it up privately. Deleting the program folder leaves the data intact. Local access retains the documented loopback trust model. Ollama and its models are not bundled, and external agents still require compatible clients and credentials.

## Verification scope

Desktop release CI builds each package on its target OS and starts its packaged executable with `--no-browser` in an isolated data directory. It verifies bundled assets, the manifest/icons, authentication, a persisted message write, task-linked artifact fingerprints, history, and the packaged offline verifier accepting original text and rejecting changed text. Packages are attached to the release only after all configured targets pass. The checks do not establish that every OS's graphical install/security prompt or every browser's PWA install interface works.

There is no browser automation tool available in the current validation environment. Manifest, icon, service-worker routing and HTTP behavior are tested programmatically; phone/desktop installation prompts remain manual verification work. Check the [build workflow](https://github.com/Junghwan0516/agent-commonroom/actions/workflows/desktop.yml) for the actual package status. SHA256SUMS.txt accompanies completed packages; checksums verify file integrity, not publisher code signing.

## Included evidence CLI

The extracted binary accepts `--evidence verify /path/to/artifact.json` without starting the server or requiring Python. It also supports collection export from a running authenticated room. See [evidence workflow](evidence-workflow.md) for scope and limitations.

## Command line modes

Use the extracted executable with `--stdio` as a temporary MCP server, or `--local-team` for a [two-model review](../examples/review-cases/sensors.md). Neither starts the browser. A normal launch still opens the persistent browser workspace.

## Desktop AI button

Open the extracted program, enter a task and select **Download & run**. Allow about 1.61 GB of network traffic and at least 2 GB of free disk space for the initial setup. The next run uses **Run AI team**. If local Ollama already has both qwen3:8b and gemma3:12b, the app uses that pair immediately. The browser shows draft, review and download progress. Stop discards the pending result. An active generation may finish before stopping.

The desktop runtime uses [llama.cpp b13729](https://github.com/ggml-org/llama.cpp/releases/tag/b13729) with the Q4_K_M variants of [Qwen2.5 0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) and [Qwen2.5 1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF). Model downloads go directly to the provider. Generation uses the local computer. Model files live under the desktop data directory in models/. If a checksum fails, remove only the damaged model file and retry. The ordinary browser workspace shares saved results with room participants. The example website has no model runtime.

## Optional API accounts

The desktop app defaults to local generation. Type a task first, then open **Choose models**. Add specialists with **＋ Add AI** before opening the dialog. For every role, choose a service, enter its model ID and supply your own API key. Two roles on the same service can use different keys or models. Switching services clears that role’s key. Closing the dialog clears all keys. The separate **Run AI team** shortcut still uses the default local pair. Use a model ID available to your API account. The packaged app includes the HTTPS certificate bundle. For source installations using external providers install `certifi` in the Python environment.

- [OpenAI API keys](https://platform.openai.com/api-keys) work with the [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create). The adapter sends `store: false`.
- [Google AI Studio keys](https://aistudio.google.com/apikey) work with [Gemini generateContent](https://ai.google.dev/api/generate-content).

- [Claude Messages](https://platform.claude.com/docs/en/api/messages/create) uses an Anthropic API key and a Claude model ID.
- Ollama lists installed local models from 127.0.0.1:11434. Choose a chat model. No key is needed. Start Ollama and reopen the dialog to refresh the list.

A local draft can be sent to a cloud reviewer. Each role sees the task, the original draft when available and up to 4,000 characters of the preceding specialist’s notes. Outputs are shared with room participants. Choose Ollama for every role to avoid external inference.

Click **Run team** only if you accept provider charges and data processing. Maximum eight requests (one per role), each capped at 2,048 output tokens. No automatic retry. Stop cannot undo an already submitted request or its cost. The app retains no keys for later runs. A 401 or 403 usually calls for checking credentials and permissions, a 404 for checking the model ID, and a 429 for checking limits. Provider access varies by account.

## Review a saved pair

Select **Artifacts → Open in Review Lab** on a review card. The desktop server returns the selected task's Draft and Review only. Check the general criteria, add notes and download the report before closing the tab. Reports include the texts. The main Review Lab link opens the built-in exercise. No provider call is made during review.
