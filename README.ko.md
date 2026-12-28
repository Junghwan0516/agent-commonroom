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

**결과물 → Review Lab에서 검토**를 눌러 두 답변을 비교하고 검토 보고서를 저장합니다.

서명되지 않은 미리보기 버전입니다. 실행이 차단되면 보안 설정을 유지하고 [소스에서 실행하세요.](#소스에서-실행하기)

[![Qwen은 종료 코드가 없으면 성공으로 간주하자고 했고, Gemma는 완료 기록이 있어도 실패할 수 있다고 지적했습니다.](docs/review.ko.svg)](https://junghwan0516.github.io/agent-commonroom/review.html)

위 사례는 [실제 모델 답변](validation/build-events.json)을 요약한 내용입니다. **Review Lab**에서 두 가지 로그를 번갈아 보며 어떤 주장에 근거가 있는지 판단해 보세요. 가입이나 실시간 AI 호출 없이 체험할 수 있어요.

[다른 연습 문제 · 화요일 대시보드의 완료 건수가 줄어든 이유는?](examples/review-cases/ci-runs.md) · [@Raahym](https://github.com/Junghwan0516/agent-commonroom/pull/3)

로컬 실행에는 API 키가 필요 없습니다. [개인 GPT·Gemini 키](docs/install.md#optional-api-accounts)를 쓰면 선택한 서비스에 작업이 전달되고 검토 서비스에는 초안도 전송됩니다. 실행당 최대 두 번 과금될 수 있습니다.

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
