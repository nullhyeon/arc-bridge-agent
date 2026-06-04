# playbook config 설계

핵심 원칙은 이거야.

> Playbook Config는 Agent의 전체 흐름을 바꾸지 않고, 공통 노드 안에서 필요한 서류, 검증 규칙, 거래 목적, 위험 신호, 복구 액션을 바꿔 끼우는 설정값이다.
> 

즉, `student_graph`, `worker_graph`를 따로 만들지 않고:

```
validate_documents(state, playbook_config)
create_settlement_timeline(state, playbook_config)
classify_transaction_exception(state, playbook_config)
generate_recovery_action(state, playbook_config)
```

이렇게 동작하는 구조야.

**Playbook Config가 정의해야 하는 것**

| 영역 | 내용 |
| --- | --- |
| 기본 정보 | playbook_id, version, display_name |
| 후보 조건 | 사용자 체류 목적, 허용 비자 유형, 필요한 핵심 증빙 |
| 필수 서류 | 여권, 비자, 입학허가서, 고용계약서, 거주증빙 등 |
| 문서별 필드 | 각 문서에서 추출해야 할 핵심 필드 |
| 검증 규칙 | 이름 일치, 생년월일 일치, 비자 유형, 만료일, 필수 서류 충족 등 |
| 담당자 확인 포인트 | 자동 판단하지 않고 담당자에게 보여줄 체크포인트 |
| 정착금융 거래 목적 | 등록금, 보증금, 급여, 생활비, 해외송금 등 |
| 거래 목적별 증빙 | 거래 목적마다 필요한 문서 |
| 위험 신호 | 수취인 불일치, 한도 초과, 증빙 부족, 반복 고액 송금 등 |
| 복구 액션 | 추가 문서 요청, 수취인 확인, 분할 납부, 담당자 검토 요청 등 |

**공통 Config 구조**

```yaml
playbook_id: student
version: "1.0.0"
display_name: "Student Pre-ARC Onboarding"

candidate_conditions:
  self_declared_purposes:
    - study
  accepted_visa_types:
    - D-2
    - D-4
  required_evidence_signals:
    - admission_letter

required_documents:
  - document_type: passport
    required: true
    purpose: identity
  - document_type: visa
    required: true
    purpose: stay_status
  - document_type: admission_letter
    required: true
    purpose: stay_purpose
  - document_type: residence_proof
    required: true
    purpose: residence

field_extraction:
  passport:
    - full_name
    - birth_date
    - nationality
    - passport_number
    - expiry_date
  visa:
    - full_name
    - birth_date
    - visa_type
    - expiry_date

validation_rules:
  - rule_id: required_documents_present
    type: required_document_check
    severity: high
  - rule_id: name_consistency
    type: field_match
    fields:
      - passport.full_name
      - visa.full_name
      - admission_letter.student_name
    severity: medium
    officer_review_on_mismatch: true
  - rule_id: visa_type_allowed
    type: enum_allowed
    field: visa.visa_type
    allowed_values:
      - D-2
      - D-4
    severity: high
  - rule_id: document_not_expired
    type: date_after_today
    fields:
      - passport.expiry_date
      - visa.expiry_date
    severity: high

officer_checkpoints:
  - verify_school_name
  - verify_name_order_difference
  - verify_residence_evidence
  - verify_transaction_purpose

settlement_mode:
  duration_weeks: 8
  transaction_purposes:
    tuition:
      display_name: "Tuition payment"
      required_evidence:
        - tuition_invoice
        - admission_letter
      risk_signals:
        - unknown_payee
        - amount_exceeds_invoice
      recovery_actions:
        - request_tuition_invoice
        - officer_review

    housing_deposit:
      display_name: "Housing deposit"
      required_evidence:
        - lease_contract
        - landlord_account
      risk_signals:
        - recipient_mismatch
        - limit_exceeded
        - missing_lease_contract
      recovery_actions:
        - request_lease_contract
        - verify_recipient
        - split_payment_guidance
        - officer_review
```

**유학생 Playbook**

유학생은 P0/P1에서 가장 선명한 메인 Playbook으로 두면 좋아.

```yaml
playbook_id: student
version: "1.0.0"
display_name: "유학생 Pre-ARC 온보딩"

candidate_conditions:
  self_declared_purposes:
    - study
  accepted_visa_types:
    - D-2
    - D-4
  required_evidence_signals:
    - admission_letter
    - tuition_invoice

required_documents:
  - passport
  - visa
  - admission_letter
  - tuition_invoice
  - residence_proof

primary_transaction_purposes:
  - tuition
  - dormitory_fee
  - housing_deposit
  - living_expense

key_risk_signals:
  - name_mismatch
  - residence_proof_missing
  - tuition_payee_unknown
  - recipient_mismatch
  - limit_exceeded
  - missing_lease_contract

default_recovery_actions:
  - request_residence_proof
  - request_name_difference_explanation
  - request_lease_contract
  - verify_recipient
  - officer_review
```

**외국인 근로자 Playbook**

두 번째 Playbook은 근로자가 제일 좋아 보여. 유학생과 차이가 명확해.

