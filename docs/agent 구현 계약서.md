# agent 구현 계약서

이 문서는 Arc Bridge Agent 구현의 기준 문서다. 권장안이 아니라 구현 계약서이며, 구현자는 여기에 정의된 schema, enum, node name, route key, rule_id, audit event 이름을 우선 따른다. 다른 이름이나 구조가 필요하면 코드를 먼저 바꾸지 않고 이 문서를 먼저 수정한다.

## 1. 구현 범위

현재 구현 범위는 Web UI, DB, 실제 은행 API를 제외한 agent 부분 전체다.

| 범위 | 구현 기준 |
| --- | --- |
| Playbook | `student`, `foreign_worker` 최소 2개 |
| Graph | 공통 LangGraph가 Playbook Config를 읽어 다르게 동작 |
| LLM | OpenAI 기반 Evidence Reasoning & Communication Layer 필수 |
| Parser | LlamaCloud 또는 LlamaParse adapter를 통한 문서 파싱 인터페이스 |
| Rule Engine | 문서 검증 rule과 정착금융 rule 평가 |
| Banking | 실제 API가 아닌 Banking Sandbox fixture |
| Human Gate | 담당자 결정 mock 또는 fixture |
| Audit Log | 주요 node, route, decision, LLM output, rule result 기록 |
| CLI Demo | `student`, `foreign_worker` 실행 가능 |

## 2. 제외 범위

| 제외 항목 | 기준 |
| --- | --- |
| Web UI | 구현하지 않는다. CLI/demo/test로 검증한다. |
| FastAPI 서버 | 구현하지 않는다. |
| DB 연결 | 구현하지 않는다. v1은 메모리 또는 파일 기반 상태를 허용한다. |
| 실제 은행 API | 구현하지 않는다. Banking Sandbox로 대체한다. |
| 실제 송금/계좌 개설 | 구현하지 않는다. Agent는 이벤트를 해석하고 상태를 기록한다. |
| LLM 없는 fallback | 만들지 않는다. 키가 없을 때 테스트 skip 또는 명확한 에러만 허용한다. |

## 3. 필수 환경 변수

실제 값은 문서, 코드, 커밋에 기록하지 않는다. 로컬 `.env` 또는 실행 환경에만 둔다.

| 변수 | 용도 |
| --- | --- |
| `OPENAI_API_KEY` | OpenAI LLM 호출 |
| `OPENAI_MODEL` | 사용할 OpenAI 모델명 |
| `LLAMA_CLOUD_API_KEY` | LlamaCloud 또는 LlamaParse 문서 파싱 |

## 4. 모듈 구조

구현자는 다음 모듈 구조를 기준으로 한다.

```text
src/arc_bridge_agent/
  schemas.py          # public Pydantic schema와 enum
  playbooks.py        # yaml 로드와 schema 검증
  rules.py            # RuleEngine
  llm.py              # EvidenceReasoningClient
  parsers.py          # LlamaCloud/LlamaParse adapter
  banking.py          # Banking Sandbox event 생성
  settlement.py       # 8주 정착금융 계획, 증빙 확인, 예외 helper
  graph.py            # LangGraph node orchestration
  audit.py            # audit log
  demo.py             # CLI demo
```

`graph.py`는 node 흐름과 state update 중심으로 유지한다. 정착금융 세부 계산은 `settlement.py`, rule 판단은 `rules.py`, LLM 생성/구조화는 `llm.py`, sandbox 이벤트 생성은 `banking.py`에 둔다.

## 5. Schema Contract

모든 public state와 LLM output은 Pydantic schema로 검증한다.

### 5.1 필수 Enum

| Enum | 값 |
| --- | --- |
| `SettlementStatus` | `ACTIVE`, `WAITING_REVIEW`, `COMPLETED`, `TERMINATED` |
| `TransactionPurposeStatus` | `PLANNED`, `EVIDENCE_MISSING`, `READY`, `EXCEPTION`, `WAITING_REVIEW`, `RESOLVED` |
| `TransactionEventType` | `TRANSFER`, `DEPOSIT`, `REMITTANCE`, `CARD_PAYMENT` |
| `TransactionSandboxResult` | `SUCCESS`, `FAILED`, `PENDING_REVIEW` |
| `ExceptionDecision` | `APPROVE_EXCEPTION`, `REQUEST_SUPPLEMENT`, `MANUAL_REVIEW`, `REJECT_TRANSACTION` |
| `ConversionDecision` | `APPROVED_CONVERSION`, `REQUEST_SUPPLEMENT`, `MANUAL_REVIEW`, `REJECTED` |
| `RouteKey` | route key는 8장을 따른다. |

