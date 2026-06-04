# node 설계

1. **공통 노드가 Playbook Config를 읽어서 다르게 동작한다**
2. **보완 요청, 담당자 승인, 예외 복구, ARC 전환은 분기/루프로 표현한다**

즉, 유학생용 그래프와 근로자용 그래프를 따로 만드는 게 아니라, 같은 그래프가 `selected_playbook`과 `playbook_version`을 보고 다르게 움직이는 구조야.

**전체 LangGraph 노드 초안**

```
initialize_case
↓
record_consent
↓
select_playbook_candidate
↓
load_playbook_requirements
↓
request_required_documents
↓
receive_documents
↓
parse_documents
↓
validate_documents
↓
route_after_validation
├─ generate_supplement_request
│  ↓
│  receive_supplement_documents
│  ↓
│  parse_documents
│  ↓
│  validate_documents
├─ create_review_packet
│  ↓
│  wait_for_officer_decision
│  ↓
│  apply_officer_decision
│  ├─ generate_supplement_request
│  ├─ manual_review
│  ├─ reject_case
│  └─ activate_limited_account_mock
↓
enter_settlement_mode
↓
create_settlement_timeline
↓
receive_transaction_event
↓
classify_transaction_exception
├─ update_transaction_status
└─ generate_recovery_action
   ↓
   wait_for_exception_review
   ↓
   update_transaction_status
↓
receive_arc_document
↓
parse_arc_document
↓
create_conversion_packet
↓
wait_for_conversion_decision
↓
complete_case
```

**노드별 역할**

| 노드 | 역할 |
| --- | --- |
| initialize_case | 케이스 생성, 기본정보 저장, 초기 상태 설정 |
| record_consent | 개인정보 처리 및 문서 분석 동의 기록 |
| select_playbook_candidate | 사용자 입력 기반 Playbook 후보 선택 |
| load_playbook_requirements | 후보 Playbook의 필수 서류, 검증 규칙, 거래 목적 로드 |
| request_required_documents | 고객에게 필요한 서류 목록 안내 |
| receive_documents | 문서 업로드 수신 및 메타데이터 저장 |
| parse_documents | OCR/Parser 호출, 핵심 필드 추출 |
| validate_documents | Playbook 규칙 기반 서류 검증 |
| route_after_validation | 검증 결과에 따라 보완/담당자확인/검토가능/수동심사 분기 |
| generate_supplement_request | 누락·불일치에 대한 보완 요청 생성 |
| receive_supplement_documents | 추가 문서 또는 설명 수신 |
| create_review_packet | 담당자용 사전 검토·위험평가 보조 패킷 생성 |
| wait_for_officer_decision | 담당자 결정 대기 |
| apply_officer_decision | 승인/보완/수동심사/반려 결정 반영 |
| manual_review | 수동 심사 상태로 전환 |
| reject_case | 반려 상태 기록 및 종료 안내 |
| activate_limited_account_mock | 한도제한 계좌 승인 상태 Mock 반영 |
| enter_settlement_mode | ARC 전 8주 정착금융 모드 진입 |
| create_settlement_timeline | Playbook 기반 예상 거래 타임라인 생성 |
| receive_transaction_event | Banking Sandbox 거래 이벤트 수신 |
| classify_transaction_exception | 거래 실패 원인 및 위험 신호 분류 |
| update_transaction_status | 정상/복구완료/검토필요 등 거래 상태 업데이트 |
| generate_recovery_action | 예외 복구 액션 생성 |
| wait_for_exception_review | 예외 거래에 대한 담당자 확인 대기 |
| receive_arc_document | ARC 문서 업로드 수신 |
| parse_arc_document | ARC 핵심 필드 추출 |
| create_conversion_packet | 기존 온보딩 정보와 ARC 정보 비교, 전환 패킷 생성 |
| wait_for_conversion_decision | 담당자 전환 결정 대기 |
| complete_case | 케이스 완료 및 최종 감사로그 기록 |

**핵심 분기 1: 문서 검증 후 라우팅**

```
validate_documents
↓
route_after_validation
├─ 필수 서류 누락
│  → generate_supplement_request
├─ 경미한 불일치
│  → create_review_packet with officer_checkpoints
├─ 핵심 불일치
│  → create_review_packet + manual_review recommendation
└─ 검토 가능
   → create_review_packet
```

여기서 중요한 건 이름 순서 불일치 같은 건 자동 반려가 아니라 `officer_checkpoints`로 넘기는 거야.

**핵심 분기 2: 담당자 결정 후 라우팅**

```
wait_for_officer_decision
↓
apply_officer_decision
├─ REQUEST_SUPPLEMENT
│  → generate_supplement_request
├─ MANUAL_REVIEW
│  → manual_review
├─ REJECTED
│  → reject_case
└─ APPROVED_LIMITED_ACCOUNT
   → activate_limited_account_mock
```