```yaml
playbook_id: foreign_worker
version: "1.0.0"
display_name: "외국인 근로자 Pre-ARC 온보딩"

candidate_conditions:
  self_declared_purposes:
    - work
  accepted_visa_types:
    - E-7
    - E-9
    - E-10
    - H-2
  required_evidence_signals:
    - employment_contract

required_documents:
  - passport
  - visa
  - employment_contract
  - workplace_confirmation
  - residence_proof

primary_transaction_purposes:
  - salary_receipt
  - housing_deposit
  - monthly_rent
  - living_expense
  - overseas_remittance

key_risk_signals:
  - employer_mismatch
  - visa_purpose_mismatch
  - salary_payer_unknown
  - third_party_salary_receipt
  - residence_proof_missing
  - repeated_overseas_remittance
  - limit_exceeded

default_recovery_actions:
  - request_employment_contract
  - verify_employer
  - request_salary_payer_confirmation
  - request_remittance_purpose
  - officer_review
```

**Rule 타입 설계**

Config에 들어갈 rule은 너무 자유롭게 만들면 구현이 어려워져.

P0/P1에서는 몇 가지 rule type만 지원하는 게 좋아.

| rule type | 역할 |
| --- | --- |
| required_document_check | 필수 서류 제출 여부 확인 |
| field_match | 이름, 생년월일 등 문서 간 필드 일치 여부 확인 |
| enum_allowed | 비자 유형 등 허용값 확인 |
| date_after_today | 문서 만료 여부 확인 |
| evidence_required_for_purpose | 거래 목적별 증빙 필요 여부 확인 |
| payee_match | 수취인과 증빙상 수취인 일치 여부 확인 |
| amount_within_limit | 거래 금액이 한도 내인지 확인 |
| high_risk_pattern | 반복 고액 송금 등 위험 패턴 확인 |

**Config와 코드의 경계**

| 고정 코드 | Playbook Config |
| --- | --- |
| LangGraph 노드 순서 | 필수 서류 목록 |
| CaseState 구조 | 허용 비자 유형 |
| Rule evaluator | 비교할 필드 |
| Document parser 인터페이스 | 거래 목적 |
| Review packet 생성 구조 | 담당자 확인 포인트 |
| Audit logger | 위험 신호 |
| Human approval gate | 복구 액션 템플릿 |

이 경계가 중요해. Config가 그래프 흐름 자체를 바꾸게 하면 설계가 복잡해지고 위험해져. Config는 “무엇을 검사할지”를 정하고, 그래프는 “언제 검사할지”를 정하는 역할이야.

**핵심 설계 문장**

> Playbook Config는 체류유형별 필수 서류, 허용 비자 유형, 문서 비교 필드, 거래 목적, 위험 신호, 복구 액션을 정의한다. LangGraph의 공통 노드는 이 Config를 읽어 유학생과 외국인 근로자 케이스를 서로 다른 기준으로 검증하지만, 전체 온보딩 흐름과 담당자 승인 게이트는 동일하게 유지한다.
> 

이제 다음은 **Rule / LLM / Human Gate 경계**를 잡으면 Agent 설계가 꽤 완성돼.

**정착금융 거래 목적 Config 보강**

8주 정착금융 모드를 구현하려면 `settlement_mode.transaction_purposes`를 단순 문자열 목록이 아니라 거래 목적별 mini policy로 다루는 게 좋다.

거래 목적 config는 최소 다음 항목을 가진다.

| 항목 | 설명 |
| --- | --- |
| `purpose_id` | `tuition`, `housing_deposit`, `salary_receipt` 등 안정적인 식별자 |
| `display_name` | 고객/담당자에게 보여줄 이름 |
| `expected_week` | 8주 모드 안에서 예상 발생 주차 |
| `expected_amount_range` | 정상 범위로 기대하는 금액대 |
| `required_evidence` | 목적별 필수 증빙 |
| `allowed_payees` | 학교, 임대인, 고용주 등 예상 수취인 후보 |
| `risk_signals` | 목적별 위험 신호 |
| `recovery_actions` | 허용된 복구 액션 목록 |
| `human_gate_triggers` | 담당자 확인으로 넘길 조건 |

예시는 다음과 같다.

```yaml
settlement_mode:
  duration_weeks: 8
  transaction_purposes:
    - purpose_id: housing_deposit
      display_name: "Housing deposit"
      expected_week: 2
      expected_amount_range:
        min: 1000000
        max: 10000000
        currency: KRW
      required_evidence:
        - lease_contract
        - landlord_account
      allowed_payees:
        source: linked_evidence
        fields:
          - lease_contract.landlord_name
          - landlord_account.account_holder
      risk_signals:
        - limit_exceeded
        - recipient_mismatch
        - missing_lease_contract
      recovery_actions:
        - request_lease_contract
        - verify_recipient
        - split_payment_guidance
        - officer_review
      human_gate_triggers:
        - limit_exceeded
        - recipient_mismatch
```

이렇게 두면 LangGraph는 동일한 노드를 유지하면서도 유학생의 보증금 송금, 근로자의 급여 수령, 해외송금 확인을 같은 구조로 처리할 수 있다. 상세 기준은 `docs/8주 정착금융 모드 상세 설계.md`를 따른다.
