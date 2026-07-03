# ARC Bridge Agent

> JB금융그룹 **Fin:AI Challenge** 출품작 — 외국인 고객의 입국 초기(Pre-ARC) 금융 정착을 돕는 Human-in-the-loop 에이전트 런타임

한국에 막 입국한 유학생과 근로자는 외국인등록증(ARC)이 나오기 전까지 계좌 개설, 송금, 급여 수령 등 기본 금융에서 반복적으로 막힙니다. ARC Bridge Agent는 이 공백 구간을 다루는 데모 서비스입니다. 고객은 실제 은행 앱과 같은 화면에서 신청 → 서류 제출 → 제한계좌 이용 → 송금 → ARC 등록 → 일반계좌 전환을 이어가고, 담당자는 별도 콘솔에서 에이전트가 구성한 **근거 중심 심사 패킷**을 검토해 최종 결정을 내립니다.

## 기획 배경: JB금융의 실제 Pre-ARC 계좌 개설 추진

이 프로젝트는 가상의 시나리오가 아니라 **JB금융그룹이 실제로 추진 중인 사업**을 모델로 합니다. JB금융은 2026년 3월 23일 국회에서 열린 '외국인 디지털 신원확인 기반 금융서비스 혁신' 토론회에서 **장기 체류 외국인·재외동포 전용 비대면 계좌 개설 시범사업**을 발표하고, 전북은행·광주은행을 통해 금융위원회 혁신금융서비스 지정을 신청하겠다고 밝혔습니다.

발표의 핵심 문제의식과 이 레포의 구현이 일대일로 대응합니다.

| JB금융 발표 내용 | 이 레포의 구현 |
|---|---|
| 입국 후 ARC 발급까지 **최대 8주**의 금융 공백 (통신·보험·공과금 불편) | 8주 정착금융 모드 — ARC 발급 전 구간의 거래 시나리오 (`docs/8주 정착금융 모드 상세 설계.md`) |
| 91일 이상 장기체류 외국인 대상, 여권 정보·외국인 식별번호·생체인증 기반 신원확인 | 유학생(D-2)·외국인 근로자 Playbook, 여권·비자·재학/재직 증빙 서류 검증 파이프라인 (생체인증·법무부 연동은 데모 범위 외) |
| **거래한도 제한형 계좌**로 리스크 통제 | 일일 송금 한도가 걸린 제한계좌 + 한도 초과·수취인 불일치 거래의 실행 전 보류 |
| 신원 미확정 구간의 안전장치 필요 | 3단계 Human Gate (온보딩 심사 → 거래 예외 심사 → ARC 전환 심사) |
| ARC 발급 후 정식 금융으로 연결 | ARC 등록 → 담당자 동일성 확인 체크포인트 → 일반계좌 전환 심사 플로우 |

JB금융은 국내 체류 외국인 260만+ 명 시장에서 외국인 대출 잔액 1조 원을 돌파(점유율 70%+)했고, BRAVO KOREA 고객센터·외국인 금융 플랫폼 등으로 대출을 넘어 **정착 금융**으로 확장 중입니다. ARC Bridge Agent는 이 전략의 다음 단계인 "ARC 발급 전 계좌 개설"이 실제 운영될 때 필요한 **심사 자동화 + 담당자 최종 결정** 구조를 에이전트 런타임으로 구현한 것입니다.

