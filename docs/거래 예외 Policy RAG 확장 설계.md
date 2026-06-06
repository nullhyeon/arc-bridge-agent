# 거래 예외 Policy RAG 확장 설계

## 1. 설계 목적

현재 Policy RAG는 주로 계좌 승인 담당자 검토 패킷(`ReviewPacket`)을 보강한다. 다음 확장에서는 8주 정착금융 모드에서 위험 송금이 `PENDING_REVIEW`로 보류될 때도 내부 규정 근거를 검색하고, 담당자가 확인할 수 있는 정책 기반 체크포인트를 `ExceptionReviewPacket`에 포함한다.

핵심 원칙은 다음과 같다.

```text
거래 예외 Policy RAG는 송금 승인자가 아니라 거래 예외 검토 근거 보강 계층이다.

Rule Engine은 위험 송금 여부와 route를 판단하고,
Policy RAG는 관련 규정 근거와 담당자 확인 항목을 생성하며,
Human Gate는 보류 송금의 최종 승인/거절을 결정한다.
```

이 확장은 계좌 승인 RAG와 별도 시스템을 만드는 것이 아니라, 기존 `PolicyRetriever`, `PolicyAssessmentService`, `PolicyGroundedAssessment`를 거래 예외 맥락에서도 재사용하는 방식으로 구현한다.

## 2. 현재 구조와 확장 지점

현재 위험 송금 흐름은 다음과 같다.

```text
POST /banking/accounts/{account_id}/transfers
-> MockBankingService.create_transfer()
-> TransactionEvent 생성
-> RuleEngine.classify_transaction_exception()
-> 위험 거래면 status=PENDING_REVIEW
-> ExceptionReviewPacket 생성
-> transaction_exception_review Human Gate 생성
```

Graph fixture 경로에서는 다음 흐름을 사용한다.

```text
receive_transaction_event
-> check_transaction_evidence
-> classify_transaction_exception
-> generate_recovery_action
-> route_after_exception
-> wait_for_exception_review
```

확장 후에는 Human Gate로 넘어가는 거래 예외에만 RAG를 붙인다.

```text
classify_transaction_exception
-> generate_recovery_action
-> route_after_exception
-> retrieve_transaction_policy_context
-> create_transaction_policy_assessment
-> wait_for_exception_review
```

정상 거래(`transaction_normal`)와 고객 보완만 필요한 거래(`user_supplement_required`)는 RAG를 태우지 않는다. RAG는 담당자 검토가 필요한 `officer_review_required`, `manual_review_required` route에서만 실행한다.

## 3. 범위

| 구분 | 포함 여부 | 설명 |
|---|---:|---|
| 거래 예외용 policy retrieval | O | 위험 송금/입금 이상 징후에 대한 정책 근거 검색 |
| `ExceptionReviewPacket` 보강 | O | policy assessment 포함 |
| Mock Banking API 위험 송금 연결 | O | 송금 요청 시 사전 심사 결과에 RAG 근거 포함 |
| Graph settlement 경로 연결 | O | fixture/demo graph에서도 같은 RAG 보강 |
| 정상 송금 RAG 호출 | X | 정상 거래는 불필요한 embedding 호출 방지 |
| RAG 기반 자동 승인/거절 | X | 최종 결정은 Human Gate |
| 실제 은행 API 연동 | X | Mock Banking API 유지 |
| Vector DB 도입 | X | 기존 SQLite + Python cosine similarity 유지 |

## 4. Schema 보강

### 4.1 PolicyGroundedAssessment 보강

기존 `PolicyGroundedAssessment`를 재사용하되, assessment가 어떤 검토 맥락에서 만들어졌는지 구분할 수 있도록 필드를 추가한다.

```text
assessment_context: "onboarding_review" | "transaction_exception"
transaction_id: str | None
event_id: str | None
purpose_id: str | None
```

기본값은 기존 계좌 승인 흐름과의 호환성을 위해 다음처럼 둔다.

```text
assessment_context = "onboarding_review"
transaction_id = None
event_id = None
purpose_id = None
```

거래 예외 RAG에서 생성되는 assessment는 다음 값을 가진다.

```text
assessment_context = "transaction_exception"
transaction_id = latest TransactionExceptionResult.transaction_id
event_id = latest TransactionExceptionResult.event_id
purpose_id = latest TransactionExceptionResult.purpose_id
```

### 4.2 ExceptionReviewPacket 보강

`ExceptionReviewPacket`에 다음 필드를 추가한다.

```text
policy_assessment: PolicyGroundedAssessment | None = None
```

이 필드는 담당자에게 거래 예외 검토 패킷을 보여줄 때 검색된 규정 근거, officer checkpoints, limitations를 함께 제공하기 위한 것이다.

### 4.3 CaseState 저장 방식

기존 `CaseState.policy_assessments`는 그대로 사용한다. 거래 예외 assessment도 같은 list에 저장하되 `assessment_context`로 구분한다.

```text
CaseState.policy_assessments[-1]
```

