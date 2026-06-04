# FastAPI SQLite Agent Backend 설계

## 1. 설계 목적

현재 `arc_bridge_agent`는 CLI demo 기준으로 agent graph를 끝까지 실행할 수 있는 상태이다. 다음 단계의 목적은 Web UI를 붙이기 전에, 기존 agent graph를 FastAPI 서버와 SQLite 저장소로 감싸서 외부 클라이언트가 case 생성, 문서 제출, graph 실행, Human Gate 결정, 상태 조회를 API로 수행할 수 있게 만드는 것이다.

1차 구현 범위는 다음과 같다.

| 구분 | 포함 여부 | 설명 |
|---|---:|---|
| FastAPI 서버 | O | agent backend API 제공 |
| SQLite 저장소 | O | case 상태, snapshot, gate, audit, document metadata 저장 |
| 현재 agent graph 연결 | O | 기존 node handler, Rule Engine, LLM, Banking Sandbox 재사용 |
| 구조화 문서 JSON 입력 | O | `ParsedDocument` 형태 입력을 우선 지원 |
| Human Gate 정지/재개 | O | 담당자 decision API로 workflow 재개 |
| 파일 업로드 | X | 2차 확장 범위 |
| Web UI | X | backend 안정화 이후 연결 |
| 실제 은행 API | X | 기존 Banking Sandbox 유지 |
| 인증/권한 | X | 제출용 agent backend 범위에서는 제외 |

## 2. 핵심 설계 판단

FastAPI 서버는 기존 demo graph를 단순히 HTTP로 감싸지 않는다. 기존 demo graph는 담당자 결정을 자동 주입하면서 끝까지 완주하도록 설계되어 있으므로, 백엔드에서는 Human Gate에서 실제로 멈추고 SQLite에 상태를 저장한 뒤 담당자 decision API로 재개하는 구조가 필요하다.

따라서 1차 백엔드에는 별도의 `WorkflowRunner`를 둔다.

```text
FastAPI
  -> AgentService
      -> WorkflowRunner
          -> 기존 node handler 실행
          -> Human Gate 도달 시 중지
          -> SQLite에 state snapshot 저장
          -> 담당자 decision 입력 후 재개
```

`WorkflowRunner`는 agent의 판단자가 아니다. 판단은 기존 agent 구성요소가 담당한다.

| 계층 | 책임 |
|---|---|
| Agent Nodes | 금융 온보딩 업무 단계 실행 |
| Rule Engine | 문서 충족 여부, 거래 예외, route 기준 평가 |
| LLM Evidence Reasoning | 비정형 의미 해석, 보완 질문, 담당자 검토 패킷, 복구 안내 생성 |
| Human Gate | 승인, 보완 요청, 수동 검토, 거절 등 최종 업무 판단 |
| WorkflowRunner | API 환경에서 node 실행, 정지, 저장, 재개 관리 |
| SQLite Repository | 상태 snapshot, gate, audit, document metadata 저장 |
| FastAPI Layer | HTTP request/response, validation, 오류 응답 변환 |

이 구조는 자유형 챗봇 agent가 아니라, 금융 도메인에 맞는 governed agentic workflow이다.

## 3. 전체 아키텍처

```mermaid
flowchart TD
    Client["Client / Future Web UI"]
    API["FastAPI API Layer"]
    Service["AgentService"]
    Runner["WorkflowRunner"]
    Repo["SQLite Repository"]
    Nodes["Existing Agent Nodes"]
    Rules["Rule Engine"]
    LLM["LLM Evidence Reasoning"]
    Bank["Banking Sandbox"]
    Gate["Human Gate Tasks"]

    Client --> API
    API --> Service
    Service --> Runner
    Service --> Repo
    Runner --> Nodes
    Nodes --> Rules
    Nodes --> LLM
    Nodes --> Bank
    Runner --> Repo
    Repo --> Gate
    API --> Gate
```

권장 패키지 구조는 다음과 같다.

