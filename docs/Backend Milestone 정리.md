# Backend Milestone 정리

작성일: 2026-06-06

이 문서는 Arc Bridge Agent backend가 현재 어디까지 구현되었는지, 프론트엔드 연결 전에 어떤 기능을 사용할 수 있는지, 남은 backend 작업이 무엇인지 정리한다.

## 1. 현재 결론

현재 backend milestone은 다음 상태로 볼 수 있다.

```text
Agent core + FastAPI + SQLite + Mock Banking API + Policy RAG + 거래 예외 RAG
= 프론트엔드가 붙을 수 있는 backend 기반 구현 완료
```

아직 구현되지 않은 것은 Web UI, 실제 은행 API, 운영용 인증/권한, policy corpus 관리 UI/API, vector DB, 배포/운영 자동화다.

## 2. 완료된 backend 범위

| 영역 | 상태 | 내용 |
|---|---:|---|
| Agent graph core | 완료 | 학생/외국인 근로자 Playbook이 같은 graph에서 실행된다. |
| Rule Engine | 완료 | 문서 검증, 거래 예외, route key 산출을 담당한다. |
| LLM Evidence Reasoning | 완료 | 보완 요청, 담당자 검토 요약, 복구 안내, policy-grounded assessment 생성에 사용된다. |
| Human Gate | 완료 | 온보딩, 거래 예외, ARC 전환 결정에서 workflow가 멈추고 decision API로 재개된다. |
| FastAPI backend | 완료 | case, document, run, gate, audit, banking API를 제공한다. |
| SQLite repository | 완료 | case snapshot, document, audit, human gate, banking ledger, policy corpus/RAG 기록을 저장한다. |
| LlamaParse file pipeline | 완료 | 단일 파일 및 여러 파일 batch upload 후 `ParsedDocument`로 변환해 CaseState에 반영한다. |
| Mock Banking API | 완료 | 제한계좌 발급, 입금, 송금, 거래 내역, 위험 송금 PENDING_REVIEW 보류를 제공한다. |
| Onboarding Policy RAG | 완료 | 정책 corpus 검색 결과를 `ReviewPacket.policy_assessment`에 첨부한다. |
| Transaction Exception Policy RAG | 완료 | 위험 송금/거래 예외 검토 전 policy refs를 검색하고 `ExceptionReviewPacket` 및 API 응답에 첨부한다. |
| Policy corpus CLI | 완료 | `python -m arc_bridge_agent.policy ingest/search/list`로 corpus ingest와 검색을 수행한다. |

## 3. API 표면

### 3.1 Case / Workflow

| Method | Path | 역할 |
|---|---|---|
| POST | `/cases` | 새 case 생성 |
| GET | `/cases/{case_id}` | case 상세 및 현재 state 조회 |
| POST | `/cases/{case_id}/run` | workflow를 다음 Human Gate 또는 완료 지점까지 실행 |
| POST | `/demo/cases/{playbook_id}` | demo fixture 기반 case 생성 |

### 3.2 Documents

| Method | Path | 역할 |
|---|---|---|
| POST | `/cases/{case_id}/documents` | 구조화된 `ParsedDocument` 직접 저장 |
| POST | `/cases/{case_id}/document-files` | 단일 파일 업로드 후 LlamaParse 파싱 |
| POST | `/cases/{case_id}/document-files/batch` | 여러 파일 업로드 후 순차 LlamaParse 파싱 |
| GET | `/cases/{case_id}/documents` | case 문서 목록 조회 |

### 3.3 Human Gates / Audit

| Method | Path | 역할 |
|---|---|---|
| GET | `/cases/{case_id}/gates` | pending/completed Human Gate 조회 |
| POST | `/cases/{case_id}/gates/{gate_id}/decisions` | 담당자 decision 제출 후 workflow 재개 |
| GET | `/cases/{case_id}/audit-events` | SQLite audit event 조회 |
| GET | `/cases/{case_id}/snapshots` | case snapshot history 조회 |

### 3.4 Mock Banking

| Method | Path | 역할 |
|---|---|---|
| POST | `/banking/cases/{case_id}/limited-account` | 제한계좌 발급 |
| GET | `/banking/accounts/{account_id}` | 계좌 조회 |
| POST | `/banking/accounts/{account_id}/deposits` | 입금 생성 |
| POST | `/banking/accounts/{account_id}/transfers` | 송금 사전심사 및 실행/보류 |
| GET | `/banking/accounts/{account_id}/transactions` | banking ledger 거래 내역 조회 |

## 4. Backend workflow 구조

### 4.1 API runtime

FastAPI runtime은 CLI demo graph처럼 담당자 결정을 자동 주입하지 않는다. `WorkflowRunner`가 node를 하나씩 실행하고, Human Gate source node에 도달하면 SQLite에 gate를 만들고 멈춘다.

```mermaid
flowchart TD
    API["FastAPI API"] --> Service["AgentService"]
    Service --> Runner["WorkflowRunner"]
    Runner --> Nodes["Agent Nodes"]
    Nodes --> Rule["Rule Engine"]
    Nodes --> LLM["LLM Evidence Reasoning"]
    Nodes --> RAG["Policy RAG"]
    Runner --> Repo["SQLite Repository"]
    Repo --> Gate["Human Gate"]
    Gate --> Decision["Decision API"]
    Decision --> Runner
```

### 4.2 거래 예외 RAG 경로

거래 예외 route 중 `officer_review_required`, `manual_review_required`만 RAG node를 거친다. 정상 거래와 고객 보완 필요 거래는 기존 흐름을 유지한다.

