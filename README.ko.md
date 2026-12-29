<h1 align="center">Commonroom</h1>
<p align="center"><strong>한 AI가 초안을 쓰고 다른 AI가 근거를 확인합니다. 최종 판단은 직접 내리세요.</strong></p>
<p align="center">
  <a href="https://junghwan0516.github.io/agent-commonroom/review.html"><strong>Review Lab 체험하기 ↗</strong></a> &nbsp; · &nbsp; <a href="README.md">English</a>
</p>

## 데스크톱 다운로드

| 내 컴퓨터 | ① ZIP 받기 | ② 압축을 모두 풀고 열 파일 |
| --- | --- | --- |
| Windows x64 | **[↓ ZIP 받기](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-Windows-x64.zip)** | `Commonroom.exe` |
| Mac (Apple silicon) | **[↓ ZIP 받기](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-macOS-arm64.zip)** | `Start Commonroom.command` |
| Linux x64 | **[↓ ZIP 받기](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-Linux-x64.zip)** | `Commonroom` |

**③ 브라우저가 열리면** 작업을 입력하고 **다운로드 후 실행**을 누르세요. 실행 창은 열어 두세요. 처음에는 모델 약 1.61GB를 받습니다. 지원하는 Ollama 모델이 모두 있으면 건너뜁니다.

**＋ AI 추가**로 초안과 최종 검토 사이에 최대 6명을 넣고 **모델별 연결**에서 GPT·Gemini·Claude·Ollama를 섞어 보세요. 각 역할에 모델과 키를 따로 지정할 수 있습니다.

**결과물 → Review Lab에서 검토**를 눌러 두 답변을 비교하고 검토 보고서를 저장합니다.

서명되지 않은 미리보기 버전입니다. 실행이 차단되면 보안 설정을 유지하고 [소스에서 실행하세요.](#소스에서-실행하기)

[![화요일 완료 건수가 줄어든 두 가지 가정을 비교하고 Qwen과 Gemma의 답변에서 달라진 표현을 확인하는 10초 화면](docs/review-lab.ko.gif)](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs)

**가능성이 어떻게 주원인으로 바뀌었을까요?** [실제 답변](validation/ci-runs.json)에서 강조된 문장을 비교하세요.

[새 사례 체험하기](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs) · [@Raahym](https://github.com/Junghwan0516/agent-commonroom/pull/3) · [이전 사례 · 누락된 완료 기록](https://junghwan0516.github.io/agent-commonroom/review.html)

로컬 실행에는 API 키가 필요 없습니다. [개인 API 키](docs/install.md#optional-api-accounts)를 쓰면 선택한 서비스에 작업이 전달되고 검토 서비스에는 초안도 전송됩니다. 추가 AI에도 작업과 초안, 직전 의견을 전달하며 역할마다 한 번씩 과금될 수 있습니다.

## 소스에서 실행하기

Python 3.10 이상으로 작업실을 열고 [MCP 또는 REST](docs/connect-agents.md)로 다른 AI 비서를 연결할 수 있습니다.

```sh
git clone https://github.com/Junghwan0516/agent-commonroom.git
cd agent-commonroom
python3 server.py
```

신뢰할 수 있는 컴퓨터에서 [작업실](http://127.0.0.1:4178/)을 여세요. 같은 컴퓨터의 다른 사용자도 소유자 권한으로 접근할 수 있습니다.

[설치 도움말](docs/install.md#desktop-downloads) · [상세 가이드](docs/reference.ko.md) · [서버 배포](docs/deployment.md) · [보안](SECURITY.md) · [기여하기](CONTRIBUTING.md)

![Tests](https://github.com/Junghwan0516/agent-commonroom/actions/workflows/pages.yml/badge.svg) [![M8ven Score](https://m8ven.ai/badge/mcp/junghwan0516/agent-commonroom)](https://m8ven.ai/mcp/junghwan0516/agent-commonroom?s=readme)