```text
src/arc_bridge_agent/
  api/
    __init__.py
    app.py
    dependencies.py
    routes/
      __init__.py
      cases.py
      documents.py
      gates.py
      audit.py
      demo.py
    schemas.py
  persistence/
    __init__.py
    database.py
    models.py
    repositories.py
  services/
    __init__.py
    agent_service.py
    workflow_runner.py
```

기존 `workflow/`, `schemas.py`, `rules.py`, `llm.py`, `banking.py`, `playbooks.py`는 유지한다. API/DB 계층은 기존 agent core 위에 얹는 adapter 역할을 한다.

## 4. WorkflowRunner 설계

`WorkflowRunner`는 기존 `NODE_HANDLERS`를 재사용하되, LangGraph demo 실행처럼 끝까지 자동 진행하지 않고 API용 실행 상태를 관리한다.

### 4.1 실행 단위

Runner는 다음 입력을 받는다.

```text
case_id
playbook_id
CaseState snapshot
current_node 또는 resume_node
runtime payload
```

Runner는 node를 하나씩 실행하고, 매 node 실행 후 SQLite에 snapshot을 남긴다. 다음 조건 중 하나를 만나면 실행을 멈춘다.

| 중지 조건 | run_status | 설명 |
|---|---|---|
| Human Gate 생성 | `waiting_human` | 담당자 decision 필요 |
| terminal node 도달 | `completed` 또는 `failed` | case 종료 |
| 오류 발생 | `failed` | 오류 내용 audit 기록 |

### 4.2 Gate 정지 지점

1차 백엔드에서는 다음 세 가지 Human Gate를 모두 포함한다.

| gate_type | source_node | decision 적용 node | 설명 |
|---|---|---|---|
| `onboarding_officer_decision` | `wait_for_officer_decision` | `apply_officer_decision` | 서류 검증 후 제한계좌 승인/보완/거절 |
| `transaction_exception_review` | `wait_for_exception_review` | `apply_exception_decision` | 8주 정착금융 모드 거래 예외 검토 |
| `arc_conversion_decision` | `wait_for_conversion_decision` | `apply_conversion_decision` | ARC 제출 후 일반 계좌 전환 검토 |

기존 demo node는 위 지점에서 자동 decision을 만들지만, API runtime에서는 자동 decision을 사용하지 않는다. Runner는 해당 gate source node에서 검토 패킷을 만든 뒤 `human_gate_tasks`에 pending task를 저장하고 멈춘다.

구현 시에는 demo용 `wait_*` node의 자동 decision 주입과 API용 gate 정지를 분리해야 한다. 권장 규칙은 다음과 같다.

| gate_type | API Runner 처리 |
|---|---|
| `onboarding_officer_decision` | `create_review_packet` 실행 후 다음 node가 `wait_for_officer_decision`이면 demo wait node를 호출하지 않고, `state.review_packet`을 기준으로 pending gate를 만든다. `state.onboarding_status`는 `OFFICER_DECISION_PENDING`으로 저장한다. |
| `transaction_exception_review` | `wait_for_exception_review`의 packet 생성 로직과 demo decision 생성 로직을 helper로 분리한다. API Runner는 exception review packet만 생성하고 `pending_exception_decision`은 만들지 않는다. |
| `arc_conversion_decision` | `create_conversion_packet` 실행 후 다음 node가 `wait_for_conversion_decision`이면 demo wait node를 호출하지 않고, `state.conversion_packet`을 기준으로 pending gate를 만든다. |

CLI demo의 자동 완주 동작은 유지한다. 즉, demo graph에서는 기존 자동 decision node를 사용할 수 있고, FastAPI runtime에서만 gate-aware handling을 적용한다.

### 4.3 Decision 이후 재개

담당자 decision API가 호출되면 다음 순서로 진행한다.

```text
1. pending gate 조회
2. decision_payload_json 저장
3. CaseState snapshot 복원
4. runtime payload에 pending decision 주입
5. apply_*_decision node부터 재개
6. 다음 gate 또는 terminal 상태까지 실행
```

