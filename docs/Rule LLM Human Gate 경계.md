# Rule / LLM / Human Gate 경계

좋아. 이 경계는 심사위원이 봤을 때 “금융 Agent로서 안전하게 설계됐는가”를 판단하는 핵심이야.

핵심 원칙은 이거야.

> Rule은 판단 기준을 적용하고, LLM은 판단 결과를 설명하며, Human Gate는 금융적 결정을 확정한다.
> 

**1. Rule Engine이 맡는 일**

Rule Engine은 정해진 기준으로 반복 가능하게 판단해야 하는 일을 맡아.

여기서는 LLM이 아니라 Rule이 1차 판단자야.

| 영역 | Rule Engine 책임 |
| --- | --- |
| 필수 서류 검증 | Playbook별 필수 문서가 제출됐는지 확인 |
| 비자 유형 검증 | D-2/D-4, E-7/E-9 등 Playbook별 허용 비자 여부 확인 |
| 필드 일치 검증 | 이름, 생년월일, 국적 등 문서 간 일치 여부 확인 |
| 문서 만료 검증 | 여권, 비자 등 만료일 확인 |
| 거주증빙 확인 | residence_proof 제출 여부 및 필드 존재 여부 확인 |
| 거래 목적별 증빙 확인 | 등록금, 보증금, 급여, 해외송금별 필요한 증빙 확인 |
| 수취인 일치 검증 | 거래 수취인과 증빙상 수취인/임대인/학교 계좌 일치 여부 확인 |
| 한도 초과 검증 | 거래 금액이 제한계좌 한도를 초과하는지 확인 |
| 위험 신호 분류 | 반복 고액 송금, 제3자 급여 수령 등 사전 정의된 위험 신호 탐지 |
| 라우팅 판단 | 보완 요청, 담당자 확인, 수동 심사 추천, 검토 가능 상태 결정 |

Rule Engine 산출물은 이런 식이 좋아.

```
validation_findings
- finding_type
- severity
- rule_id
- rule_version
- affected_documents
- affected_fields
- evidence_refs
- recommended_action
- requires_officer_review
```

**2. LLM이 맡는 일**

LLM은 “판단을 확정”하는 게 아니라, Rule과 Parser가 만든 결과를 사람이 이해할 수 있게 바꾸는 역할이야.

| 영역 | LLM 책임 |
| --- | --- |
| 보완 요청 문장 생성 | 누락 서류와 이유를 고객이 이해하기 쉽게 설명 |
| 담당자 요약 생성 | 제출 서류, 추출 필드, 위험 신호, 확인 포인트를 요약 |
| 불일치 설명 | 이름 순서 차이, 표기 차이 등 의미적 불일치를 설명 |
| 예외 복구 안내 | 거래 실패 원인에 따른 다음 행동을 안내 |
| 다국어 안내 | 고객 언어에 맞춰 보완 요청/안내 문구 생성 |
| 담당자 확인 질문 초안 | 담당자가 확인해야 할 질문 목록 생성 |

LLM 산출물은 항상 Rule 결과에 근거해야 해.

```
LLM 입력:
- validation_findings
- extracted_fields 요약
- playbook_id/version
- evidence_refs
- allowed_output_schema

LLM 출력:
- supplement_message
- officer_summary
- recovery_explanation
- customer_next_actions
```

LLM이 하면 안 되는 일:

```
계좌 승인/반려 결정
AML/STR 판단
위험 고객 확정
비자 진위 확정
규칙 변경
문서 추출값 사실성 단독 확정
```

**3. Human Gate가 맡는 일**

Human Gate는 금융적 책임이 있는 최종 결정 지점이야.

Agent는 근거를 만들고, 담당자는 결정을 기록한다.

| 게이트 | 담당자 결정 |
| --- | --- |
| 사전 검토 패킷 확인 | 제출 증빙과 Agent findings 검토 |
| 한도제한 계좌 결정 | 승인, 보완 요청, 수동 심사, 반려 |
| 예외 거래 처리 | 복구 허용, 추가 보완, 수동 심사, 반려 |
| 고위험/불확실 케이스 | 수동 심사 전환 또는 추가 확인 |
| ARC 후 전환 | 정식 전환 승인, 보완 요청, 수동 심사 |