### 5.2 필수 Model

| Model | 역할 |
| --- | --- |
| `AmountRange` | 목적별 예상 금액 범위 |
| `SettlementTimelineItem` | 8주 모드 주차별 예상 업무 |
| `TransactionPurposeState` | 거래 목적별 증빙, 수취인, 상태 |
| `SettlementPlan` | 8주 정착금융 전체 계획 |
| `TransactionEvent` | Banking Sandbox 거래 이벤트 |
| `TransactionEvidenceCheck` | 거래 목적별 증빙 확인 결과 |
| `TransactionExceptionFinding` | 정착금융 rule finding |
| `TransactionExceptionResult` | 거래 이벤트에 대한 rule 평가 결과 |
| `RecoveryAction` | 허용 action set 기반 복구 액션 |
| `ExceptionReviewPacket` | 담당자 예외 검토 패킷 |
| `ExceptionReviewDecision` | 정착금융 예외 담당자 결정 |
| `ConversionDecisionRecord` | ARC 전환 담당자 결정 |

### 5.3 CaseState 필수 필드

기존 `CaseState`는 다음 필드를 포함해야 한다.

```text
settlement_plan: SettlementPlan | None
transaction_events: list[TransactionEvent]
transaction_evidence_checks: list[TransactionEvidenceCheck]
transaction_exception_results: list[TransactionExceptionResult]
recovery_actions: list[RecoveryAction]
exception_review_packets: list[ExceptionReviewPacket]
exception_review_decisions: list[ExceptionReviewDecision]
conversion_decision: ConversionDecisionRecord | None
audit_refs: list[str]
```

Rule result, LLM output, Human Gate decision은 하나의 field에 섞지 않는다.

## 6. Playbook Config Contract

Playbook Config는 그래프 흐름을 바꾸지 않고 공통 node 안에서 필요한 서류, rule, 거래 목적, 위험 신호, 복구 액션을 바꿔 끼우는 설정값이다.

`settlement_mode.transaction_purposes`는 단순 문자열 목록이 아니라 거래 목적별 mini policy다.

| 필드 | 필수 여부 | 설명 |
| --- | --- | --- |
| `purpose_id` | 필수 | `tuition`, `housing_deposit`, `salary_receipt` 등 |
| `display_name` | 필수 | 고객/담당자 표시명 |
| `expected_week` | 필수 | 예상 발생 주차 |
| `expected_amount_range` | 필수 | `min`, `max`, `currency` |
| `required_evidence` | 필수 | 목적별 필수 증빙 |
| `allowed_payees` | 선택 | 증빙에서 기대되는 수취인 후보 |
| `risk_signals` | 필수 | 목적별 위험 신호 |
| `recovery_actions` | 필수 | 허용된 복구 액션 |
| `human_gate_triggers` | 필수 | 담당자 확인으로 넘길 조건 |

새로운 거래 목적을 추가하려면 이 mini policy를 먼저 추가한다.

## 7. LangGraph Node Contract

Graph node 이름은 다음을 기준으로 고정한다.

### 7.1 Pre-ARC Onboarding

| Node | 책임 |
| --- | --- |
| `initialize_case` | 케이스 생성과 초기 상태 설정 |
| `record_consent` | 개인정보 처리 및 문서 분석 동의 기록 |
| `select_playbook_candidate` | 사용자 입력 기반 Playbook 후보 선택 |
| `load_playbook_requirements` | 필수 서류, rule, 거래 목적 로드 |
| `request_required_documents` | 필요한 서류 목록 안내 |
| `receive_documents` | 문서 업로드 또는 fixture 수신 |
| `parse_documents` | parser 호출 및 필드 추출 |
| `validate_documents` | Playbook rule 기반 문서 검증 |
| `route_after_validation` | 검증 결과 기반 route 선택 |
| `generate_supplement_request` | 보완 요청 생성 |
| `receive_supplement_documents` | 추가 문서/설명 수신 |
| `create_review_packet` | 담당자 검토 패킷 생성 |
| `wait_for_officer_decision` | 담당자 결정 mock 대기 |
| `apply_officer_decision` | 담당자 결정 반영 |
| `manual_review` | 수동 심사 상태 전환 |
| `reject_case` | 반려 상태 기록 |
| `activate_limited_account_mock` | 한도제한 계좌 승인 mock 반영 |

