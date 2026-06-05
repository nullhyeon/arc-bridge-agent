# Mock Banking API 설계

## 1. 설계 목적

현재 `BankingSandbox`는 미리 정의된 `TransactionEvent` fixture를 agent graph에 주입하는 테스트/데모용 이벤트 생성기다. 다음 단계에서는 제한계좌 발급 이후 사용자가 입금과 송금을 수행하고, agent가 해당 거래를 즉시 다루는 데모를 보여주기 위해 같은 FastAPI backend 안에 Mock Banking API를 추가한다.

핵심 원칙은 다음과 같다.

```text
Mock Banking API는 실제 은행 API가 아니다.
제한계좌, 잔액, 거래 내역을 SQLite에 기록하는 데모용 banking ledger이다.

송금은 agent 사전 심사를 통과해야 실행된다.
입금은 항상 성공 처리하고, agent는 사후 모니터링 결과를 붙인다.
```

## 2. 현재 BankingSandbox와의 관계

| 구성요소 | 역할 |
|---|---|
| `BankingSandbox` | 테스트 가능한 `TransactionEvent` fixture 생성 |
| `MockBankingService` | 계좌, 잔액, 입금, 송금, 거래 ledger 관리 |
| `AgentService` | Mock Banking transaction을 `TransactionEvent`로 변환해 rule/LLM/Human Gate 처리 |
| `RuleEngine` | 목적, 한도, 수취인, 증빙, reason code 기반 거래 위험 판단 |
| `Human Gate` | 보류된 송금의 최종 실행/거절 결정 |

`BankingSandbox`는 유지한다. 새 Mock Banking API는 fixture 기반 sandbox를 대체하지 않고, 실제 데모 UX를 위한 계좌/거래 layer로 추가한다.

## 3. 핵심 정책

### 3.1 송금

송금은 거래 실행 전 agent가 사전 심사한다.

```text
POST /banking/accounts/{account_id}/transfers
→ transfer intent 생성
→ TransactionEvent 후보 생성
→ RuleEngine/agent 사전 평가
→ 정상 거래면 SUCCESS + 잔액 차감
→ 위험 거래면 PENDING_REVIEW + 잔액 미차감 + Human Gate 생성
```

송금 상태:

| 조건 | banking status | agent_review_status | 잔액 |
|---|---|---|---|
| 정상 송금 | `SUCCESS` | `NORMAL` | 차감 |
| 위험 송금 | `PENDING_REVIEW` | `REVIEW_REQUIRED` | 유지 |
| 담당자 승인 | `SUCCESS` | `APPROVED_BY_OFFICER` | 차감 |
| 담당자 거절 | `FAILED` | `REJECTED_BY_OFFICER` | 유지 |

위험 송금은 `FAILED`가 아니라 `PENDING_REVIEW`로 둔다. 이 상태는 "agent가 송금을 실행 전 붙잡아 둔 상태"이며, 담당자 승인 후 실제 실행될 수 있다.

### 3.2 입금

입금은 은행 처리 관점에서 항상 성공한다.

```text
POST /banking/accounts/{account_id}/deposits
→ ledger에 SUCCESS transaction 저장
→ 잔액 증가
→ agent 사후 모니터링
→ 이상 징후가 있으면 agent_review_status=REVIEW_REQUIRED
```

입금 상태:

| 조건 | banking status | agent_review_status | 잔액 |
|---|---|---|---|
| 정상 입금 | `SUCCESS` | `NORMAL` | 증가 |
| 이상 징후 입금 | `SUCCESS` | `REVIEW_REQUIRED` | 증가 |

1차 구현에서 입금 이상 징후는 외국인 근로자 급여 입금의 지급자 불일치만 다룬다.

```text
purpose_id=salary_receipt
payer_name != expected_payer_name
→ SALARY_PAYER_MISMATCH
→ agent_review_status=REVIEW_REQUIRED
```

학생 케이스의 입금은 우선 정상 입금으로만 다룬다.

## 4. API 설계

### 4.1 제한계좌 생성

```text
POST /banking/cases/{case_id}/limited-account
```

처리:

1. case 존재 확인
2. case의 limited account 상태 확인
3. banking account 생성
4. `CaseState.limited_account.account_id`와 연결
5. account 정보 반환

응답 예시:

```json
{
  "account_id": "limited-a1b2c3d4",
  "case_id": "case-student-1234abcd",
  "account_type": "limited",
  "status": "ACTIVE",
  "balance": 0,
  "currency": "KRW",
  "daily_transfer_limit": 3000000
}
```