decision 주입 키는 기존 node 계약을 따른다.

| gate_type | payload key | model |
|---|---|---|
| `onboarding_officer_decision` | `pending_officer_decision` | `OfficerDecisionRecord` |
| `transaction_exception_review` | `pending_exception_decision` | `ExceptionReviewDecision` |
| `arc_conversion_decision` | `pending_conversion_decision` | `ConversionDecisionRecord` |

## 5. SQLite 저장 설계

SQLite는 `CaseState` 전체 snapshot과 조회용 핵심 테이블을 함께 사용하는 혼합 구조로 설계한다. agent schema가 계속 진화할 수 있으므로 모든 필드를 완전 정규화하지 않는다.

### 5.1 cases

case의 최신 상태를 빠르게 조회하기 위한 테이블이다.

| 컬럼 | 설명 |
|---|---|
| `case_id` | case 식별자 |
| `playbook_id` | `student`, `foreign_worker` 등 |
| `applicant_name` | 신청자 이름 |
| `onboarding_status` | 최신 `CaseState.onboarding_status` |
| `playbook_status` | 최신 `CaseState.playbook_status` |
| `current_node` | 마지막 실행 node |
| `next_node` | 다음 실행 예정 node |
| `run_status` | `created`, `running`, `waiting_human`, `completed`, `failed` |
| `created_at` | 생성 시각 |
| `updated_at` | 수정 시각 |

### 5.2 case_snapshots

Runner 재개를 위한 핵심 테이블이다.

| 컬럼 | 설명 |
|---|---|
| `snapshot_id` | snapshot 식별자 |
| `case_id` | case 식별자 |
| `state_json` | `CaseState.model_dump(mode="json")` 결과 |
| `payload_json` | 재개에 필요한 runtime payload 중 직렬화 가능한 값 |
| `current_node` | snapshot 생성 시점의 node |
| `next_node` | 다음 실행 예정 node |
| `created_at` | 생성 시각 |

`config`, `reasoning_client`, `audit_logger` 같은 런타임 객체는 DB에 저장하지 않는다. 재개 시 `AppConfig.from_env()`와 FastAPI dependency에서 다시 구성한다.

### 5.3 human_gate_tasks

Human Gate 대기열이다.

| 컬럼 | 설명 |
|---|---|
| `gate_id` | gate 식별자 |
| `case_id` | case 식별자 |
| `gate_type` | gate 종류 |
| `status` | `pending`, `resolved` |
| `source_node` | gate를 만든 node |
| `resume_node` | decision 이후 재개할 node |
| `source_packet_id` | review packet, exception packet, conversion packet id |
| `summary` | 담당자 화면용 요약 |
| `decision_payload_json` | 담당자 decision |
| `created_at` | 생성 시각 |
| `resolved_at` | 해결 시각 |

### 5.4 audit_events

기존 `JsonlAuditLogger`와 같은 `AuditEvent` 계약을 SQLite에도 저장한다.

| 컬럼 | 설명 |
|---|---|
| `event_id` | audit event 식별자 |
| `case_id` | case 식별자 |
| `event_type` | 이벤트 타입 |
| `actor_type` | `agent`, `rule_engine`, `llm`, `officer`, `user` 등 |
| `message` | 이벤트 설명 |
| `payload_json` | 이벤트 payload |
| `created_at` | 생성 시각 |

API backend에서는 `SqliteAuditLogger` 또는 repository 기반 audit writer를 추가하고, 기존 JSONL logger는 CLI demo용으로 유지한다.

### 5.5 documents

1차 구현에서는 구조화 JSON 문서만 저장한다.

| 컬럼 | 설명 |
|---|---|
| `document_id` | 문서 식별자 |
| `case_id` | case 식별자 |
| `document_type` | 문서 타입 |
| `source_type` | `structured_json` |
| `parsed_document_json` | `ParsedDocument` JSON |
| `file_path` | 1차 구현에서는 null |
| `file_hash` | 1차 구현에서는 null |
| `created_at` | 생성 시각 |

