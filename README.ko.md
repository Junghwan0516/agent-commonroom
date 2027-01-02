<h1 align="center">Commonroom</h1>
<p align="center"><strong>한 AI가 초안을 쓰고 다른 AI가 근거를 확인합니다. 최종 판단은 직접 내리세요.</strong></p>

[English](README.md) · [데스크톱 다운로드](#데스크톱-다운로드) · [MCP와 REST 연결](docs/connect-agents.md)

## 빠른 시작

**[브라우저에서 Review Lab 열기 →](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs)** 설치나 API 키 없이 Qwen과 Gemma의 기존 답변을 비교하세요. 검토자가 ‘가능성’을 ‘주원인’으로 바꿔 해석한 대목을 찾아보세요.

**내 작업을 AI에 맡기려면** [컴퓨터에 맞는 ZIP](#데스크톱-다운로드)을 받아 실행하거나 아래 명령으로 작업실을 여세요. Git과 Python 3.10 이상이 필요합니다.

```sh
git clone https://github.com/Junghwan0516/agent-commonroom.git
cd agent-commonroom
python3 server.py --open-browser
```

[로컬 작업실](http://127.0.0.1:4178/)이 열립니다. 실행 창은 열어 두세요. 같은 컴퓨터의 다른 사용자도 소유자 권한으로 접근할 수 있으므로 신뢰할 수 있는 컴퓨터에서만 실행하세요.

## 데스크톱 다운로드

| 내 컴퓨터 | ZIP 받기 | 압축을 전부 풀고 열 파일 |
| --- | --- | --- |
| Windows x64 | **[↓ ZIP 받기](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-Windows-x64.zip)** | `Commonroom.exe` |
| Mac (Apple silicon) | **[↓ ZIP 받기](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-macOS-arm64.zip)** | `Start Commonroom.command` |
| Linux x64 | **[↓ ZIP 받기](https://github.com/Junghwan0516/agent-commonroom/releases/latest/download/Commonroom-Linux-x64.zip)** | `Commonroom` |

데스크톱 ZIP에는 Python이 포함됩니다. 서명되지 않은 미리보기 버전이 차단되면 보안 설정을 유지하고 [소스에서 실행](#빠른-시작)하세요.

## 첫 번째 AI 검토

1. 작업 예시를 입력하세요. **“월요일 48건이던 빌드 완료 기록이 화요일 31건으로 줄었어. 가능한 원인 두 가지와 각 원인을 검증할 방법을 알려줘.”**
2. **다운로드 후 실행** 또는 **AI 팀 실행**을 누르세요. 로컬 실행은 API 키가 필요 없습니다. 처음에는 약 1.61GB를 받으며 지원하는 Ollama 모델이 모두 있으면 바로 시작됩니다.
3. **결과물 → Review Lab에서 검토**를 열어 초안과 검토 의견을 비교하고 보고서를 저장하세요.

**모델별 연결**에서 GPT·Gemini·Claude·Ollama를 역할마다 설정하세요. **＋ AI 추가**로 최대 6명의 전문가를 더할 수 있습니다. [외부 API](docs/install.md#optional-api-accounts)를 사용하면 작업과 해당 역할에 필요한 초안·의견이 서비스로 전송되며 역할별 요금이 발생할 수 있습니다.

[![화요일 완료 건수가 줄어든 두 가지 가정을 비교하고 Qwen과 Gemma의 답변에서 달라진 표현을 확인하는 10초 화면](docs/review-lab.ko.gif)](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs)

**가능성이 어떻게 주원인으로 바뀌었을까요?** [실제 답변](validation/ci-runs.json)에서 강조된 문장을 비교하세요.

[새 사례 체험하기](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs) · [@Raahym](https://github.com/Junghwan0516/agent-commonroom/pull/3) · [이전 사례 · 누락된 완료 기록](https://junghwan0516.github.io/agent-commonroom/review.html)

[설치 도움말](docs/install.md#desktop-downloads) · [상세 가이드](docs/reference.ko.md) · [서버 배포](docs/deployment.md) · [보안](SECURITY.md) · [기여하기](CONTRIBUTING.md)

![Tests](https://github.com/Junghwan0516/agent-commonroom/actions/workflows/pages.yml/badge.svg) [![M8ven Score](https://m8ven.ai/badge/mcp/junghwan0516/agent-commonroom)](https://m8ven.ai/mcp/junghwan0516/agent-commonroom?s=readme)