### 4.2 계좌 조회

```text
GET /banking/accounts/{account_id}
```

### 4.3 입금

```text
POST /banking/accounts/{account_id}/deposits
```

요청 예시:

```json
{
  "amount": 2700000,
  "currency": "KRW",
  "purpose_id": "salary_receipt",
  "payer_name": "Unknown Payroll Services",
  "expected_payer_name": "JB Mobility"
}
```

처리:

1. account 존재 확인
2. deposit transaction 생성
3. 잔액 증가
4. `TransactionEvent` 생성
5. agent 모니터링 실행
6. `agent_result_json` 저장
7. transaction + agent result 반환

### 4.4 송금

```text
POST /banking/accounts/{account_id}/transfers
```

요청 예시:

```json
{
  "amount": 8000000,
  "currency": "KRW",
  "purpose_id": "housing_deposit",
  "payee_name": "Kim Minho",
  "expected_payee_name": "Park Jisoo",
  "evidence_document_types": []
}
```

처리:

1. account 존재 확인
2. transfer intent 생성
3. `TransactionEvent` 후보 생성
4. agent 사전 심사 실행
5. 정상 거래면 ledger status=`SUCCESS`, 잔액 차감
6. 위험 거래면 ledger status=`PENDING_REVIEW`, 잔액 유지
7. `agent_result_json` 저장
8. transaction + agent result 반환

### 4.5 거래 내역 조회

```text
GET /banking/accounts/{account_id}/transactions
```

거래 내역에는 agent 판단 결과를 포함한다.

```json
{
  "transaction_id": "bank-tx-1234",
  "transaction_type": "TRANSFER",
  "purpose_id": "housing_deposit",
  "amount": 8000000,
  "status": "PENDING_REVIEW",
  "agent_review_status": "REVIEW_REQUIRED",
  "sandbox_reason_codes": [
    "LIMIT_EXCEEDED",
    "PAYEE_MISMATCH",
    "MISSING_EVIDENCE"
  ],
  "agent_result_json": {
    "route": "officer_review_required",
    "risk_signals": [
      "LIMIT_EXCEEDED",
      "PAYEE_MISMATCH",
      "MISSING_REQUIRED_EVIDENCE"
    ],
    "recommended_actions": [
      "request_lease_contract",
      "verify_recipient",
      "officer_review"
    ]
  }
}
```

## 5. SQLite 설계

### 5.1 banking_accounts

| column | 설명 |
|---|---|
| `account_id` | mock 계좌 id |
| `case_id` | 연결된 case id |
| `account_type` | `limited` |
| `status` | `ACTIVE`, `CLOSED` |
| `balance` | 현재 잔액 |
| `currency` | 기본 `KRW` |
| `daily_transfer_limit` | 데모용 일일 송금 한도 |
| `created_at` | 생성 시각 |
| `updated_at` | 수정 시각 |

### 5.2 banking_transactions

| column | 설명 |
|---|---|
| `transaction_id` | mock banking 거래 id |
| `account_id` | 계좌 id |
| `case_id` | case id |
| `transaction_type` | `DEPOSIT`, `TRANSFER` |
| `purpose_id` | 거래 목적 |
| `amount` | 금액 |
| `currency` | 통화 |
| `counterparty_name` | 입금자 또는 수취인 |
| `expected_counterparty_name` | 증빙상 기대 거래 상대 |
| `status` | `SUCCESS`, `PENDING_REVIEW`, `FAILED` |
| `agent_review_status` | `NORMAL`, `REVIEW_REQUIRED`, `APPROVED_BY_OFFICER`, `REJECTED_BY_OFFICER` |
| `balance_before` | 거래 전 잔액 |
| `balance_after` | 거래 후 잔액 또는 보류 시 기존 잔액 |
| `sandbox_result` | `SUCCESS`, `PENDING_REVIEW`, `FAILED` |
| `sandbox_reason_codes` | reason code 목록 |
| `event_json` | agent에 넘긴 `TransactionEvent` JSON |
| `agent_result_json` | route, risk_signals, recommended_actions, gate 정보 |
| `created_at` | 생성 시각 |
| `updated_at` | 수정 시각 |

기존 `transactions` 테이블은 agent가 처리한 `TransactionEvent` 기록용으로 유지한다.

```text
banking_transactions = mock bank ledger
transactions = agent processed transaction event history
```

## 6. Agent 처리 결과

Mock Banking API는 거래 생성 중 agent 처리 결과를 저장한다.