파일 업로드 확장 시 `source_type=uploaded_file`, `file_path`, `file_hash`를 사용한다.

### 5.6 transactions

Banking Sandbox 이벤트 조회를 위한 보조 테이블이다.

| 컬럼 | 설명 |
|---|---|
| `transaction_id` | 거래 식별자 |
| `case_id` | case 식별자 |
| `event_json` | `TransactionEvent` JSON |
| `status` | 최신 거래 상태 |
| `created_at` | 생성 시각 |

## 6. API Endpoint 설계

### 6.1 Case

```text
POST /cases
GET  /cases/{case_id}
```

`POST /cases`는 playbook과 applicant 정보를 받아 `CaseState`를 생성하고 `run_status=created`로 저장한다.

요청 예시:

```json
{
  "playbook_id": "student",
  "applicant": {
    "applicant_id": "applicant-001",
    "name": "ZHANG WEI",
    "nationality": "CN",
    "preferred_language": "English"
  }
}
```

응답 예시:

```json
{
  "case_id": "case-student-1234abcd",
  "playbook_id": "student",
  "run_status": "created",
  "onboarding_status": "CASE_CREATED"
}
```

### 6.2 Documents

```text
POST /cases/{case_id}/documents
```

1차 구현에서는 `ParsedDocument` JSON을 입력받는다. API는 해당 문서를 `documents` 테이블과 `CaseState.documents`에 반영한 뒤 snapshot을 남긴다.

요청 예시:

```json
{
  "document": {
    "document_id": "doc-passport-1",
    "document_type": "passport",
    "fields": [],
    "raw_text_ref": "structured:doc-passport-1"
  }
}
```

### 6.3 Run

```text
POST /cases/{case_id}/run
```

case를 다음 Human Gate 또는 terminal 상태까지 실행한다.

응답 예시는 다음과 같다.

```json
{
  "case_id": "case-student-1234abcd",
  "run_status": "waiting_human",
  "current_node": "wait_for_officer_decision",
  "next_node": "apply_officer_decision",
  "gate": {
    "gate_id": "gate-001",
    "gate_type": "onboarding_officer_decision",
    "status": "pending"
  }
}
```

### 6.4 Human Gates

```text
GET  /cases/{case_id}/gates
POST /cases/{case_id}/gates/{gate_id}/decisions
```

`GET /cases/{case_id}/gates`는 pending/resolved gate 목록을 반환한다.

`POST /cases/{case_id}/gates/{gate_id}/decisions`는 gate type에 맞는 decision payload를 저장하고 workflow를 재개한다.

onboarding decision 예시:

```json
{
  "decision_type": "APPROVED_LIMITED_ACCOUNT",
  "decision_reason": "Officer confirmed evidence and approved limited-account activation.",
  "reviewed_findings": ["finding-001"]
}
```

transaction exception decision 예시:

```json
{
  "decision": "APPROVE_EXCEPTION",
  "officer_notes": "Officer reviewed the transaction evidence and approved exception handling."
}
```

ARC conversion decision 예시:

```json
{
  "decision": "APPROVED_CONVERSION",
  "decision_reason": "ARC identity matched onboarding history."
}
```

### 6.5 Audit and Snapshots

```text
GET /cases/{case_id}/audit-events
GET /cases/{case_id}/snapshots
```

제출용 데모와 디버깅을 위해 audit event와 snapshot 조회를 제공한다. snapshot 조회는 민감 정보가 포함될 수 있으므로 운영 환경에서는 권한 제어가 필요하지만, 1차 범위에서는 인증/권한을 제외한다.

### 6.6 Demo Helper

```text
POST /demo/cases/{playbook_id}
```

sample applicant와 sample documents를 사용해 빠르게 case를 생성한다. 이 endpoint는 제출 시 시연 편의를 위한 helper이며, core API는 아니다.

