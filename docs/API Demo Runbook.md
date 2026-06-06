# API Demo Runbook

작성일: 2026-06-06

이 문서는 Web UI 없이 FastAPI backend만으로 Arc Bridge Agent 데모를 재현하는 절차를 정리한다. 프론트엔드 구현 전에는 이 runbook을 기준으로 API contract와 화면 연결 순서를 맞춘다.

## 1. 데모 목표

API 데모는 두 가지 흐름을 보여준다.

1. Agent workflow demo
   - demo case 생성
   - onboarding Human Gate에서 멈춤
   - 담당자 승인 후 제한계좌/정착금융/거래 예외 Human Gate로 이동
   - 거래 예외 승인 후 ARC 전환 Human Gate로 이동
   - ARC 전환 승인 후 case 완료

2. Mock Banking transfer pre-review demo
   - 제한계좌 발급
   - 입금으로 잔액 생성
   - 정상 송금은 즉시 `SUCCESS`
   - 위험 송금은 실행 전 `PENDING_REVIEW`
   - 위험 송금 응답에 `agent_result_json.policy_assessment` 포함
   - 담당자 승인/거절에 따라 pending banking transaction 처리

## 2. 사전 준비

### 2.1 환경 변수

프로젝트 루트의 `.env`에 다음 값이 있어야 한다.

```text
OPENAI_API_KEY=...
OPENAI_MODEL=...
LLAMA_CLOUD_API_KEY=...
```

secret 값은 터미널 출력, 문서, git diff에 남기지 않는다.

### 2.2 작업 디렉터리

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
```

### 2.3 Policy corpus ingest

Policy RAG 근거를 API demo에서 확인하려면 서버가 사용하는 SQLite DB에 corpus를 먼저 ingest한다. 기본 DB를 사용할 경우 다음 명령을 실행한다.

```powershell
$env:PYTHONPATH="src"
python -m arc_bridge_agent.policy ingest policy_corpus
python -m arc_bridge_agent.policy search "limited account pending review transfer exception"
```

기대 결과:

```text
ingested=6 chunks=31
settlement_transaction_review_policy / Section TX-007
```

corpus를 ingest하지 않아도 위험 송금은 `PENDING_REVIEW`로 보류된다. 다만 `policy_assessment.policy_ref_ids`는 비어 있고 `limitations`에 근거 부족이 남는다.

### 2.4 FastAPI 서버 실행

별도 터미널에서 실행한다.

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
$env:PYTHONPATH="src"
python -m uvicorn arc_bridge_agent.api.app:app --host 127.0.0.1 --port 8000 --reload
```

이후 다른 터미널에서 공통 base URL을 설정한다.

```powershell
$Base = "http://127.0.0.1:8000"
```

## 3. Flow A: Agent Workflow Demo

이 흐름은 `/demo/cases/student`를 사용한다. demo case에는 학생 applicant와 sample documents가 이미 들어 있으므로 별도 문서 업로드 없이 graph를 실행할 수 있다.

### 3.1 Demo case 생성

```powershell
$case = Invoke-RestMethod -Method Post "$Base/demo/cases/student"
$caseId = $case.case_id
$case
```

확인할 값:

```text
playbook_id = student
next_node = initialize_case
```

### 3.2 Onboarding Human Gate까지 실행

```powershell
$run = Invoke-RestMethod -Method Post "$Base/cases/$caseId/run"
$onboardingGateId = $run.gate.gate_id
$run
```

기대 상태:

```text
run_status = waiting_human
gate.gate_type = onboarding_officer_decision
next_node = apply_officer_decision
```

### 3.3 온보딩 담당자 승인

```powershell
$body = @{
  decision_type = "APPROVED_LIMITED_ACCOUNT"
  decision_reason = "Officer confirmed the review packet."
  reviewed_findings = @()
} | ConvertTo-Json -Depth 8

$run = Invoke-RestMethod `
  -Method Post `
  "$Base/cases/$caseId/gates/$onboardingGateId/decisions" `
  -ContentType "application/json" `
  -Body $body

$exceptionGateId = $run.gate.gate_id
$run
```

기대 상태:

```text
run_status = waiting_human
gate.gate_type = transaction_exception_review
```

이 단계에서 backend는 제한계좌 mock 활성화, 8주 정착금융 진입, 거래 이벤트 수신, 거래 예외 분류, 거래 예외 Policy RAG assessment 생성 후 `ExceptionReviewPacket`을 만든다.

### 3.4 거래 예외 담당자 승인