단, `ExceptionReviewPacket.policy_assessment`에도 assessment snapshot을 직접 포함한다. 이렇게 하면 담당자 패킷 조회 시 별도 join 없이 해당 거래 예외의 RAG 근거를 확인할 수 있다.

## 5. Service 설계

거래 예외 전용 helper를 기존 RAG service 위에 추가한다.

```text
TransactionPolicyRagService
```

역할:

```text
TransactionExceptionResult와 TransactionEvent를 policy query로 변환
PolicyRetriever 호출
PolicyAssessmentService 호출
assessment_context를 transaction_exception으로 설정
CaseState.policy_assessments와 ExceptionReviewPacket에 연결 가능한 assessment 반환
```

권장 메서드:

```text
build_query_from_transaction_exception(
    state,
    playbook,
    event,
    exception_result,
) -> str

create_transaction_exception_assessment(
    state,
    playbook,
    event,
    exception_result,
) -> PolicyGroundedAssessment
```

이 service는 새 RAG 엔진이 아니다. 기존 `PolicyRetriever`와 `PolicyAssessmentService`를 거래 예외 맥락에 맞게 호출하는 adapter 역할만 한다.

## 6. Retrieval Query 설계

거래 예외 query에는 고객 개인정보 원문을 과하게 넣지 않는다. 이름 자체보다 불일치 유형과 업무 맥락을 중심으로 구성한다.

거래 예외 corpus coverage와 query keyword 점검 결과는 `docs/거래 예외 Policy Corpus Coverage 점검.md`를 기준으로 한다.

Query 구성 요소:

```text
playbook_id
settlement_mode
transaction_exception
transaction_type
purpose_id
sandbox_result
sandbox_reason_codes
risk_signals
recommended_actions
required_evidence document types
default_route
limit_exceeded 여부
payee_mismatch 또는 payer_mismatch 여부
```

예시:

```text
student settlement transaction_exception transfer housing_deposit
PENDING_REVIEW LIMIT_EXCEEDED PAYEE_MISMATCH MISSING_EVIDENCE
lease_contract recipient verification officer_review limited account policy
```

```text
foreign_worker settlement transaction_exception deposit salary_receipt
SUCCESS SALARY_PAYER_MISMATCH employer payroll payer verification
officer_review foreign worker salary account policy
```

## 7. Graph Node 설계

거래 예외 graph에 다음 노드를 추가한다.

### 7.1 retrieve_transaction_policy_context

입력:

```text
CaseState
PlaybookConfig
latest TransactionEvent
latest TransactionExceptionResult
```

처리:

```text
거래 예외 query 생성
PolicyRetriever.retrieve() 호출
payload["transaction_policy_retrieval_id"] 저장
payload["retrieved_transaction_policy_refs"] 저장
POLICY_CONTEXT_RETRIEVED audit event 기록
```

출력:

```text
payload["retrieved_transaction_policy_refs"]
```

### 7.2 create_transaction_policy_assessment

입력:

```text
retrieved_transaction_policy_refs
latest TransactionExceptionResult.findings
latest TransactionEvent
```

처리:

```text
PolicyAssessmentService.create_assessment() 호출
assessment_context="transaction_exception"으로 보정
transaction_id/event_id/purpose_id 연결
CaseState.policy_assessments에 append
payload["transaction_policy_assessment_id"] 저장
POLICY_ASSESSMENT_CREATED audit event 기록
```

출력:

```text
CaseState.policy_assessments[-1]
```

### 7.3 route 연결

기존:

```text
route_after_exception
-> wait_for_exception_review
```

변경:

```text
route_after_exception
-> retrieve_transaction_policy_context
-> create_transaction_policy_assessment
-> wait_for_exception_review
```

단, 이 연결은 다음 route에서만 적용한다.

```text
officer_review_required
manual_review_required
```

## 8. ExceptionReviewPacket 생성 변경

`create_exception_review_packet()`은 최신 거래 예외 assessment를 찾아 packet에 포함한다.

선택 기준:

```text
assessment.assessment_context == "transaction_exception"
assessment.transaction_id == result.transaction_id
```

일치하는 assessment가 없으면 `policy_assessment=None`으로 둔다. RAG 실패가 packet 생성을 막아서는 안 된다.

요약 문구는 policy assessment가 있으면 그 summary를 우선 사용할 수 있다.

```text
summary = policy_assessment.summary
    if policy_assessment
    else "Transaction exception requires officer review."
```

단, summary는 승인/거절/차단 같은 최종 판단 표현을 포함하면 안 된다.

## 9. Mock Banking API 연결

`MockBankingService.create_transfer()`는 graph runner를 거치지 않고 송금 요청 안에서 거래 사전 심사를 수행한다. 따라서 graph node 추가만으로는 데모 API에 RAG가 붙지 않는다.

위험 송금일 때 `MockBankingService`도 같은 RAG helper를 호출해야 한다.

```text
create_transfer()
-> RuleEngine.classify_transaction_exception()
-> route가 normal이 아니면
   -> TransactionPolicyRagService.create_transaction_exception_assessment()
   -> ExceptionReviewPacket(policy_assessment=assessment)
   -> Human Gate 생성
   -> banking transaction status=PENDING_REVIEW
```