권장 `agent_result_json` 구조:

```json
{
  "route": "officer_review_required",
  "risk_signals": ["LIMIT_EXCEEDED"],
  "recommended_actions": ["officer_review"],
  "findings": [],
  "gate": {
    "gate_id": "gate-1234",
    "gate_type": "transaction_exception_review",
    "status": "pending"
  }
}
```

LLM은 송금 승인/거절을 직접 결정하지 않는다. RuleEngine이 route와 finding을 만들고, LLM은 복구 안내/담당자 검토 패킷 설명을 만든다. 최종 실행 여부는 Human Gate가 결정한다.

## 7. 보류 송금 후처리

보류 송금은 담당자 결정 후 상태가 바뀐다.

```text
PENDING_REVIEW + officer approve
→ SUCCESS
→ balance 차감
→ agent_review_status=APPROVED_BY_OFFICER

PENDING_REVIEW + officer reject
→ FAILED
→ balance 유지
→ agent_review_status=REJECTED_BY_OFFICER
```

1차 구현에서는 기존 `transaction_exception_review` Human Gate decision과 연결한다. 담당자 승인 시 해당 banking transaction을 실행하고, 거절 시 실패 처리한다.

## 8. 데모 시나리오

### A. 학생 정상 등록금 송금

```text
1. 제한계좌 생성
2. 5,000,000 KRW 입금
3. tuition 3,500,000 KRW 송금
4. 학교명/수취인/금액/증빙 조건 충족
5. status=SUCCESS
6. 잔액 1,500,000 KRW
```

### B. 학생 위험 보증금 송금

```text
1. housing_deposit 8,000,000 KRW 송금 요청
2. LIMIT_EXCEEDED + PAYEE_MISMATCH + MISSING_EVIDENCE
3. status=PENDING_REVIEW
4. 잔액 유지
5. agent_result_json에 risk_signals/recommended_actions 저장
6. transaction_exception_review gate 생성
```

### C. 외국인 근로자 급여 입금 이상 감지

```text
1. salary_receipt 2,700,000 KRW 입금
2. payer_name=Unknown Payroll Services
3. expected_payer_name=JB Mobility
4. banking status=SUCCESS
5. 잔액 증가
6. agent_review_status=REVIEW_REQUIRED
7. risk_signals=[SALARY_PAYER_MISMATCH]
```

## 9. 구현 제외 사항

1차 구현에서 제외한다.

```text
실제 은행 API
외부 결제망/송금망 연동
계좌 인증/본인인증
동시성 잠금/잔액 race condition 정교화
일별 한도 누적 계산
거래 취소 API
거래 예약/반복 거래
다중 계좌
프론트엔드 UI
```

## 10. 테스트 계획

필수 테스트:

| 테스트 | 기대 결과 |
|---|---|
| 제한계좌 생성 | `banking_accounts` 저장, case 연결 |
| 계좌 조회 | balance/status 반환 |
| 정상 입금 | `SUCCESS`, balance 증가, agent_review_status=`NORMAL` |
| 급여 지급자 불일치 입금 | `SUCCESS`, balance 증가, agent_review_status=`REVIEW_REQUIRED` |
| 정상 등록금 송금 | `SUCCESS`, balance 차감 |
| 위험 보증금 송금 | `PENDING_REVIEW`, balance 유지, agent_result_json 저장 |
| 위험 송금 Human Gate | `transaction_exception_review` pending gate 생성 |
| 담당자 승인 | 보류 송금 `SUCCESS`, balance 차감 |
| 담당자 거절 | 보류 송금 `FAILED`, balance 유지 |
| 거래 내역 조회 | banking transaction + agent result 반환 |
| 기존 BankingSandbox fixture 테스트 | 계속 통과 |
| 기존 agent workflow/API 테스트 | 계속 통과 |

검증 명령:

```powershell
pytest
python -m arc_bridge_agent.demo student
python -m arc_bridge_agent.demo foreign_worker
```

## 11. 완료 기준

완료 기준:

```text
제한계좌 발급 이후 같은 FastAPI backend에서 입금/송금을 생성할 수 있고,
송금은 실행 전 agent 사전 심사를 거쳐 정상 거래만 잔액 차감되며,
위험 송금은 PENDING_REVIEW로 보류되고 Human Gate와 연결된다.
입금은 항상 SUCCESS로 잔액에 반영되며, agent가 이상 징후를 사후 모니터링한다.
거래 내역 조회에서 banking 상태와 agent 판단 결과를 함께 확인할 수 있다.
```