```powershell
$body = @{
  decision = "APPROVE_EXCEPTION"
  officer_notes = "Officer approved the exception recovery path."
} | ConvertTo-Json -Depth 8

$run = Invoke-RestMethod `
  -Method Post `
  "$Base/cases/$caseId/gates/$exceptionGateId/decisions" `
  -ContentType "application/json" `
  -Body $body

$conversionGateId = $run.gate.gate_id
$run
```

기대 상태:

```text
run_status = waiting_human
gate.gate_type = arc_conversion_decision
```

### 3.5 ARC 전환 담당자 승인

```powershell
$body = @{
  decision = "APPROVED_CONVERSION"
  decision_reason = "ARC identity matched onboarding history."
} | ConvertTo-Json -Depth 8

$run = Invoke-RestMethod `
  -Method Post `
  "$Base/cases/$caseId/gates/$conversionGateId/decisions" `
  -ContentType "application/json" `
  -Body $body

$run
```

기대 상태:

```text
run_status = completed
onboarding_status = COMPLETED
```

### 3.6 최종 state 확인

```powershell
$detail = Invoke-RestMethod -Method Get "$Base/cases/$caseId"
$detail.state.onboarding_status
$detail.state.review_packet.policy_assessment.summary
$detail.state.exception_review_packets[-1].policy_assessment.summary
$detail.state.conversion_decision
```

확인 포인트:

```text
state.review_packet.policy_assessment != null
state.exception_review_packets[-1].policy_assessment.assessment_context = transaction_exception
state.exception_review_decisions exists
state.conversion_decision exists
```

### 3.7 Audit / snapshot 확인

```powershell
$events = Invoke-RestMethod -Method Get "$Base/cases/$caseId/audit-events"
$events.event_type

$snapshots = Invoke-RestMethod -Method Get "$Base/cases/$caseId/snapshots"
$snapshots.Count
```

핵심 audit event:

```text
REVIEW_PACKET_CREATED
TRANSACTION_POLICY_CONTEXT_RETRIEVED
TRANSACTION_POLICY_ASSESSMENT_CREATED
EXCEPTION_REVIEW_PACKET_CREATED
CONVERSION_PACKET_CREATED
CASE_COMPLETED
```

## 4. Flow B: Mock Banking Transfer Pre-review Demo

이 흐름은 실제 banking ledger 데모다. 제한계좌를 발급하고 입금/송금을 만들어 agent가 거래를 어떻게 사전심사하는지 보여준다.

### 4.1 Demo case 생성

```powershell
$case = Invoke-RestMethod -Method Post "$Base/demo/cases/student"
$caseId = $case.case_id
```

### 4.2 제한계좌 발급

```powershell
$account = Invoke-RestMethod -Method Post "$Base/banking/cases/$caseId/limited-account"
$accountId = $account.account_id
$account
```

기대 상태:

```text
status = ACTIVE
balance = 0
daily_transfer_limit = 3000000
```

### 4.3 입금

```powershell
$body = @{
  amount = 10000000
  currency = "KRW"
  purpose_id = "living_expense"
} | ConvertTo-Json -Depth 8

$deposit = Invoke-RestMethod `
  -Method Post `
  "$Base/banking/accounts/$accountId/deposits" `
  -ContentType "application/json" `
  -Body $body

$deposit
```

기대 상태:

```text
status = SUCCESS
agent_review_status = NORMAL
balance_after = 10000000
```

### 4.4 정상 등록금 송금

```powershell
$body = @{
  amount = 3500000
  currency = "KRW"
  purpose_id = "tuition"
  payee_name = "Jeonbuk Global University"
  expected_payee_name = "Jeonbuk Global University"
  evidence_document_types = @("tuition_invoice", "admission_letter")
} | ConvertTo-Json -Depth 8

$normalTransfer = Invoke-RestMethod `
  -Method Post `
  "$Base/banking/accounts/$accountId/transfers" `
  -ContentType "application/json" `
  -Body $body

$normalTransfer
```

기대 상태:

```text
status = SUCCESS
agent_review_status = NORMAL
agent_result_json.route = transaction_normal
agent_result_json.policy_assessment 없음
balance_after = 6500000
```

### 4.5 위험 보증금 송금

정상 등록금 송금을 먼저 실행했다면 잔액이 6,500,000원이므로, 아래 데모 전에 계좌에 3,500,000원을 추가 입금해 다시 10,000,000원 잔액을 준비한다. 정상 송금 단계를 건너뛰었다면 이 top-up은 생략해도 된다.

