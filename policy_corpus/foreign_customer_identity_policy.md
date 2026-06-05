---
policy_id: foreign_customer_identity_policy
title: "외국인 고객 실명확인 및 고객확인 공개 자료 요약"
source_type: web
source_url:
  - "https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=227339&viewCls=lsRvsDocInfoR"
  - "https://obank.kbstar.com/quics?page=C029250"
  - "https://www.easylaw.go.kr/CSP/CnpClsMain.laf?ccfNo=2&cciNo=3&cnpClsNo=1&csmSeq=2853&popMenu=ov"
  - "https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=281385&viewCls=lsRvsDocInfoR"
version: "2026-06-05"
accessed_at: "2026-06-05"
related_playbooks:
  - student
  - foreign_worker
related_rules:
  - name_consistency
  - birth_date_consistency
  - visa_type_allowed
  - document_not_expired
  - residence_evidence_present
related_findings:
  - NAME_MISMATCH
  - BIRTH_DATE_MISMATCH
  - VISA_TYPE_MISMATCH
  - DOCUMENT_EXPIRED
  - RESIDENCE_PROOF_MISSING
---

# 외국인 고객 실명확인 및 고객확인 공개 자료 요약

## Section FI-001: 외국인 실명확인증표

금융실명거래 관련 공개 법령 자료는 외국인의 실지명의 확인에 외국인등록증, 여권 또는 신분증이 사용될 수 있음을 제시한다. Arc Bridge Agent에서는 여권, 비자, 외국인등록증(ARC) 또는 국내거소신고증을 신원 확인 후보 문서로 취급하되, 진위나 동일인 여부는 자동 확정하지 않는다.

RAG search tags: 외국인 실명확인, 외국인등록증, 여권, 신분증, 실지명의, 국내거소신고증

연결 rule/finding:
- `name_consistency`
- `birth_date_consistency`
- `document_not_expired`
- `NAME_MISMATCH`
- `BIRTH_DATE_MISMATCH`
- `DOCUMENT_EXPIRED`

담당자 체크포인트:
- 여권명, 비자명, ARC명 사이의 표기 차이를 확인한다.
- 생년월일과 국적이 문서 간 일관되는지 확인한다.
- 문서 만료 또는 훼손 가능성은 보완 요청 또는 담당자 검토로 보낸다.

## Section FI-002: 고객확인(CDD/EDD)과 거래목적

은행 공식 고객확인제도 안내는 금융거래 및 서비스가 불법행위에 이용되지 않도록 고객의 거래목적 등을 확인하는 절차를 설명한다. 고객확인의 대상은 직접 거래당사자뿐 아니라 특정 거래에 관련된 당사자까지 포함될 수 있다.

RAG search tags: 고객확인제도, CDD, EDD, 거래목적, 실제소유자, 거래당사자, 자금세탁방지

연결 rule/finding:
- `purpose_allowed`
- `required_evidence_present`
- `payee_match`
- `PURPOSE_NOT_ALLOWED`
- `PAYEE_MISMATCH`
- `MISSING_REQUIRED_EVIDENCE`

담당자 체크포인트:
- 고객이 말한 목적과 제출 증빙의 목적이 맞는지 확인한다.
- 거래 상대방이 문서상 당사자 또는 관련자로 설명 가능한지 확인한다.
- 의심스러운 정보는 신뢰 가능한 문서나 추가 자료로 재확인해야 한다.

## Section FI-003: 외국인등록과 체류 정보

찾기쉬운 생활법령정보는 90일을 초과해 대한민국에 체류하려는 외국인유학생이 외국인등록을 해야 하며, 등록사항에 성명, 성별, 생년월일, 국적, 여권 정보 등이 포함된다고 설명한다. 이 정보는 Pre-ARC 단계에서 여권/비자 중심으로 검토하고, ARC 제출 이후에는 ARC 전환 검토에 연결한다.

RAG search tags: 외국인등록, 90일 초과 체류, 체류지, 여권 번호, 외국인등록증, ARC 전환

연결 rule/finding:
- `residence_evidence_present`
- `visa_type_allowed`
- `name_consistency`
- `RESIDENCE_PROOF_MISSING`
- `VISA_TYPE_MISMATCH`
- `NAME_MISMATCH`

담당자 체크포인트:
- Pre-ARC 단계에서는 ARC가 아직 없을 수 있으므로 여권/비자/입학 또는 고용 증빙을 함께 본다.
- ARC 제출 이후 기존 onboarding 정보와 ARC 정보가 일치하는지 확인한다.
- 체류지 변경 또는 거주지 정보 부족은 거주증빙 보완 요청으로 연결한다.

## Section FI-004: 의심 정보의 재확인

특정 금융거래정보 관련 공개 시행령 자료는 고객확인 사항이 의심스러운 경우 신뢰할 만한 문서, 정보, 확인자료로 진위 여부를 확인해야 한다는 방향을 제시한다. Agent는 이를 근거로 문서 간 불일치가 있을 때 “동일인 가능성이 있으나 담당자 확인 필요”라고 표시한다.

RAG search tags: 고객확인 의심, 진위 확인, 신뢰할 만한 문서, 확인자료, 담당자 검토

연결 rule/finding:
- `name_consistency`
- `birth_date_consistency`
- `document_not_expired`
- `NAME_MISMATCH`
- `BIRTH_DATE_MISMATCH`
- `DOCUMENT_EXPIRED`

담당자 체크포인트:
- LLM의 이름 순서 설명은 참고 의견으로만 사용한다.
- 동일인 판단은 담당자 확인 대상이며 자동 통과 조건이 아니다.
- 확인자료 부족 시 고객에게 추가 문서 또는 설명을 요청한다.