### 7.2 8-Week Settlement Mode

| Node | 책임 |
| --- | --- |
| `enter_settlement_mode` | 진입 조건 확인, 모드 활성화 |
| `create_settlement_plan` | 8주 계획 생성 |
| `register_transaction_purposes` | Playbook 거래 목적을 state에 등록 |
| `create_settlement_timeline` | 주차별 타임라인 생성 |
| `receive_transaction_event` | Banking Sandbox 이벤트 수신 |
| `check_transaction_evidence` | 거래 목적별 증빙 연결 확인 |
| `classify_transaction_exception` | Sandbox reason code와 rule finding 생성 |
| `generate_recovery_action` | 허용 action set 기반 복구 액션 생성 |
| `route_after_exception` | 거래 예외 route 선택 |
| `wait_for_exception_review` | 담당자 예외 검토 mock 대기 |
| `apply_exception_decision` | 예외 담당자 결정 반영 |
| `update_transaction_status` | 거래 목적과 settlement 상태 업데이트 |

### 7.3 ARC Conversion

| Node | 책임 |
| --- | --- |
| `receive_arc_document` | ARC 문서 수신 |
| `parse_arc_document` | ARC 필드 추출 |
| `create_conversion_packet` | 기존 온보딩 정보와 ARC 정보 비교 패킷 생성 |
| `wait_for_conversion_decision` | ARC 전환 담당자 결정 mock 대기 |
| `apply_conversion_decision` | 전환 결정 반영 |
| `complete_case` | 케이스 완료 |

## 8. Route Contract

### 8.1 Route Key

| 영역 | Route key |
| --- | --- |
| Validation | `supplement_required`, `officer_review_required`, `manual_review_required`, `review_ready` |
| Officer decision | `request_supplement`, `manual_review`, `rejected`, `approved_limited_account` |
| Transaction exception | `transaction_normal`, `user_supplement_required`, `officer_review_required`, `manual_review_required` |
| Conversion | `conversion_approved`, `conversion_supplement_required`, `conversion_manual_review`, `conversion_rejected` |

### 8.2 상태 전이 원칙

| 조건 | 기본 route |
| --- | --- |
| 필수 서류 누락 | `supplement_required` |
| 이름 순서 차이, 학교명/고용주명 표기 차이 | `officer_review_required` |
| 비자 목적 불일치 | `manual_review_required` |
| 거래 목적별 증빙 누락 | `user_supplement_required` |
| 한도 초과 또는 수취인 불일치 | `officer_review_required` |
| 반복 고액 송금, 목적 불명확 고위험 패턴 | `manual_review_required` |

담당자 승인 전에는 `LIMITED_ACCOUNT_ACTIVE`, `COMPLETED` 같은 최종 상태로 변경할 수 없다.

## 9. Rule Engine Contract

### 9.1 ValidationFinding 필수 필드

```text
finding_id
finding_type
severity
message
rule_id
rule_version
default_route
affected_documents
affected_fields
evidence_refs
recommended_action
requires_officer_review
requires_manual_review
```

### 9.2 문서/온보딩 Rule

| rule_id | finding_type | severity | 기본 route |
| --- | --- | --- | --- |
| `required_documents_present` | `MISSING_REQUIRED_DOCUMENT` | high | `supplement_required` |
| `name_consistency` | `NAME_MISMATCH` | medium | `officer_review_required` |
| `birth_date_consistency` | `BIRTH_DATE_MISMATCH` | high | `officer_review_required` |
| `visa_type_allowed` | `VISA_TYPE_MISMATCH` | high | `manual_review_required` |
| `document_not_expired` | `DOCUMENT_EXPIRED` | high | `supplement_required` |
| `residence_evidence_present` | `RESIDENCE_PROOF_MISSING` | high | `supplement_required` |
| `employment_evidence_present` | `EMPLOYMENT_EVIDENCE_MISSING` | high | `supplement_required` |
| `admission_evidence_present` | `ADMISSION_EVIDENCE_MISSING` | high | `supplement_required` |