```powershell
$body = @{
  amount = 3500000
  currency = "KRW"
  purpose_id = "living_expense"
} | ConvertTo-Json -Depth 8

Invoke-RestMethod `
  -Method Post `
  "$Base/banking/accounts/$accountId/deposits" `
  -ContentType "application/json" `
  -Body $body
```

```powershell
$body = @{
  amount = 8000000
  currency = "KRW"
  purpose_id = "housing_deposit"
  payee_name = "Kim Minho"
  expected_payee_name = "Park Jisoo"
  evidence_document_types = @()
} | ConvertTo-Json -Depth 8

$riskyTransfer = Invoke-RestMethod `
  -Method Post `
  "$Base/banking/accounts/$accountId/transfers" `
  -ContentType "application/json" `
  -Body $body

$riskyTransfer
$riskyGateId = $riskyTransfer.agent_result_json.gate.gate_id
```

기대 상태:

```text
status = PENDING_REVIEW
agent_review_status = REVIEW_REQUIRED
balance_before = balance_after
agent_result_json.gate.gate_type = transaction_exception_review
agent_result_json.risk_signals includes LIMIT_EXCEEDED
agent_result_json.risk_signals includes PAYEE_MISMATCH
agent_result_json.risk_signals includes MISSING_REQUIRED_EVIDENCE
agent_result_json.policy_assessment.assessment_id exists
agent_result_json.policy_assessment.summary exists
agent_result_json.policy_assessment.policy_ref_ids exists
agent_result_json.policy_assessment.limitations exists
```

### 4.6 위험 송금 담당자 승인

```powershell
$body = @{
  decision = "APPROVE_EXCEPTION"
  officer_notes = "Officer approved this pending transfer."
} | ConvertTo-Json -Depth 8

$decision = Invoke-RestMethod `
  -Method Post `
  "$Base/cases/$caseId/gates/$riskyGateId/decisions" `
  -ContentType "application/json" `
  -Body $body

$accountAfter = Invoke-RestMethod -Method Get "$Base/banking/accounts/$accountId"
$transactions = Invoke-RestMethod -Method Get "$Base/banking/accounts/$accountId/transactions"
$accountAfter
$transactions
```

기대 상태:

```text
pending transaction status = SUCCESS
pending transaction agent_review_status = APPROVED_BY_OFFICER
계좌 잔액 차감
```

### 4.7 위험 송금 담당자 거절

거절 흐름은 새 위험 송금을 만든 뒤 다음 decision을 제출한다.

```powershell
$body = @{
  decision = "REJECT_TRANSACTION"
  officer_notes = "Officer rejected this pending transfer."
} | ConvertTo-Json -Depth 8

$decision = Invoke-RestMethod `
  -Method Post `
  "$Base/cases/$caseId/gates/$riskyGateId/decisions" `
  -ContentType "application/json" `
  -Body $body
```

기대 상태:

```text
pending transaction status = FAILED
pending transaction agent_review_status = REJECTED_BY_OFFICER
계좌 잔액 유지
```

## 5. Optional: 직접 case 생성 후 구조화 문서 추가

프론트에서 직접 applicant/document form을 붙일 때는 `/demo/cases/{playbook_id}` 대신 `/cases`와 `/documents`를 사용한다.

### 5.1 Case 생성

```powershell
$body = @{
  playbook_id = "student"
  applicant = @{
    full_name = "Zhang Wei"
    birth_date = "2001-03-15"
    nationality = "China"
    arrival_date = "2026-06-01"
    self_declared_purpose = "study"
    requested_financial_tasks = @("limited_account", "housing_deposit", "tuition")
  }
} | ConvertTo-Json -Depth 12

$case = Invoke-RestMethod `
  -Method Post `
  "$Base/cases" `
  -ContentType "application/json" `
  -Body $body

$caseId = $case.case_id
```

### 5.2 구조화 문서 추가

```powershell
$body = @{
  document = @{
    document_id = "passport-1"
    document_type = "passport"
    fields = @(
      @{
        document_id = "passport-1"
        document_type = "passport"
        field_name = "full_name"
        value = "ZHANG WEI"
        confidence = 0.95
        evidence_ref = "passport-1:full_name"
      },
      @{
        document_id = "passport-1"
        document_type = "passport"
        field_name = "birth_date"
        value = "2001-03-15"
        confidence = 0.95
        evidence_ref = "passport-1:birth_date"
      }
    )
  }
} | ConvertTo-Json -Depth 12

Invoke-RestMethod `
  -Method Post `
  "$Base/cases/$caseId/documents" `
  -ContentType "application/json" `
  -Body $body
```

