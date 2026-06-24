# ARC Bridge Agent

JB은행 채널 안에 내장되는 외국인 금융정착 Agent Runtime입니다. 고객은 실제 은행 앱처럼 신청, 서류 제출, 제한계좌 이용, 송금, ARC 등록을 진행하고, 담당자는 별도의 업무 콘솔에서 Agent가 구성한 근거 중심 심사 패킷을 검토합니다.

ARC Bridge Agent는 금융 판단을 LLM에 맡기지 않습니다. Rule Engine이 판정 기준을 적용하고, Policy RAG가 내부 규정 후보를 연결하며, LLM은 문서와 거래 맥락을 구조화해 고객 안내와 담당자 검토 패킷을 작성합니다. 최종 승인, 보완 요청, 거절은 Human Gate에서 담당자가 수행합니다.

## 서비스 흐름

```text
고객 신청
  -> 서류 업로드 및 파싱
  -> Rule / Policy RAG / LLM Evidence 구성
  -> 담당자 온보딩 심사
  -> 제한계좌 발급
  -> 입금 및 송금
  -> 위험 송금 사전 보류
  -> 담당자 송금 심사
  -> ARC 등록
  -> 일반계좌 전환 심사
  -> 일반계좌 전환 완료
```

## 핵심 기능

| 영역 | 제공 기능 |
|---|---|
| 고객 채널 | 언어 선택, 신청 정보 입력, 필수 서류 제출, 진행 상태 확인, 제한계좌 이용, 송금 요청, ARC 등록, 상태 기반 도움말 |
| 담당자 콘솔 | 신규/보류/완료 업무함, 온보딩 심사 패킷, 송금 사전심사 패킷, 일반계좌 전환 패킷, 승인/보완/거절 액션 |
| Agent Graph | Playbook 기반 온보딩, 문서 검증, 정착금융 이벤트 처리, Human Gate 대기/재개, ARC 전환 |
| Policy RAG | 한도제한계좌, 외국인 실명확인, 유학생/근로자 온보딩, 문서 불일치, 정착금융 거래 예외 정책 근거 검색 |
| Banking Sandbox | 제한계좌 발급, 입금, 정상 송금 즉시 처리, 위험 송금 `PENDING_REVIEW`, 담당자 승인 후 실행 |
| Realtime | 고객 화면과 담당자 업무함에 SSE 기반 상태 업데이트 및 알림 반영 |

## 시스템 구성

```text
web/ React + Vite
  - 고객 화면: JB은행 서비스 shell 안의 외국인 금융정착 플로우
  - 담당자 화면: 업무함과 심사 패킷 콘솔

src/arc_bridge_agent/
  - FastAPI API
  - LangGraph 기반 Agent workflow
  - Rule Engine
  - Policy RAG
  - LLM evidence / communication layer
  - SQLite persistence
  - Banking sandbox
  - SSE realtime broker

policy_corpus/
  - 정책 근거 corpus
  - 공개 근거 요약 + 업무 기준 문서
```

## 실행 환경

- Python 3.12 이상
- Node.js 20 이상
- OpenAI API key
- LlamaCloud API key

루트 `.env`에 다음 값을 설정합니다.

```text
OPENAI_API_KEY=...
OPENAI_MODEL=...
LLAMA_CLOUD_API_KEY=...
```

secret 값은 터미널 출력, 문서, 커밋에 남기지 않습니다.

## 설치

Backend:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

Frontend:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm install
```

## Policy Corpus 준비

담당자 패킷에 Policy RAG 근거를 표시하려면 정책 corpus를 SQLite에 ingest합니다.

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
$env:PYTHONPATH="src"
python -m arc_bridge_agent.policy ingest policy_corpus
```

검색 확인:

```powershell
python -m arc_bridge_agent.policy search "limited account pending review transfer exception"
```

## 서버 실행

Backend:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
$env:PYTHONPATH="src"
python -m uvicorn arc_bridge_agent.api.app:app --host 127.0.0.1 --port 8000 --reload
```

Frontend:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm run dev
```

접속:

```text
고객 서비스: http://127.0.0.1:5173/
담당자 콘솔: http://127.0.0.1:5173/officer
API 문서:    http://127.0.0.1:8000/docs
```

## API 영역

| 영역 | 대표 경로 |
|---|---|
| Case / workflow | `/cases`, `/cases/{case_id}/run` |
| Document upload | `/cases/{case_id}/document-files/batch` |
| Human Gate | `/cases/{case_id}/gates`, `/cases/{case_id}/gates/{gate_id}/decisions` |
| Officer inbox | `/officer/tasks` |
| Banking sandbox | `/banking/cases/{case_id}/limited-account`, `/banking/accounts/{account_id}/deposits`, `/banking/accounts/{account_id}/transfers` |
| Realtime events | `/events/customer/{case_id}`, `/events/officer` |
| Customer help | `/chat/customer/{case_id}/messages` |
| Demo seed | `/demo/cases/student`, `/demo/cases/foreign-worker` |

## 검증

Backend:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
$env:PYTHONPATH="src"
pytest -q
```

Frontend:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm run lint
npm test
npm run build
```

Windows에서 이미 생성된 `web/node_modules`를 WSL/bash로 실행하면 Vite/Rolldown native binding이 OS와 맞지 않아 실패할 수 있습니다. 이 경우 PowerShell에서 Windows Node로 실행합니다.

## 설계 원칙

- LLM은 금융 승인자가 아니라 Evidence Reasoning & Communication Layer로 사용합니다.
- Rule Engine은 정량 조건과 Playbook 기준을 평가합니다.
- Policy RAG는 담당자 검토에 필요한 규정 후보와 한계를 제공합니다.
- Human Gate는 승인, 보완 요청, 거절의 최종 업무 결정을 수행합니다.
- 위험 송금은 실행 후 사후 탐지가 아니라 실행 전 보류로 처리합니다.
- 고객 화면에는 내부 Agent 로그를 노출하지 않고, 담당자 화면에는 근거 중심 패킷을 제공합니다.
