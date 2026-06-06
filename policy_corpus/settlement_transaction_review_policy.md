---
policy_id: settlement_transaction_review_policy
title: "8주 정착금융 거래 검토 제출용 mock internal policy"
source_type: mock
source_note: "이 문서는 제출용 mock internal policy이며, FIU 고객확인제도, 한국은행 외환 지급 안내, 은행 공식 금융거래목적 확인 안내를 참고해 데모용 거래 예외 검토 기준으로 작성했다."
reference_sources:
  - "https://www.kofiu.go.kr/kor/policy/amls05.do"
  - "https://www.bok.or.kr/portal/main/contents.do?menuNo=200404"
  - "https://spot.wooribank.com/pot/Dream?ARTICLE_ID=46497&BOARD_ID=B00445&bbsMode=view&withyou=CQCNT0009"
  - "https://m.wooribank.com/mw/mws?withyou=MWPRD0199"
  - "https://www.law.go.kr/LSW/admRulLsInfoP.do?admRulSeq=2100000225830"
  - "https://image.kebhana.com/cont/customer/customer07/customer0701/customer070101/__icsFiles/afieldfile/2024/08/29/240827-0283_1.pdf"
  - "https://www.fsc.go.kr/edu/news/83078?curPage=9&srchCtgry=&srchKey=&srchText="
version: "2026-06-05"
effective_date: "2026-06-05"
related_playbooks:
  - student
  - foreign_worker
related_rules:
  - amount_within_limit
  - required_evidence_present
  - payee_match
  - purpose_allowed
  - repeated_high_amount
  - remittance_purpose_present
  - salary_payer_match
  - transfer_pre_authorization
related_findings:
  - LIMIT_EXCEEDED
  - MISSING_REQUIRED_EVIDENCE
  - PAYEE_MISMATCH
  - PURPOSE_NOT_ALLOWED
  - HIGH_RISK_PATTERN
  - MISSING_REMITTANCE_PURPOSE
  - SALARY_PAYER_MISMATCH
  - PENDING_REVIEW
---

# 8주 정착금융 거래 검토 제출용 mock internal policy

이 문서는 제출용 mock internal policy이다. 실제 은행 내부 규정이 아니며, 공개 자료를 참고한 데모용 업무 기준이다.

## Section TX-001: 정착금융 거래 목적별 증빙 원칙

8주 정착금융 모드에서 거래는 등록금, 기숙사비/보증금, 급여 수령, 해외송금 등 목적별 mini policy와 연결한다. 각 거래는 금액, 수취인/지급인, 제출 증빙, playbook 목적과의 일치 여부를 함께 본다. FIU 고객확인제도 공개 안내는 금융회사 등이 고객의 신원뿐 아니라 거래 목적과 자금의 원천을 확인하는 맥락을 제공하며, 은행 공식 안내는 금융거래목적 확인 업무에서 목적별 증빙 예시를 제시한다.

RAG search tags: 8주 정착금융, 거래 목적, mini policy, 등록금, 보증금, 급여, 해외송금, transaction purpose, source of funds, CDD

연결 rule/finding:
- `required_evidence_present`
- `purpose_allowed`
- `amount_within_limit`
- `MISSING_REQUIRED_EVIDENCE`
- `PURPOSE_NOT_ALLOWED`
- `LIMIT_EXCEEDED`

담당자 체크포인트:
- 거래 이벤트가 어떤 `purpose_id`에 해당하는지 확인한다.
- 증빙이 없거나 목적이 불명확하면 거래 성공/차단을 확정하지 않고 route만 제안한다.
- 위험 거래는 `PENDING_REVIEW` 또는 담당자 검토 패킷으로 연결한다.
- policy 근거는 목적 확인과 증빙 필요성을 설명할 뿐, 송금 승인/거절 결정을 대체하지 않는다.

## Section TX-002: 보증금 송금 수취인/계약서 확인

보증금 송금은 임대차계약서, 임대인 또는 중개대상물 확인 자료, 수취인 계좌명의와 계약상 임대인/대리인의 관계를 확인해야 한다. 은행 안내 자료는 임대차계약서와 임대인 계좌번호 같은 자료가 특정 주거 관련 금융거래의 근거가 될 수 있음을 보여준다. 데모 기준에서는 수취인이 계약서상 임대인과 다르거나 계약서가 없으면 담당자 검토가 필요하다.

RAG search tags: 보증금 송금, housing deposit, lease contract, residence proof, 임대차계약서, 임대인, 수취인 불일치, recipient verification, payee mismatch, PAYEE_MISMATCH

연결 rule/finding:
- `payee_match`
- `required_evidence_present`
- `amount_within_limit`
- `PAYEE_MISMATCH`
- `MISSING_REQUIRED_EVIDENCE`
- `LIMIT_EXCEEDED`

담당자 체크포인트:
- 계약서상 임대인, 계좌 수취인, 금액, 주소, 계약 기간을 확인한다.
- 대리인 수취라면 위임 관계 또는 안내 문서가 있는지 확인한다.
- 계약서가 없으면 “임대차계약서 또는 수취인 관계 확인 자료 제출”을 보완 요청으로 제안한다.
- 한도 초과와 수취인 불일치가 함께 있으면 `PENDING_REVIEW` 상태로 두고 잔액 차감 전 담당자 검토를 요구한다.

## Section TX-003: 등록금 및 학교 납부 거래

등록금 거래는 학교 또는 학교 지정 수납기관과 연결되어야 한다. 수취인이 개인 명의이거나 고지서 금액과 거래 금액이 크게 다르면 담당자 검토가 필요하다.

RAG search tags: 등록금 거래, tuition payment, school invoice, admission letter, 학교 수납계좌, 가상계좌, 고지서, 수취인 확인, recipient verification