`agent_result_json`에는 담당자/프론트가 바로 확인할 수 있도록 축약 정보를 포함한다.

```json
{
  "route": "officer_review_required",
  "risk_signals": ["LIMIT_EXCEEDED", "PAYEE_MISMATCH"],
  "recommended_actions": ["verify_recipient", "officer_review"],
  "policy_assessment": {
    "assessment_id": "policy-assessment-...",
    "summary": "...",
    "policy_ref_ids": ["policy-chunk-..."],
    "limitations": []
  },
  "gate": {
    "gate_id": "gate-...",
    "gate_type": "transaction_exception_review",
    "status": "pending"
  }
}
```

정상 송금은 RAG를 호출하지 않고 기존처럼 즉시 `SUCCESS` 처리한다.

## 10. 오류 처리

| 상황 | 처리 |
|---|---|
| policy corpus 없음 | assessment limitation에 기록, 위험 송금은 계속 `PENDING_REVIEW` |
| embedding 설정 없음 | 명확한 설정 오류. 단, 이미 위험으로 판단된 송금은 자동 성공 처리하지 않음 |
| retrieval 결과 없음 | hallucinated policy 생성 금지, limitation만 기록 |
| LLM policy assessment 실패 | case 실패 또는 명확한 API 오류로 처리. 위험 송금 자동 실행 금지 |
| RAG 금지 표현 생성 | guardrail 적용, 최종 판단 표현 제거 |
| 정상 송금 | RAG 미호출, 기존 성공 처리 |

거래 예외 RAG 실패는 위험 송금을 성공으로 바꾸면 안 된다. 사전 심사에서 불확실성이 생기면 보수적으로 `PENDING_REVIEW` 또는 API 오류로 남긴다.

## 11. Audit 설계

기존 audit event를 재사용하되 payload에 거래 맥락을 포함한다.

```text
POLICY_CONTEXT_RETRIEVED
POLICY_ASSESSMENT_CREATED
POLICY_RAG_GUARDRAIL_APPLIED
EXCEPTION_REVIEW_PACKET_CREATED
```

추가 payload:

```text
assessment_context
transaction_id
event_id
purpose_id
sandbox_reason_codes
risk_signals
retrieved_policy_chunk_ids
policy_versions
```

API key, 원문 secret, 과도한 개인정보는 audit payload에 포함하지 않는다.

## 12. 테스트 계획

필수 테스트:

| 테스트 | 기대 결과 |
|---|---|
| 위험 송금 RAG 연결 | `PENDING_REVIEW`, gate 생성, policy assessment 포함 |
| 정상 송금 RAG 미호출 | `SUCCESS`, balance 차감, policy assessment 없음 |
| corpus 없음 | packet 생성 유지, limitation 기록 |
| retrieved refs 있음 | `ExceptionReviewPacket.policy_assessment.retrieved_policy_refs` 존재 |
| RAG가 decision 미생성 | approve/reject/block decision enum 없음 |
| 담당자 approve | 보류 송금 `SUCCESS`, balance 차감 |
| 담당자 reject | 보류 송금 `FAILED`, balance 유지 |
| graph fixture 경로 | `wait_for_exception_review` 전 assessment 생성 |
| Mock Banking API 경로 | `/transfers` 응답의 `agent_result_json.policy_assessment` 포함 |
| 기존 테스트 회귀 | 전체 `pytest` 통과 |

검증 명령:

```powershell
pytest
python -m arc_bridge_agent.demo student
python -m arc_bridge_agent.demo foreign_worker
python -m arc_bridge_agent.policy search "housing deposit payee mismatch missing evidence"
```

## 13. 구현 순서

1. `PolicyGroundedAssessment`에 거래 예외 context 필드를 추가한다.
2. `ExceptionReviewPacket.policy_assessment`를 추가한다.
3. 거래 예외 query builder/helper service를 추가한다.
4. `retrieve_transaction_policy_context` node를 추가한다.
5. `create_transaction_policy_assessment` node를 추가한다.
6. graph route와 `WorkflowRunner` next-node mapping을 수정한다.
7. `create_exception_review_packet()`이 matching assessment를 포함하게 수정한다.
8. `MockBankingService.create_transfer()` 위험 송금 경로에 같은 RAG helper를 연결한다.
9. `agent_result_json`에 policy assessment 축약 정보를 포함한다.
10. unit/API/graph regression 테스트를 추가한다.
11. `pytest`와 CLI demo를 실행한다.

## 14. 완료 기준

완료 기준은 다음과 같다.

```text
위험 송금이 실행 전에 PENDING_REVIEW로 보류되고,
해당 거래의 ExceptionReviewPacket에 Rule finding, recovery action, policy assessment가 함께 포함되며,
담당자는 Human Gate에서 정책 근거와 한계 사항을 확인한 뒤 승인/거절을 결정할 수 있다.

RAG는 송금 승인/거절을 직접 결정하지 않고,
정상 거래에는 불필요하게 호출되지 않으며,
기존 onboarding ReviewPacket RAG, FastAPI backend, Mock Banking API, CLI demo 테스트가 계속 통과한다.
```