담당자 결정은 반드시 사유와 함께 저장하는 게 좋아.

```
officer_decision
- decision_type
- decision_reason
- reviewed_findings
- override_reason
- decided_by
- decided_at
```

**4. 경계 예시**

| 상황 | Rule | LLM | Human Gate |
| --- | --- | --- | --- |
| 거주증빙 누락 | 필수 서류 누락 finding 생성 | 고객에게 보완 요청 문장 생성 | 필요 시 담당자가 발송/보완 결정 |
| 여권명과 입학허가서명 순서 차이 | name_mismatch finding 생성, severity medium | “성/이름 순서 차이 가능성” 설명 | 담당자가 동일인 여부 확인 |
| D-2 비자 확인 | 허용 비자 rule 통과 | 담당자 요약에 근거 포함 | 담당자가 검토 |
| 비자가 Playbook과 불일치 | visa_type_mismatch finding 생성 | 보완/수동심사 안내 문장 생성 | 담당자가 수동 심사 또는 반려 결정 |
| 보증금 송금 한도 초과 | limit_exceeded finding 생성 | 분할 납부/담당자 검토 안내 | 담당자가 예외 처리 여부 결정 |
| 수취인 불일치 | payee_mismatch finding 생성 | 계약서/수취인 확인 요청 생성 | 담당자가 예외 거래 검토 |
| ARC 정보 불일치 | field mismatch finding 생성 | 전환 검토 요약 생성 | 담당자가 전환 승인/보완/수동심사 결정 |

**5. 라우팅 책임**

라우팅은 Rule 결과와 담당자 결정에 따라 LangGraph가 수행해.

```
Rule findings:
- no critical findings → create_review_packet
- missing required document → generate_supplement_request
- medium mismatch → create_review_packet with officer_checkpoints
- high severity mismatch → manual_review recommendation

Officer decision:
- APPROVED_LIMITED_ACCOUNT → activate_limited_account_mock
- REQUEST_SUPPLEMENT → generate_supplement_request
- MANUAL_REVIEW → manual_review
- REJECTED → reject_case
```

여기서 LLM은 라우팅 조건을 만들지 않고, 라우팅 결과를 설명하는 역할만 맡기는 게 안전해.

**6. 감사로그 경계**

각 계층은 서로 다른 로그를 남겨야 해.

| 계층 | 감사로그 내용 |
| --- | --- |
| Parser | parser_name, parser_version, document_id, extracted_fields, confidence |
| Rule Engine | rule_id, rule_version, input_refs, finding, severity |
| LLM | prompt_template_version, prompt_hash, model_name, output_schema, generated_text_ref |
| LangGraph | node_name, previous_status, next_status, route_reason |
| Human Gate | decision_type, decision_reason, officer_id, decided_at |
| Sandbox | mock_event_id, event_type, transaction_amount, result |

**핵심 설계 문장**

> Rule Engine은 Playbook 기준에 따라 반복 가능하고 감사 가능한 판단을 수행하고, LLM은 그 판단 결과를 고객과 담당자가 이해할 수 있는 문장과 요약으로 변환한다. 계좌 승인, 반려, 예외 처리, ARC 후 전환 같은 금융적 결정은 Human Gate를 통해 담당자가 확정하며, 각 단계의 입력·출력·버전·결정 사유는 감사로그로 기록한다.
> 

이걸로 Agent 설계의 큰 축은 거의 완성됐어.

다음으로는 **Agent 설계 전체를 제출용 섹션으로 정리**하거나, 더 깊게 가려면 **API/DB/화면 설계**로 넘어갈 수 있어.

**구현 기준 문서**

Rule ID, route key, LLM structured output schema, Human Gate decision enum, audit event 이름의 최종 구현 기준은 `docs/agent 구현 계약서.md`를 따른다. 이 문서는 책임 경계를 설명하고, 구현 계약서는 코드와 테스트가 따라야 할 구체 이름과 상태 전이 조건을 고정한다.