### 9.3 정착금융 Rule

| rule_id | finding_type | severity | 기본 route |
| --- | --- | --- | --- |
| `amount_within_limit` | `LIMIT_EXCEEDED` | high | `officer_review_required` |
| `required_evidence_present` | `MISSING_REQUIRED_EVIDENCE` | high | `user_supplement_required` |
| `payee_match` | `PAYEE_MISMATCH` | high | `officer_review_required` |
| `purpose_allowed` | `PURPOSE_NOT_ALLOWED` | high | `manual_review_required` |
| `repeated_high_amount` | `HIGH_RISK_PATTERN` | high | `manual_review_required` |
| `remittance_purpose_present` | `MISSING_REMITTANCE_PURPOSE` | medium | `user_supplement_required` |
| `salary_payer_match` | `SALARY_PAYER_MISMATCH` | high | `officer_review_required` |

새 rule은 이 문서에 `rule_id`, `finding_type`, `severity`, `default_route`를 추가한 뒤 구현한다.

## 10. LLM Structured Output Contract

LLM은 금융 판단자가 아니라 Evidence Reasoning & Communication Layer다. 모든 LLM output은 Pydantic schema로 검증하고, text-only 반환은 금지한다.

### 10.1 LLM Output 6종

| Schema | 역할 |
| --- | --- |
| `IntentClassification` | 사용자 자연어 목적을 Playbook 후보 또는 거래 목적 후보로 분류 |
| `DocumentFieldExtractionDraft` | 비정형 문서에서 의미 있는 필드 후보 추출 |
| `EvidenceComparisonDraft` | 이름, 학교명, 고용주명, 수취인 표기 차이 설명 |
| `SupplementRequestDraft` | 고객 보완 질문과 서류 안내 생성 |
| `OfficerReviewSummaryDraft` | 담당자 검토 패킷 요약 생성 |
| `RecoveryActionDraft` | 거래 실패/예외 후속 액션 안내 생성 |

### 10.2 공통 필드

모든 LLM output은 최소 다음 필드를 가진다.

```text
output_id
case_id
prompt_version
model
confidence
rationale
source_refs
prohibited_decision_claims
```

`prohibited_decision_claims`는 guardrail 검사 결과 발견된 금지 표현 또는 판단 표현을 기록한다. 비어 있어야 정상이다.

### 10.3 금지 표현과 금지 역할

LLM output은 다음 의미를 최종 판단으로 표현하면 안 된다.

```text
approved
rejected
blocked
safe
suspicious 확정 표현
fraud 확정 표현
account will be opened
transaction is allowed
```

허용되는 표현은 다음이다.

```text
담당자 검토가 필요합니다.
추가 증빙이 필요합니다.
제출된 자료 기준으로 다음 항목을 확인해야 합니다.
```

LLM summary나 recommended action은 담당자 decision enum으로 자동 변환하지 않는다.

## 11. Parser / LlamaCloud Contract

Parser는 문서 원문에서 구조화 후보를 생성한다. Parser 또는 LLM이 추출한 값은 schema 검증과 Rule Engine 검증을 통과해야 한다.

| 항목 | 기준 |
| --- | --- |
| Parser adapter | `parsers.py`에 둔다. |
| 필수 입력 | document type, file path 또는 storage ref |
| 필수 출력 | `ParsedDocument`, `ExtractedField` |
| confidence | 0에서 1 사이 |
| evidence ref | 문서/페이지/필드 근거를 추적할 수 있어야 한다. |

Parser 실패 시 LLM 없는 fallback을 만들지 않는다. 테스트에서는 외부 키가 없을 경우 integration test를 skip하거나 명확한 에러를 낸다.

## 12. Banking Sandbox Contract

실제 은행 API는 구현하지 않는다. Banking Sandbox는 테스트 가능한 `TransactionEvent` fixture를 제공한다.

### 12.1 BankingSandbox API

