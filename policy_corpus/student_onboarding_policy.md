---
policy_id: student_onboarding_policy
title: "유학생 온보딩 제출용 mock internal policy"
source_type: mock
source_note: "이 문서는 제출용 mock internal policy이며, 공개 유학/비자/금융거래 목적 확인 자료를 참고해 데모용 업무 기준으로 작성했다."
reference_sources:
  - "https://was1.studyinkorea.go.kr/ko/plan/visaAndStay.do"
  - "https://www.easylaw.go.kr/CSP/CnpClsMain.laf?ccfNo=2&cciNo=1&cnpClsNo=1&csmSeq=508&menuType=cnpcls&popMenu=ov"
  - "https://image.kebhana.com/cont/customer/customer07/customer0701/customer070101/__icsFiles/afieldfile/2024/08/29/240827-0283_1.pdf"
version: "2026-06-05"
effective_date: "2026-06-05"
related_playbooks:
  - student
related_rules:
  - admission_evidence_present
  - residence_evidence_present
  - visa_type_allowed
  - name_consistency
  - required_evidence_present
related_findings:
  - ADMISSION_EVIDENCE_MISSING
  - RESIDENCE_PROOF_MISSING
  - VISA_TYPE_MISMATCH
  - NAME_MISMATCH
  - MISSING_REQUIRED_EVIDENCE
---

# 유학생 온보딩 제출용 mock internal policy

이 문서는 제출용 mock internal policy이다. 실제 은행 내부 규정이 아니며, 공개 자료를 참고한 데모용 업무 기준이다.

## Section ST-001: 유학생 playbook 기본 증빙

유학생 playbook에서 제한계좌 발급 전 검토할 기본 증빙은 여권, 비자 또는 체류자격 후보, 표준입학허가서 또는 입학 관련 문서, 등록금 또는 학비 납부 목적을 설명할 수 있는 자료, 국내 거주 예정지 자료이다.

RAG search tags: 유학생 계좌 개설, D-2, D-4, 표준입학허가서, 입학허가서, 등록금, 거주 예정지

연결 rule/finding:
- `admission_evidence_present`
- `residence_evidence_present`
- `visa_type_allowed`
- `ADMISSION_EVIDENCE_MISSING`
- `RESIDENCE_PROOF_MISSING`
- `VISA_TYPE_MISMATCH`

담당자 체크포인트:
- 입학허가서의 학생명, 학교명, 과정명, 입학 시점이 여권/비자 정보와 충돌하지 않는지 확인한다.
- 유학 목적과 관련 없는 비자 또는 체류 목적이면 manual review 후보로 표시한다.
- 거주 예정지 자료가 없으면 기숙사 확인서, 임대차계약서, 임시 거주 확인서 등 보완 요청 후보를 제시한다.

## Section ST-002: 입학허가서와 이름 표기

입학허가서의 영문명이 여권명과 완전히 같지 않을 수 있다. 성/이름 순서 차이, middle name 누락, 띄어쓰기 차이, 로마자 표기 차이는 동일인 가능성을 설명할 수 있으나 자동 통과 사유가 아니다.

RAG search tags: 입학허가서 이름 불일치, 여권 이름, 성 이름 순서, 영문명 표기, 동일인 가능성

연결 rule/finding:
- `name_consistency`
- `NAME_MISMATCH`

담당자 체크포인트:
- `ZHANG WEI`와 `WEI ZHANG`처럼 순서 차이로 보이는 경우에도 담당자 확인을 요구한다.
- 생년월일, 국적, 여권번호 등 다른 식별자가 함께 일치하는지 확인한다.
- LLM summary에는 “동일인 가능성이 있으나 담당자 확인 필요” 수준으로 제한한다.

## Section ST-003: 등록금 송금 또는 납부 목적

등록금 목적 거래는 학교명, 학생명, 납부 금액, 납부 기한, 수취인 또는 가상계좌 정보가 입학/등록 자료와 연결되어야 한다. 자료가 부족하면 등록금 납부 고지서, 학교 발급 invoice, 학교 계좌 정보, 학생번호가 포함된 자료를 보완 요청한다.

RAG search tags: 등록금 송금, tuition, 납부 고지서, 학교 계좌, 가상계좌, 학생번호, 수취인 확인

연결 rule/finding:
- `required_evidence_present`
- `payee_match`
- `amount_within_limit`
- `MISSING_REQUIRED_EVIDENCE`
- `PAYEE_MISMATCH`
- `LIMIT_EXCEEDED`

담당자 체크포인트:
- 수취인이 학교, 학교 지정 가상계좌, 또는 학교가 명시한 수납기관인지 확인한다.
- 고객 개인 계좌 또는 제3자 개인 명의로 등록금을 송금하려는 경우 담당자 검토로 보낸다.
- 금액이 고지서 범위와 크게 다르면 보완 설명 또는 담당자 확인이 필요하다.

## Section ST-004: 기숙사비와 거주증빙

기숙사비 또는 초기 거주비 목적은 기숙사 배정 확인서, 학교 안내문, 임대차계약서, 숙소 제공 확인서 등과 연결되어야 한다. 거주지 자료가 없으면 제한계좌 발급 검토와 별도로 거주증빙 보완 요청을 생성한다.

RAG search tags: 기숙사비, dormitory fee, 거주증빙 누락, 기숙사 확인서, 숙소 제공 확인서, 임대차계약서

연결 rule/finding:
- `residence_evidence_present`
- `required_evidence_present`
- `RESIDENCE_PROOF_MISSING`
- `MISSING_REQUIRED_EVIDENCE`

담당자 체크포인트:
- 기숙사/숙소 문서의 이름과 입학허가서의 이름이 연결되는지 확인한다.
- 임시 숙소인 경우 기간과 주소가 확인 가능한지 본다.
- 거주증빙이 없으면 고객에게 제출 가능한 대체 자료를 안내한다.

## Section ST-005: 학생 playbook의 Human Gate 기준

다음 상황은 학생 playbook에서 담당자 검토 패킷에 반드시 포함한다: 이름 순서 차이, 학교명 또는 수취인 불일치, 비자 목적 불일치, 등록금/기숙사비 증빙 누락, 거주증빙 누락, 고액 보증금 또는 등록금 한도 초과.

RAG search tags: 담당자 검토, 학생 playbook, Human Gate, 검토 패킷, 보완 요청, 수동 심사

연결 rule/finding:
- `name_consistency`
- `visa_type_allowed`
- `residence_evidence_present`
- `amount_within_limit`
- `NAME_MISMATCH`
- `VISA_TYPE_MISMATCH`
- `RESIDENCE_PROOF_MISSING`
- `LIMIT_EXCEEDED`

담당자 체크포인트:
- ReviewPacket에는 관련 문서, finding, policy section, 고객 보완 질문을 함께 담는다.
- Agent는 승인/거절을 쓰지 않고 “담당자 확인 필요” 또는 “추가 증빙 필요”로 표현한다.
- 모든 제한계좌 발급 판단은 Human Gate decision 이후에만 상태 변경한다.