이 분기가 “AI가 승인하지 않는다”를 구조적으로 보여줘.

**핵심 분기 3: 거래 예외 처리**

```
receive_transaction_event
↓
classify_transaction_exception
├─ 정상
│  → update_transaction_status
├─ 증빙 부족
│  → generate_recovery_action
├─ 한도 초과
│  → generate_recovery_action
├─ 수취인 불일치
│  → generate_recovery_action
└─ 고위험/불확실
   → wait_for_exception_review
```

**핵심 분기 4: ARC 전환**

```
receive_arc_document
↓
parse_arc_document
↓
create_conversion_packet
↓
wait_for_conversion_decision
├─ 승인
│  → complete_case
├─ 보완 요청
│  → generate_supplement_request
└─ 수동 심사
   → manual_review
```

**Slice별 구현 순서**

최소 2개 Playbook을 최종 제출에 넣는다면, 구현은 이렇게 자르면 현실적이야.

| Slice | 범위 |
| --- | --- |
| Slice 1 | 케이스 생성 → Playbook 후보 → 필수 서류 안내 |
| Slice 2 | 문서 업로드 → OCR/필드 추출 → 서류 검증 → 보완 요청 |
| Slice 3 | 담당자 검토 패킷 → 담당자 결정 → 한도제한 계좌 Mock |
| Slice 4 | 정착금융 타임라인 → 거래 실패 이벤트 → 복구 액션 |
| Slice 5 | ARC 업로드 → 전환 패킷 → 케이스 완료 |
| Slice 6 | 감사로그 전체 연결 |

**설계상 주의점**

- Playbook마다 노드를 새로 만들지 않는다.
- `validate_student_documents`, `validate_worker_documents` 같은 노드명을 피한다.
- 대신 `validate_documents`가 `student.yaml`, `worker.yaml`을 읽어 다르게 판단한다.
- LLM 노드는 직접 상태를 확정하지 않고, Rule 결과를 설명하는 산출물만 만든다.
- 모든 분기점은 audit event를 남긴다.
- `wait_for_officer_decision`, `wait_for_conversion_decision`은 실제로는 API 입력 또는 DB 상태 변경을 기다리는 interrupt/gate로 설계한다.

**핵심 설계 문장**

> LangGraph는 Pre-ARC 온보딩의 공통 상태 흐름을 관리하고, Playbook Config는 각 노드 내부에서 필요한 서류, 검증 규칙, 거래 목적, 위험 신호, 복구 액션을 바꿔 끼우는 방식으로 동작한다. 따라서 유학생과 외국인 근로자 Playbook은 별도 그래프가 아니라 동일한 그래프의 config 차이로 구현된다.

**8주 정착금융 모드 상세화 반영**

정착금융 구간은 최종 구현에서 `enter_settlement_mode -> classify_transaction_exception` 수준의 단순 예외 처리로 끝내지 않는다. 이 구간은 Playbook Config의 거래 목적과 Banking Sandbox 이벤트를 연결하는 별도 하위 루프로 본다.

상세 기준 문서는 `docs/8주 정착금융 모드 상세 설계.md`이다.

```
enter_settlement_mode
↓
create_settlement_plan
↓
register_transaction_purposes
↓
create_settlement_timeline
↓
receive_transaction_event
↓
check_transaction_evidence
↓
classify_transaction_exception
↓
route_after_exception
├─ update_transaction_status
├─ generate_recovery_action
├─ wait_for_exception_review
│  ↓
│  apply_exception_decision
│  ↓
│  update_transaction_status
└─ manual_review
```

정착금융 세부 노드를 추가할 때도 Playbook별 전용 노드는 만들지 않는다. 예를 들어 `classify_student_deposit_exception`, `classify_worker_remittance_exception`처럼 나누지 않고, `classify_transaction_exception`이 `playbook_id`, `purpose_id`, `transaction_event`, `settlement_mode.transaction_purposes`를 읽어 다르게 판단한다.

이 구간에서 LLM은 거래 예외의 금융적 최종 판단을 하지 않고, Rule/Sandbox 기반 finding을 고객 안내문, 보완 질문, 담당자 검토 패킷으로 재구성한다. 담당자 결정이 필요한 경우 `wait_for_exception_review`에서 멈추고, `apply_exception_decision`만 최종 상태를 반영한다.

**구현 기준 문서**

구현 시 node 이름, route key, schema, audit event의 최종 기준은 `docs/agent 구현 계약서.md`를 따른다. 이 문서는 흐름과 설계 의도를 설명하고, 구현 계약서는 `/goal` 실행 시 흔들리지 않아야 하는 이름과 입출력 계약을 고정한다.