## 7. 실행 시나리오

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI
    participant S as AgentService
    participant R as WorkflowRunner
    participant DB as SQLite
    participant H as Human Officer

    C->>API: POST /cases
    API->>S: create_case
    S->>DB: save CaseState snapshot
    C->>API: POST /cases/{case_id}/documents
    API->>S: add structured document
    S->>DB: save document and snapshot
    C->>API: POST /cases/{case_id}/run
    API->>R: run_until_gate_or_done
    R->>DB: save snapshots per step
    R->>DB: create pending human_gate_task
    API-->>C: waiting_human
    H->>API: POST /cases/{case_id}/gates/{gate_id}/decisions
    API->>S: resolve_gate
    S->>DB: store decision
    S->>R: resume from apply decision node
    R->>DB: save snapshots per step
    API-->>H: next gate or completed
```

## 8. 오류 처리

| 상황 | 처리 |
|---|---|
| case 없음 | `404 Not Found` |
| 지원하지 않는 playbook | `400 Bad Request` |
| 잘못된 document schema | `422 Unprocessable Entity` |
| pending gate 없음 | `404 Not Found` |
| gate type과 decision schema 불일치 | `422 Unprocessable Entity` |
| 이미 resolved된 gate에 decision 재제출 | `409 Conflict` |
| workflow 실행 중 예외 | `500 Internal Server Error`, case `run_status=failed`, audit 기록 |
| 필수 env 누락 | 서버 시작 또는 첫 LLM 호출 시 명확한 설정 오류 반환 |

## 9. 테스트 계획

1차 구현 완료 기준은 다음 테스트로 검증한다.

| 테스트 | 기대 결과 |
|---|---|
| case 생성 | `cases`, `case_snapshots` 저장 |
| structured document 추가 | `documents` 저장 및 `CaseState.documents` 반영 |
| run 실행 | onboarding gate에서 `waiting_human` 상태로 정지 |
| onboarding decision 제출 | 제한계좌 활성화 후 settlement 단계로 재개 |
| transaction exception gate | pending gate 생성 후 decision으로 재개 |
| ARC conversion gate | pending gate 생성 후 decision으로 재개 |
| completed 도달 | `run_status=completed`, `CaseState.onboarding_status=COMPLETED` |
| audit 조회 | SQLite audit event 반환 |
| snapshot 복원 | 최신 snapshot으로 `CaseState` 복원 가능 |

테스트는 기존 `pytest` 기반을 유지하고, API 계층은 FastAPI `TestClient` 또는 `httpx` test client로 검증한다.

## 10. 2차 확장

1차 backend 안정화 이후 다음 기능을 붙인다.

| 확장 | 설명 |
|---|---|
| 파일 업로드 | `multipart/form-data`로 PDF/이미지 업로드 |
| Local file storage | `storage/uploads/{case_id}/{document_id}` 구조 |
| LlamaParse 연결 | 업로드 파일에서 구조화 문서 생성 |
| Frontend | 고객/담당자 화면 연결 |
| 인증/권한 | 고객, 담당자, 관리자 role 분리 |
| Postgres 전환 | SQLite repository 계약 유지 후 DB 교체 |
| 실제 Banking API | Banking Sandbox adapter를 실제 API adapter로 교체 |

## 11. 구현 지침 요약

1차 구현에서는 기존 agent core를 크게 바꾸지 않는다. FastAPI, SQLite, WorkflowRunner, repository, API schema를 새 계층으로 추가한다.

구현 우선순위는 다음과 같다.

```text
1. FastAPI/SQLite 의존성 추가
2. persistence 계층 생성
3. API request/response schema 생성
4. WorkflowRunner 생성
5. AgentService 생성
6. endpoint 구현
7. SQLite audit writer 추가
8. demo helper endpoint 추가
9. pytest API 테스트 추가
10. CLI demo 회귀 테스트 유지
```

완료 후 검증 명령은 다음을 기준으로 한다.

```powershell
pytest
python -m arc_bridge_agent.demo student
python -m arc_bridge_agent.demo foreign_worker
```
