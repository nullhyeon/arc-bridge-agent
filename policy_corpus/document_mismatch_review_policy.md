---
policy_id: document_mismatch_review_policy
title: "문서 불일치 검토 제출용 mock internal policy"
source_type: mock
source_note: "이 문서는 제출용 mock internal policy이며, 고객확인/실명확인 공개 자료를 참고해 데모용 업무 기준으로 작성했다."
reference_sources:
  - "https://obank.kbstar.com/quics?page=C029250"
  - "https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=281385&viewCls=lsRvsDocInfoR"
  - "https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=227339&viewCls=lsRvsDocInfoR"
version: "2026-06-05"
effective_date: "2026-06-05"
related_playbooks:
  - student
  - foreign_worker
related_rules:
  - name_consistency
  - birth_date_consistency
  - visa_type_allowed
  - payee_match
  - document_not_expired
related_findings:
  - NAME_MISMATCH
  - BIRTH_DATE_MISMATCH
  - VISA_TYPE_MISMATCH
  - PAYEE_MISMATCH
  - DOCUMENT_EXPIRED
---

# 문서 불일치 검토 제출용 mock internal policy

이 문서는 제출용 mock internal policy이다. 실제 은행 내부 규정이 아니며, 공개 자료를 참고한 데모용 업무 기준이다.

## Section MM-001: 이름 순서 차이

외국인 문서에서는 성과 이름의 순서가 문서별로 다르게 표시될 수 있다. 예를 들어 여권에는 `ZHANG WEI`, 입학허가서에는 `WEI ZHANG`으로 표시될 수 있다. 이 경우 LLM은 이름 순서 차이 가능성을 설명할 수 있지만 동일인 여부를 확정하지 않는다.

RAG search tags: 이름 순서 차이, 영문명 순서, name order, passport name, admission letter name

연결 rule/finding:
- `name_consistency`
- `NAME_MISMATCH`

담당자 체크포인트:
- 생년월일, 국적, 여권번호, 학교/고용기관 식별자 등 보조 식별자를 확인한다.
- 보조 식별자가 충분하지 않으면 추가 자료 또는 담당자 확인이 필요하다.
- 고객 안내는 “성/이름 순서 차이 여부 확인이 필요하다”로 제한한다.

## Section MM-002: 로마자 표기와 띄어쓰기 차이

로마자 표기 차이, 하이픈 유무, 띄어쓰기 차이, middle name 누락은 의미상 같은 이름일 가능성을 만들 수 있다. 그러나 문서 간 핵심 식별자가 함께 맞지 않으면 자동 통과하지 않는다.

RAG search tags: 로마자 표기, hyphen, middle name, spacing difference, transliteration, 영문명 불일치

연결 rule/finding:
- `name_consistency`
- `NAME_MISMATCH`

담당자 체크포인트:
- 표기 차이가 단순 formatting인지, 다른 이름으로 볼 여지가 있는지 구분한다.
- 동일 기관에서 발급한 정정 문서 또는 보완 설명이 있으면 검토 근거로 첨부한다.
- LLM은 “동일 인물일 가능성”과 “담당자 확인 필요”를 함께 표시한다.

## Section MM-003: 생년월일과 국적 불일치

생년월일 또는 국적 불일치는 이름 순서 차이보다 더 높은 심각도로 취급한다. 오타 가능성이 있어도 신원 확인의 핵심 필드이므로 담당자 검토 또는 보완 요청 대상이다.

RAG search tags: 생년월일 불일치, 국적 불일치, date of birth mismatch, nationality mismatch, 신원확인

연결 rule/finding:
- `birth_date_consistency`
- `BIRTH_DATE_MISMATCH`

담당자 체크포인트:
- 원본 문서 이미지 또는 발급기관 문서의 해당 필드를 확인한다.
- parser confidence가 낮으면 재파싱 또는 원본 확인 요청을 표시한다.
- 생년월일 불일치는 자동 통과 또는 제한계좌 즉시 발급 사유로 쓰지 않는다.

## Section MM-004: 학교명/회사명 표기 차이

학교명, 회사명, 사업장명은 약칭, 영문명, 법인명, 캠퍼스명 등으로 다르게 표시될 수 있다. 다만 등록금/급여/보증금 거래에서는 기관명 차이가 수취인 불일치로 이어질 수 있으므로 담당자 확인이 필요하다.

RAG search tags: 학교명 불일치, 회사명 불일치, 법인명, 약칭, campus, employer name, payee mismatch

연결 rule/finding:
- `payee_match`
- `employment_evidence_present`
- `admission_evidence_present`
- `PAYEE_MISMATCH`
- `EMPLOYMENT_EVIDENCE_MISSING`
- `ADMISSION_EVIDENCE_MISSING`

담당자 체크포인트:
- 학교/회사 공식명과 수취인명이 관계 있는지 문서상 설명되는지 확인한다.
- 약칭 또는 영문명 차이는 발급 문서의 letterhead, 사업자등록정보, 학교 계좌 안내와 함께 본다.
- 설명이 부족하면 수취인 확인 또는 추가 증빙 요청을 생성한다.

## Section MM-005: 문서 만료 및 발급일 문제

여권, 비자, ARC, 입학 또는 고용 관련 문서의 만료일 또는 발급일이 현재 업무 시점과 맞지 않으면 보완 요청 또는 담당자 확인이 필요하다. 오래된 자료만으로 현재 거래 목적을 확정하지 않는다.

RAG search tags: 문서 만료, 발급일, visa expiry, passport expiry, expired document, old document

연결 rule/finding:
- `document_not_expired`
- `DOCUMENT_EXPIRED`

담당자 체크포인트:
- 만료 문서는 유효한 대체 문서 요청 후보로 표시한다.
- 발급일이 오래된 문서는 현재 재학/재직/거주 상태를 확인할 수 있는 추가 자료를 요청한다.
- LLM은 “현재 상태 확인이 필요하다”로 안내하고 진위 판단을 확정하지 않는다.
