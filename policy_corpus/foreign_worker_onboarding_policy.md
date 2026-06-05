---
policy_id: foreign_worker_onboarding_policy
title: "외국인 근로자 온보딩 제출용 mock internal policy"
source_type: mock
source_note: "이 문서는 제출용 mock internal policy이며, EPS/생활법령/금융거래 목적 확인 공개 자료를 참고해 데모용 업무 기준으로 작성했다."
reference_sources:
  - "https://www.eps.go.kr/eo/EmployJobProc.eo?tabGb=01"
  - "https://www.eps.go.kr/eo/EmployJobProc.eo?tabGb=03"
  - "https://www.easylaw.go.kr/CSP/CnpClsMainBtr.laf?ccfNo=2&cciNo=1&cnpClsNo=1&csmSeq=2042"
  - "https://image.kebhana.com/cont/customer/customer07/customer0701/customer070101/__icsFiles/afieldfile/2024/08/29/240827-0283_1.pdf"
version: "2026-06-05"
effective_date: "2026-06-05"
related_playbooks:
  - foreign_worker
related_rules:
  - employment_evidence_present
  - salary_payer_match
  - visa_type_allowed
  - residence_evidence_present
  - name_consistency
related_findings:
  - EMPLOYMENT_EVIDENCE_MISSING
  - SALARY_PAYER_MISMATCH
  - VISA_TYPE_MISMATCH
  - RESIDENCE_PROOF_MISSING
  - NAME_MISMATCH
---

# 외국인 근로자 온보딩 제출용 mock internal policy

이 문서는 제출용 mock internal policy이다. 실제 은행 내부 규정이 아니며, 공개 자료를 참고한 데모용 업무 기준이다.

## Section FW-001: 외국인 근로자 playbook 기본 증빙

외국인 근로자 playbook의 기본 증빙은 여권, 비자 또는 체류자격 후보, 고용허가 또는 고용관계 자료, 표준근로계약서 또는 근로계약서, 국내 거주지 자료이다. 급여 수령 목적은 고용주와 급여 지급자 연결성을 함께 확인한다.

RAG search tags: 외국인 근로자 계좌, E-9, H-2, 표준근로계약서, 고용허가서, 급여 계좌, 고용주

연결 rule/finding:
- `employment_evidence_present`
- `salary_payer_match`
- `visa_type_allowed`
- `EMPLOYMENT_EVIDENCE_MISSING`
- `SALARY_PAYER_MISMATCH`
- `VISA_TYPE_MISMATCH`

담당자 체크포인트:
- 근로계약서의 근로자명, 사업장명, 근무지, 임금 지급 조건을 확인한다.
- 고용주 또는 지급자가 문서상 설명 가능한 법인/사업자인지 확인한다.
- 고용 증빙이 없으면 급여 계좌 목적을 확정하지 않고 보완 요청한다.

## Section FW-002: 표준근로계약서와 급여 수령 목적

EPS 공개 자료는 외국인근로자 고용 절차에서 표준근로계약서와 여권/외국인등록증 등 문서가 사용될 수 있음을 보여준다. 데모 기준에서는 표준근로계약서 또는 이에 준하는 고용계약 자료가 급여 수령 목적의 핵심 근거가 된다.

RAG search tags: 표준근로계약서, 급여수령, 고용주, 임금 지급일, 사업장명, employment contract

연결 rule/finding:
- `employment_evidence_present`
- `salary_payer_match`
- `EMPLOYMENT_EVIDENCE_MISSING`
- `SALARY_PAYER_MISMATCH`

담당자 체크포인트:
- 급여 지급자가 계약서상 사용자와 같은지 확인한다.
- 지급자가 본사, 대행기관, 회계법인 등 다른 명의인 경우 그 관계를 설명할 자료가 있는지 확인한다.
- 관계 설명이 없으면 `SALARY_PAYER_MISMATCH`로 담당자 검토에 포함한다.

## Section FW-003: 비자 목적과 근로 목적 불일치

근로자 playbook은 근로 목적 체류자격 또는 고용관계가 확인되는 상태를 전제로 한다. 유학, 단기방문, 관광 등 근로 목적과 맞지 않는 체류자격이 제출되면 자동 거절하지 않고 manual review 후보로 분류한다.

RAG search tags: 비자 목적 불일치, 근로 비자, 체류자격, E-9, H-2, D-2, C-3, manual review

연결 rule/finding:
- `visa_type_allowed`
- `VISA_TYPE_MISMATCH`

담당자 체크포인트:
- 제출 문서의 체류자격이 근로 목적을 설명하는지 확인한다.
- 체류자격 외 활동 허가 등 보완 설명이 있는지 확인한다.
- LLM은 “근로 목적 확인이 필요하다”는 식으로 표현하고 불법 여부를 확정하지 않는다.

## Section FW-004: 거주지 및 연락 가능성

외국인 근로자 제한계좌 발급 전에는 국내 거주지 또는 예정 거주지 자료가 필요하다. 숙소 제공 확인서, 사업장 기숙사 확인서, 임대차계약서, 임시 거주 확인서 등이 후보 자료가 될 수 있다.

RAG search tags: 외국인 근로자 거주증빙, 숙소 제공 확인서, 사업장 기숙사, 임대차계약서, residence proof

연결 rule/finding:
- `residence_evidence_present`
- `RESIDENCE_PROOF_MISSING`

담당자 체크포인트:
- 거주지 자료의 성명, 주소, 기간, 제공자 정보가 확인되는지 본다.
- 사업장 제공 숙소는 고용주/사업장명과 연결되는지 확인한다.
- 거주증빙이 없으면 제한계좌 발급 판단 전 보완 요청 후보로 표시한다.

## Section FW-005: 근로자 playbook의 Human Gate 기준

다음 상황은 담당자 검토 패킷에 포함한다: 고용계약서 누락, 급여 지급자와 고용주 불일치, 비자 목적 불일치, 근무지/거주지 정보 부족, 이름 표기 차이, 반복 고액 송금 또는 목적 불명 해외송금.

RAG search tags: 담당자 검토, 외국인 근로자 playbook, 급여 지급자 불일치, 고용계약 누락, 해외송금 목적 누락

연결 rule/finding:
- `employment_evidence_present`
- `salary_payer_match`
- `remittance_purpose_present`
- `repeated_high_amount`
- `EMPLOYMENT_EVIDENCE_MISSING`
- `SALARY_PAYER_MISMATCH`
- `MISSING_REMITTANCE_PURPOSE`
- `HIGH_RISK_PATTERN`

담당자 체크포인트:
- ReviewPacket은 고용주, 지급자, 계좌명의, 제출 문서 사이의 연결성을 요약한다.
- 급여 수령은 정상 거래 가능성을 설명할 수 있으나 자동 승인 조건이 아니다.
- 해외송금은 별도의 목적 증빙과 금액/수취인 검토가 필요하다.