연결 rule/finding:
- `payee_match`
- `required_evidence_present`
- `amount_within_limit`
- `PAYEE_MISMATCH`
- `MISSING_REQUIRED_EVIDENCE`
- `LIMIT_EXCEEDED`

담당자 체크포인트:
- 학교명, 학생명, 학생번호, 고지 금액, 수취 계좌를 함께 본다.
- 수취인이 학교와 관계 있는 기관인지 문서상 확인한다.
- 금액이 고지서와 다르면 분납, 장학금, 환율 등 설명 자료를 요청한다.

## Section TX-004: 급여 입금 및 지급자 불일치

급여 입금은 근로계약서상 고용주 또는 관련 지급자가 입금한 거래인지 확인한다. 은행의 금융거래목적 증빙 예시는 급여 수령 목적에서 재직증명서, 근로소득원천징수영수증, 건강보험자격득실확인서 같은 자료가 사용될 수 있음을 보여준다. 지급자명이 고용주와 다르면 급여대행, 본사/지점, 회계대리 등 관계 설명 자료를 요구할 수 있다.

RAG search tags: 급여 입금, salary receipt, employer payroll, payroll agency, 급여 지급자, 고용주 불일치, payer mismatch, SALARY_PAYER_MISMATCH

연결 rule/finding:
- `salary_payer_match`
- `employment_evidence_present`
- `SALARY_PAYER_MISMATCH`
- `EMPLOYMENT_EVIDENCE_MISSING`

담당자 체크포인트:
- 입금자명과 근로계약서상 사업장 또는 고용주명이 일치하는지 확인한다.
- 지급 대행 구조가 설명되면 검토 근거로 첨부한다.
- 설명이 없으면 담당자 검토 및 보완 질문 생성 대상으로 둔다.
- 입금은 은행 ledger상 `SUCCESS`일 수 있으나 agent review status는 `REVIEW_REQUIRED`로 표시할 수 있다.

## Section TX-005: 해외송금 목적 누락

한국은행 외환 지급 안내는 해외 지급 또는 제3자 지급 등에서 거래 당사자, 지급 사유, 원인 거래, 신고 또는 확인 절차가 거래 유형별로 문제가 될 수 있음을 보여준다. 데모에서는 해외송금 목적이 누락되면 자동 거절하지 않고 목적 및 관련 증빙 보완을 요청한다.

RAG search tags: 해외송금, overseas remittance, remittance purpose, missing purpose evidence, 지급 사유, 증빙서류, 외국환거래, third party payment, MISSING_REMITTANCE_PURPOSE

연결 rule/finding:
- `remittance_purpose_present`
- `required_evidence_present`
- `purpose_allowed`
- `MISSING_REMITTANCE_PURPOSE`
- `MISSING_REQUIRED_EVIDENCE`
- `PURPOSE_NOT_ALLOWED`

담당자 체크포인트:
- 송금 목적, 수취인, 수취 국가, 금액, 원인 문서가 설명되는지 확인한다.
- 유학생은 학비/생활비/가족 지원 등 목적과 증빙을 분리해 확인한다.
- 근로자는 본국 송금 목적과 반복 고액 패턴을 함께 확인한다.
- 목적 설명이 없으면 승인/거절이 아니라 `user_supplement_required` 또는 담당자 검토 route 근거로만 사용한다.

## Section TX-006: 반복 고액 거래와 수동 심사

정착 초기에는 등록금, 보증금 등 큰 지출이 발생할 수 있으나 반복 고액 송금, 목적 불명 거래, 수취인 반복 변경은 수동 심사 후보이다. Agent는 위험 고객 확정이 아니라 담당자 확인이 필요한 패턴으로 표시한다.

RAG search tags: 반복 고액 송금, high risk pattern, 수동 심사, 목적 불명, 수취인 변경

연결 rule/finding:
- `repeated_high_amount`
- `purpose_allowed`
- `HIGH_RISK_PATTERN`
- `PURPOSE_NOT_ALLOWED`

담당자 체크포인트:
- 거래 목적별 예상 금액 범위와 실제 금액을 비교한다.
- 반복성, 수취인 변경, 증빙 부족을 함께 본다.
- customer-facing 문구에는 위험 확정 표현을 쓰지 않는다.

## Section TX-007: 송금 사전심사와 PENDING_REVIEW 보류

Mock Banking API 데모에서 송금은 실행 전 agent 사전심사를 거친다. 한도 초과, 수취인 불일치, 목적 증빙 누락, 반복 고액 패턴이 발견되면 해당 송금은 즉시 실패로 확정하지 않고 `PENDING_REVIEW`로 보류한다. 보류 상태에서는 잔액을 차감하지 않으며, 담당자 승인 후에만 `SUCCESS`로 전환하고 담당자 거절 시 `FAILED`로 기록한다.

RAG search tags: limited account pending review transfer exception, pre authorization, 송금 사전심사, PENDING_REVIEW, balance hold, officer review, transfer blocked before execution

연결 rule/finding:
- `transfer_pre_authorization`
- `amount_within_limit`
- `payee_match`
- `required_evidence_present`
- `LIMIT_EXCEEDED`
- `PAYEE_MISMATCH`
- `MISSING_REQUIRED_EVIDENCE`
- `PENDING_REVIEW`

담당자 체크포인트:
- 보류 사유가 한도, 수취인, 증빙, 목적 중 무엇인지 분리해 확인한다.
- 보류 송금은 고객에게 “담당자 검토가 필요하다”는 상태로 안내하고 승인/거절을 확정하지 않는다.
- 담당자 승인 시 실제 mock ledger에서 잔액 차감이 발생하는지 확인한다.
- 담당자 거절 시 잔액이 유지되고 거절 사유가 audit/gate decision에 남는지 확인한다.