> 참고 기사: [JB금융, 외국인 금융시장 확대…비대면 계좌 개설 추진 (에너지경제, 2026-03)](https://m.ekn.kr/view.php?key=20260327023051858) · [JB금융, 외국인 금융 선점 나선다…비대면 계좌 시범 추진 (서울경제TV, 2026-03)](https://www.sentv.co.kr/article/view/sentv202603270051) · [JB금융, 대출 넘어 '정착 금융'으로 확장 (녹색경제신문)](https://www.greened.kr/news/articleView.html?idxno=341352) · [JB금융, 외국인 대출 1조 돌파 (머니투데이, 2026-03)](https://www.mt.co.kr/finance/2026/03/19/2026031815214468783)

## 핵심 설계: 금융 판단을 LLM에 맡기지 않는다

```mermaid
flowchart LR
    subgraph Agent["Agent Runtime"]
        RE["Rule Engine<br/>정량 판정"]
        RAG["Policy RAG<br/>규정 근거 검색"]
        LLM["LLM<br/>설명·패킷 초안"]
    end
    DOC["서류 · 거래 이벤트"] --> RE
    RE --> RAG --> LLM
    LLM --> HG["Human Gate<br/>담당자 최종 결정"]
    HG -->|승인 · 보완 · 거절| FLOW["워크플로 재개"]
```

역할이 계층별로 분리되어 있고, 서로의 경계를 넘지 않습니다.

| 계층 | 책임 | 하지 않는 것 |
|---|---|---|
| **Rule Engine** | Playbook 기준의 정량 판정 (서류 요건, 한도, 수취인/지급자 일치, 증빙 유무) | 자연어 해석 |
| **Policy RAG** | 판정 근거가 되는 규정 문서 후보와 한계(limitations) 검색·연결 | 판정 자체 |
| **LLM** | 고객 안내문과 담당자 검토 패킷 **초안** 작성 (금지문구 필터 통과 필수) | 승인/거절 결정 |
| **Human Gate** | 온보딩 심사 · 거래 예외 심사 · ARC 전환 심사 3종에서 담당자가 최종 결정 | — |

위험 거래는 **실행 후 사후 탐지가 아니라 실행 전 보류**로 처리합니다. 한도 초과 송금, 수취인 불일치, 급여 지급자 불일치 입금은 모두 `PENDING_REVIEW`로 잔액에 반영되지 않은 채 담당자 게이트에 올라가고, 승인 시에만 실행됩니다.

## 서비스 흐름

```text
고객 신청 → 서류 업로드·파싱(LlamaParse) → Rule/Policy RAG/LLM 근거 구성
  → [Human Gate ①] 담당자 온보딩 심사 → 제한계좌 발급
  → 입금·송금 (위험 거래는 실행 전 보류)
  → [Human Gate ②] 담당자 거래 예외 심사
  → ARC 등록 → [Human Gate ③] 일반계좌 전환 심사 → 전환 완료
```

## 화면 구성

| 채널 | 제공 기능 |
|---|---|
| **고객 서비스** (`/`) | 언어 선택(한/영/중), 신청 정보 입력, 필수 서류 제출, 진행 단계 레일, 제한계좌 입출금·송금, ARC 등록, 상태 기반 챗봇 도움말(대화 맥락 유지) |
| **담당자 콘솔** (`/officer`) | 신규/완료 업무함(실제 심사 패킷 기반 요약), 온보딩·송금 예외·ARC 전환 심사 패킷, 판단 근거·리스크 신호·정책 참조, 담당자 사유 입력 기반 승인·보완 요청·거절 액션 |

두 화면 모두 SSE 실시간 이벤트로 상태 변화가 즉시 반영됩니다. 고객 화면에는 내부 에이전트 로그를 노출하지 않고, 담당자 화면에만 근거 중심 패킷을 제공합니다.

## 시스템 구성

```text
web/                      React 19 + TypeScript + Vite
  src/routes/               고객 플로우 · 담당자 콘솔 라우트
  src/domain/               journey 상태머신, 패킷 뷰 모델, 다국어 사전
  src/hooks/                워크스페이스 상태, SSE, 업무함

src/arc_bridge_agent/     Python 3.12 + FastAPI
  api/                      REST API (케이스, 게이트, 뱅킹, 이벤트, 챗)
  workflow/                 노드 단위 워크플로 (단일 전이 테이블 → API 러너 + CLI용 LangGraph 그래프 생성)
  services/                 WorkflowRunner, AgentService, Mock Banking, 챗, SSE
  persistence/              SQLAlchemy + SQLite (WAL), 스냅샷·감사 로그
  rules.py                  Rule Engine
  policy_rag.py             Policy RAG (임베딩 검색 + 근거 조립)
  llm.py                    LLM evidence layer (금지문구 가드, 재시도)
  playbook_configs/         유학생 · 외국인 근로자 Playbook (YAML)

policy_corpus/            정책 근거 corpus (Markdown, ingest 대상)
docs/                     설계 문서 (아키텍처, 책임 경계, API 계약 등)
```

워크플로는 전이 테이블 기반의 `WorkflowRunner`가 실행합니다. Human Gate 노드에서 정지해 상태를 SQLite에 영속하고, 담당자 결정이 들어오면 해당 지점부터 재개합니다. 실행 도중 실패하면 게이트를 자동으로 다시 열고, 재시도는 **실패한 노드부터** 이어가므로 이미 커밋된 단계(계좌 발급, 거래 이벤트)가 중복 실행되지 않습니다.

## 신뢰성 장치

- **케이스 단위 락 + SQLite WAL** — 동시 요청이 같은 케이스 상태를 밟지 않도록 직렬화
- **부분 유니크 인덱스** — 케이스당 pending 게이트는 항상 1개 (DB 레벨 보장)
- **상태 변경 단일 트랜잭션** — 케이스 진행·거래·스냅샷이 원자적으로 커밋
- **LLM 출력 검증** — JSON 스키마 검증 + 교정 재시도, 금지문구(승인 확정 표현 등) 치환
- **챗봇 발언 통제** — 고객 챗봇 답변에서 승인/거절 확정 발언이 감지되면 안전 답변으로 대체
- **서버측 감사 액터 확정** — 클라이언트가 결정 주체(`decided_by`)를 위조할 수 없음
- **감사 로그 · 상태 스냅샷** — 모든 판정과 게이트 결정이 케이스 이력으로 남음

## 데모 범위

정직한 평가를 위해 데모가 가정하는 경계를 명시합니다.

- 은행 코어(계좌·잔액·거래)는 **mock sandbox**입니다 — 실제 계정계 연동 없음
- `policy_corpus/`는 공개 자료를 참고해 작성한 **데모용 정책 문서**입니다 — 실제 내부 규정 아님
- 담당자 콘솔 인증/인가는 데모 범위 외입니다 (감사 액터는 서버가 확정)
- 생체인증·법무부 신원확인 연동은 시나리오상 가정으로 처리합니다

## 실행 방법

### 요구 사항

- Python 3.12+, Node.js 20+
- OpenAI API key, LlamaCloud API key

루트에 `.env` 파일을 만들고 다음 값을 설정합니다. (secret은 커밋·출력에 남기지 않습니다)

```text
OPENAI_API_KEY=...
OPENAI_MODEL=...
LLAMA_CLOUD_API_KEY=...
```

### 설치

```bash
# Backend (루트에서)
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Frontend
cd web
npm install
```

### Policy Corpus ingest

담당자 패킷에 Policy RAG 근거를 표시하려면 정책 corpus를 한 번 ingest합니다.

```bash
python -m arc_bridge_agent.policy ingest policy_corpus

# 검색 확인
python -m arc_bridge_agent.policy search "limited account pending review transfer exception"
```

### 서버 실행

```bash
# Backend
python -m uvicorn arc_bridge_agent.api.app:app --host 127.0.0.1 --port 8000 --reload

# Frontend (별도 터미널)
cd web
npm run dev
```

| 접속 | URL |
|---|---|
| 고객 서비스 | http://127.0.0.1:5173/ |
| 담당자 콘솔 | http://127.0.0.1:5173/officer |
| API 문서 (Swagger) | http://127.0.0.1:8000/docs |

데모 시드 케이스가 필요하면 `POST /demo/cases/student` 또는 `POST /demo/cases/foreign_worker`로 서류가 채워진 케이스를 바로 만들 수 있고, UI 없이 전체 플로우를 확인하려면 CLI 데모(`arc-bridge-demo`)를 실행합니다.

## API 요약

| 영역 | 대표 경로 |
|---|---|
| 케이스 / 워크플로 | `POST /cases`, `POST /cases/{case_id}/run` |
| 서류 업로드 | `POST /cases/{case_id}/document-files/batch` |
| Human Gate | `GET /cases/{case_id}/gates`, `POST /cases/{case_id}/gates/{gate_id}/decisions` |
| 담당자 업무함 | `GET /officer/tasks` |
| Banking sandbox | `POST /banking/cases/{case_id}/limited-account`, `POST /banking/accounts/{account_id}/deposits`, `POST /banking/accounts/{account_id}/transfers` |
| 실시간 이벤트 (SSE) | `GET /events/customer/{case_id}`, `GET /events/officer` |
| 고객 챗봇 | `POST /chat/customer/{case_id}/messages` |
| 데모 시드 | `POST /demo/cases/student`, `POST /demo/cases/foreign_worker` |

전체 스키마는 실행 후 `/docs`에서 확인할 수 있습니다.

## 테스트

백엔드·프론트 합계 190여 개의 자동화 테스트가 워크플로 재개, 게이트 중복 방지, 거래 보류/승인, 금지문구 가드, 화면 상태 전환을 커버합니다.

```bash
# Backend
pytest

# Frontend
cd web
npm run lint
npm test
npm run build
```

GitHub Actions CI(`.github/workflows/ci.yml`)가 push/PR마다 백엔드 pytest와 프론트 lint·test·build를 실행합니다.

> Windows에서 생성한 `web/node_modules`를 WSL/bash에서 실행하면 네이티브 바인딩 불일치로 실패할 수 있습니다. 생성한 OS와 같은 환경에서 실행하세요.

## 설계 문서

`docs/`에 설계 근거가 정리되어 있습니다. 시작점으로 추천하는 문서:

- `Agent 책임 경계.md`, `Rule LLM Human Gate 경계.md` — 계층 분리 원칙
- `agent 구현 계약서.md` — 노드·판정·게이트 계약
- `FastAPI SQLite Agent Backend 설계.md`, `node 설계.md` — 백엔드 구조
- `Policy RAG Agent 설계.md`, `거래 예외 Policy RAG 확장 설계.md` — 근거 검색 설계
- `Mock Banking API 설계.md`, `8주 정착금융 모드 상세 설계.md` — 정착금융 시나리오