```text
list_fixtures() -> list[str]
create_transaction_event(fixture_id: str, case_id: str) -> TransactionEvent
create_default_event(playbook_id: str, case_id: str) -> TransactionEvent
```

### 12.2 TransactionEvent 필수 필드

```text
event_id
case_id
playbook_id
purpose_id
event_type
amount
currency
payee_name
payer_name
occurred_at
sandbox_fixture_id
sandbox_result
sandbox_reason_codes
raw_payload_ref
```

### 12.3 필수 Fixture

| fixture_id | playbook_id | purpose_id | sandbox_result | reason_codes | expected_route |
| --- | --- | --- | --- | --- | --- |
| `student_housing_deposit_failed` | `student` | `housing_deposit` | `FAILED` | `LIMIT_EXCEEDED`, `PAYEE_MISMATCH`, `MISSING_EVIDENCE` | `officer_review_required` |
| `student_tuition_success` | `student` | `tuition` | `SUCCESS` | 없음 | `transaction_normal` |
| `worker_salary_payer_mismatch` | `foreign_worker` | `salary_receipt` | `PENDING_REVIEW` | `SALARY_PAYER_MISMATCH` | `officer_review_required` |
| `worker_overseas_remittance_missing_purpose` | `foreign_worker` | `overseas_remittance` | `PENDING_REVIEW` | `PURPOSE_REQUIRED` | `user_supplement_required` |

## 13. Human Gate Mock Contract

Human Gate는 담당자 입력 없이는 최종 상태를 확정하지 않는 구간이다.

### 13.1 Decision Record

| Record | 단계 |
| --- | --- |
| `OfficerDecisionRecord` | 온보딩/한도제한 계좌 단계 |
| `ExceptionReviewDecision` | 정착금융 거래 예외 단계 |
| `ConversionDecisionRecord` | ARC 전환 단계 |

### 13.2 Decision Enum

| Enum | 값 |
| --- | --- |
| `OfficerDecision` | `APPROVED_LIMITED_ACCOUNT`, `REQUEST_SUPPLEMENT`, `MANUAL_REVIEW`, `REJECTED` |
| `ExceptionDecision` | `APPROVE_EXCEPTION`, `REQUEST_SUPPLEMENT`, `MANUAL_REVIEW`, `REJECT_TRANSACTION` |
| `ConversionDecision` | `APPROVED_CONVERSION`, `REQUEST_SUPPLEMENT`, `MANUAL_REVIEW`, `REJECTED` |

### 13.3 Gate 원칙

```text
wait_for_officer_decision
wait_for_exception_review
wait_for_conversion_decision
```

위 node는 실제 구현에서 mock input 또는 fixture를 읽는다.

`apply_*_decision` node는 해당 decision record가 없으면 최종 상태를 변경하지 않는다. 담당자 decision은 audit log에 `actor_type="officer"`로 기록한다.

## 14. Audit Log Contract

모든 주요 node, route, LLM output, Rule result, Human Gate decision은 audit log를 남긴다.

### 14.1 AuditEvent 필수 필드

```text
event_id
case_id
event_type
actor_type
message
payload
created_at
```

### 14.2 actor_type

```text
user
agent
parser
rule_engine
llm
banking_sandbox
officer
system
```

### 14.3 필수 event_type

| 영역 | event_type |
| --- | --- |
| Onboarding | `CASE_INITIALIZED`, `CONSENT_RECORDED`, `PLAYBOOK_CANDIDATE_SELECTED`, `PLAYBOOK_REQUIREMENTS_LOADED`, `REQUIRED_DOCUMENTS_REQUESTED`, `DOCUMENTS_RECEIVED`, `DOCUMENT_PARSED`, `RULE_EVALUATED`, `VALIDATION_ROUTED`, `SUPPLEMENT_REQUEST_CREATED`, `REVIEW_PACKET_CREATED`, `OFFICER_DECISION_RECORDED`, `LIMITED_ACCOUNT_ACTIVATED` |
| Settlement | `SETTLEMENT_MODE_ENTERED`, `SETTLEMENT_PLAN_CREATED`, `TRANSACTION_PURPOSE_REGISTERED`, `SETTLEMENT_TIMELINE_CREATED`, `TRANSACTION_EVENT_RECEIVED`, `TRANSACTION_EVIDENCE_CHECKED`, `TRANSACTION_EXCEPTION_CLASSIFIED`, `RECOVERY_ACTION_GENERATED`, `EXCEPTION_REVIEW_PACKET_CREATED`, `EXCEPTION_DECISION_RECORDED`, `TRANSACTION_STATUS_UPDATED` |
| ARC Conversion | `ARC_DOCUMENT_RECEIVED`, `ARC_DOCUMENT_PARSED`, `CONVERSION_PACKET_CREATED`, `CONVERSION_DECISION_RECORDED`, `CASE_COMPLETED` |