```text
route_after_exception
  transaction_normal          -> update_transaction_status
  user_supplement_required    -> update_transaction_status
  officer_review_required     -> retrieve_transaction_policy_context
  manual_review_required      -> retrieve_transaction_policy_context

retrieve_transaction_policy_context
-> create_transaction_policy_assessment
-> wait_for_exception_review
```

## 5. RAG / Rule / Human Gate 경계

현재 구현 경계는 다음과 같다.

| 계층 | 책임 | 하지 않는 일 |
|---|---|---|
| Rule Engine | 위험 여부, reason code, route 산출 | 자연어 설명 생성 |
| Policy RAG | 내부/공개 규정 근거 검색, 담당자 체크포인트 생성 | 승인/거절/차단 결정 |
| LLM | 비정형 해석, 설명, 보완 질문, policy-grounded summary 생성 | 최종 금융 판단 |
| Human Gate | 담당자 최종 decision 입력 | 자동 승인/자동 거절 |
| Mock Banking | ledger 상태 기록, 위험 송금 보류 | 실제 은행 송금 |

위험 송금은 RAG 실패 또는 corpus 없음이 발생해도 `SUCCESS`가 되지 않는다. corpus가 없으면 hallucinated policy 없이 `limitations`가 남고, 송금은 `PENDING_REVIEW`로 유지된다.

## 6. 현재 검증 상태

Goal 4 완료 시점의 검증 결과는 다음과 같다.

| 명령 | 결과 |
|---|---|
| `python -m arc_bridge_agent.policy ingest policy_corpus` | `ingested=6 chunks=31` |
| `python -m arc_bridge_agent.policy search "limited account pending review transfer exception"` | `settlement_transaction_review_policy / Section TX-007` 최상단 |
| `pytest` | `73 passed` |
| `python -m arc_bridge_agent.demo student` | `COMPLETED` |
| `python -m arc_bridge_agent.demo foreign_worker` | `COMPLETED` |
| `git diff --check` | whitespace 오류 없음, Windows CRLF 경고만 있음 |

## 7. 현재 변경 파일 상태

현재 backend milestone 관련 변경은 아직 커밋되지 않았다.

수정된 주요 파일:

```text
src/arc_bridge_agent/schemas.py
src/arc_bridge_agent/policy_rag.py
src/arc_bridge_agent/services/mock_banking_service.py
src/arc_bridge_agent/services/workflow_runner.py
src/arc_bridge_agent/workflow/graph.py
src/arc_bridge_agent/workflow/nodes/settlement.py
src/arc_bridge_agent/workflow/registry.py
tests/test_api_backend.py
tests/test_policy_rag.py
tests/test_settlement_and_graph_contract.py
policy_corpus/README.md
policy_corpus/settlement_transaction_review_policy.md
```

신규 문서:

```text
docs/거래 예외 Policy Corpus Coverage 점검.md
docs/거래 예외 Policy RAG 확장 설계.md
docs/Backend Milestone 정리.md
```

## 8. 남은 backend 작업

### 8.1 프론트 연결 전 권장 정리

| 작업 | 우선순위 | 이유 |
|---|---:|---|
| 현재 backend milestone 커밋 | 높음 | 프론트 작업 전에 안정 기준점을 만든다. |
| API demo runbook 작성 | 완료 | `docs/API Demo Runbook.md`에서 case 생성부터 위험 송금까지 재현 절차를 정리했다. |
| OpenAPI/response example 정리 | 높음 | 프론트 구현자가 API 응답 구조를 바로 매핑할 수 있어야 한다. |
| seed/demo scenario 고정 | 높음 | 발표/시연 때 매번 같은 흐름을 재현하기 위함이다. |
| docs encoding 점검 | 중간 | 일부 문서가 터미널에서 깨져 보일 수 있어 제출 전 정리가 필요하다. |

### 8.2 아직 구현하지 않은 backend 기능

| 작업 | 상태 | 비고 |
|---|---:|---|
| Policy corpus admin API | 미구현 | 현재는 CLI ingest/search 중심이다. |
| App startup 자동 policy ingest | 미구현 | 현재는 수동 CLI ingest가 필요하다. |
| Auth/role/permission | 미구현 | 고객/담당자/관리자 권한 분리가 없다. |
| 운영용 DB migration | 미구현 | SQLite `create_all` 중심이며 migration tool은 없다. |
| Background parsing job | 미구현 | LlamaParse는 동기 처리다. |
| 파일 다운로드/삭제/미리보기 API | 미구현 | 업로드와 조회 중심이다. |
| 실제 은행 API 연동 | 미구현 | Mock Banking ledger만 제공한다. |
| Vector DB | 미구현 | SQLite embedding + Python cosine similarity를 사용한다. |
| notification/channel 연동 | 미구현 | 고객 보완 요청은 실제 메시지 발송까지 연결되지 않았다. |
| production observability | 미구현 | 운영 로그, tracing, metrics는 별도 구현 필요하다. |
| concurrency/idempotency hardening | 미구현 | 중복 decision, 중복 송금 요청 방어를 더 강화할 수 있다. |

## 9. 프론트엔드로 넘어가기 위한 추천 순서

1. 현재 backend milestone을 커밋한다.
2. API demo runbook을 실제 서버에 한 번 실행해 API contract를 고정한다.
3. 프론트에서 필요한 화면 단위로 API response mapping을 정리한다.
4. 최소 화면을 만든다.
   - Case list/detail
   - Document upload
   - Workflow run status
   - Human Gate review
   - Limited account / deposit / transfer
   - Policy assessment evidence panel
5. Playwright 또는 in-app browser로 end-to-end demo를 검증한다.

## 10. 한 줄 상태

Backend는 프론트엔드를 붙일 수 있는 수준까지 올라왔다. 남은 핵심은 기능 추가보다 demo runbook, API response contract 정리, UI 연결, 운영화 범위 분리다.