## 6. Optional: 파일 업로드 API

실제 파일 업로드는 `multipart/form-data`를 사용한다.

단일 파일:

```powershell
curl.exe -X POST "$Base/cases/$caseId/document-files" `
  -F "document_type=passport" `
  -F "file=@C:\path\to\passport.pdf;type=application/pdf"
```

여러 파일:

```powershell
curl.exe -X POST "$Base/cases/$caseId/document-files/batch" `
  -F "document_types=passport" `
  -F "files=@C:\path\to\passport.pdf;type=application/pdf" `
  -F "document_types=visa" `
  -F "files=@C:\path\to\visa.pdf;type=application/pdf"
```

주의:

```text
document_types 개수와 files 개수가 다르면 422로 막힌다.
batch 안에서 같은 document_type이 중복되면 오류가 난다.
LlamaParse 실패 시 case state와 documents는 저장되지 않는다.
```

## 7. 프론트엔드 연결 시 화면 매핑

| 화면 | 주 API | 표시할 핵심 값 |
|---|---|---|
| Case 생성 | `POST /cases` 또는 `POST /demo/cases/{playbook_id}` | `case_id`, `playbook_id`, `next_node` |
| Case 상세 | `GET /cases/{case_id}` | `state`, `run_status`, `current_node`, `next_node` |
| 문서 업로드 | `POST /cases/{case_id}/document-files`, `POST /cases/{case_id}/document-files/batch` | `document_id`, `document_type`, `parsed_document` |
| Workflow 실행 | `POST /cases/{case_id}/run` | `run_status`, `gate` |
| 담당자 검토 | `GET /cases/{case_id}/gates` | `gate_type`, `summary`, `source_packet_id` |
| 온보딩 검토 패킷 | `GET /cases/{case_id}` | `state.review_packet`, `state.review_packet.policy_assessment` |
| 거래 예외 패킷 | `GET /cases/{case_id}` | `state.exception_review_packets[-1].policy_assessment` |
| 제한계좌 | `POST /banking/cases/{case_id}/limited-account`, `GET /banking/accounts/{account_id}` | `balance`, `daily_transfer_limit` |
| 송금 | `POST /banking/accounts/{account_id}/transfers` | `status`, `agent_result_json`, `gate`, `policy_assessment` |
| 거래 내역 | `GET /banking/accounts/{account_id}/transactions` | `status`, `agent_review_status`, `balance_after` |
| 감사 로그 | `GET /cases/{case_id}/audit-events` | `event_type`, `actor_type`, `message` |

## 8. 데모 체크리스트

최종 데모 전에 다음을 확인한다.

```text
[ ] policy_corpus ingest 완료
[ ] /docs 또는 OpenAPI에서 endpoint 노출 확인
[ ] /demo/cases/student 생성 성공
[ ] /cases/{case_id}/run이 onboarding_officer_decision에서 멈춤
[ ] 온보딩 승인 후 transaction_exception_review gate 생성
[ ] 거래 예외 packet에 policy_assessment 포함
[ ] ARC 전환 승인 후 COMPLETED
[ ] 제한계좌 발급 성공
[ ] 입금 후 balance 증가
[ ] 정상 송금은 SUCCESS
[ ] 위험 송금은 PENDING_REVIEW + balance 유지
[ ] 위험 송금 응답에 policy_assessment 포함
[ ] 위험 송금 승인 시 SUCCESS + balance 차감
[ ] 위험 송금 거절 시 FAILED + balance 유지
```

## 9. 현재 제약

```text
실제 은행 API는 없다. Mock Banking ledger만 사용한다.
인증/권한은 없다. 프론트에서는 담당자/고객 화면을 임시로 분리해야 한다.
Policy corpus admin API는 없다. ingest/search는 CLI로 수행한다.
LlamaParse는 동기 처리다. background job/progress polling은 없다.
파일 다운로드/삭제/미리보기 API는 없다.
중복 decision, 중복 송금 요청에 대한 운영 수준 idempotency는 추가 보강이 필요하다.
```

## 10. 빠른 성공 기준

API demo가 제대로 준비된 상태는 다음 한 줄로 확인할 수 있다.

```text
학생 demo case가 세 개의 Human Gate를 거쳐 COMPLETED가 되고,
위험 보증금 송금이 PENDING_REVIEW로 보류되며,
해당 송금의 agent_result_json과 ExceptionReviewPacket에 policy_assessment가 포함된다.
```