Route가 바뀌는 node는 반드시 audit event를 남긴다. LLM output은 `prompt_version`, `model`, `source_refs`를 payload에 남긴다. Rule 평가 결과는 `rule_id`, `rule_version`, `default_route`를 payload에 남긴다.

## 15. Test Fixture Contract

테스트 fixture는 최소 다음 케이스를 포함한다.

| Fixture | 목적 |
| --- | --- |
| student 정상/보완 케이스 | 유학생 문서 검증과 담당자 승인 흐름 |
| foreign_worker 정상/보완 케이스 | 근로자 문서 검증과 담당자 승인 흐름 |
| `student_housing_deposit_failed` | 보증금 송금 실패 예외 |
| `student_tuition_success` | 정상 거래 |
| `worker_salary_payer_mismatch` | 급여 지급자 불일치 |
| `worker_overseas_remittance_missing_purpose` | 해외송금 목적 누락 |
| officer decision mock | 한도제한 계좌 승인/보완/수동심사/반려 |
| exception decision mock | 예외 승인/보완/수동심사/거래 반려 |
| conversion decision mock | ARC 전환 승인/보완/수동심사/반려 |

## 16. 구현 완료 기준

Agent 구현 완료는 Web UI, DB, 실제 은행 API 없이도 두 개 이상의 Playbook이 같은 graph에서 실행되고, LLM structured output, Rule routing, Banking Sandbox event, Human Gate mock, audit log가 함께 검증되는 상태를 의미한다.

필수 테스트는 다음 7종이다.

| 테스트 | 완료 기준 |
| --- | --- |
| Playbook loading test | `student`, `foreign_worker` yaml이 schema로 로드되고 transaction purpose mini policy가 검증된다. |
| Rule engine test | 온보딩 rule route와 정착금융 fixture 4개의 route가 기대값과 일치한다. |
| LLM structured output test | LLM output 6종이 Pydantic schema로 validate되고 guardrail이 적용된다. |
| Graph path test | 두 Playbook이 같은 graph로 문서 검증, 담당자 승인, 정착금융, ARC 전환 준비까지 진행된다. |
| Banking Sandbox fixture test | 필수 fixture 4개가 `TransactionEvent` schema로 생성되고 expected route와 일치한다. |
| Audit log test | 주요 node가 `event_type`, `actor_type`, `case_id`가 채워진 audit event를 남긴다. |
| CLI demo test | `python -m arc_bridge_agent.demo student`, `python -m arc_bridge_agent.demo foreign_worker`가 summary를 출력한다. |

담당자 승인 mock 없이는 `LIMITED_ACCOUNT_ACTIVE`로 넘어갈 수 없다. 예외 검토 mock 없이는 resolved 상태가 될 수 없다. ARC 전환 승인 mock 없이는 `COMPLETED`가 될 수 없다.

## 17. 구현 순서

1. `schemas.py`에 enum과 Pydantic model을 보강한다.
2. Playbook yaml에 정착금융 mini policy를 반영한다.
3. Banking Sandbox fixture 4개를 구현한다.
4. RuleEngine에 문서/정착금융 rule과 default route를 구현한다.
5. LLM structured output 6종을 구현하고 guardrail을 적용한다.
6. `settlement.py`에 settlement plan, evidence check, route helper를 구현한다.
7. LangGraph node를 contract 기준으로 세분화한다.
8. Human Gate mock과 decision record를 연결한다.
9. Audit event를 node, route, decision에 연결한다.
10. 필수 테스트 7종과 CLI demo를 통과시킨다.
