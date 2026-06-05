---
policy_id: limited_account_opening_policy
title: "한도제한계좌 및 금융거래 목적 확인 공개 자료 요약"
source_type: web
source_url:
  - "https://www.fsc.go.kr/po010104/82205?curPage=66&srchBeginDt=&srchCtgry=&srchEndDt=&srchKey=&srchText="
  - "https://www.fsc.go.kr/edu/news/83078?curPage=9&srchCtgry=&srchKey=&srchText="
  - "https://image.kebhana.com/cont/customer/customer07/customer0701/customer070101/__icsFiles/afieldfile/2024/08/29/240827-0283_1.pdf"
  - "https://image.kebhana.com/cont/customer/customer07/customer0701/customer070101/__icsFiles/afieldfile/2024/08/29/240827-0284.pdf"
version: "2026-06-05"
accessed_at: "2026-06-05"
related_playbooks:
  - student
  - foreign_worker
related_rules:
  - required_documents_present
  - required_evidence_present
  - amount_within_limit
  - purpose_allowed
related_findings:
  - MISSING_REQUIRED_DOCUMENT
  - MISSING_REQUIRED_EVIDENCE
  - LIMIT_EXCEEDED
  - PURPOSE_NOT_ALLOWED
---

# 한도제한계좌 및 금융거래 목적 확인 공개 자료 요약

## Section LA-001: 금융거래 목적 확인의 기본 위치

공개 자료 기준으로 계좌 개설, 한도제한계좌 한도 해제, 거래중지계좌 부활 등에서는 금융회사가 고객의 금융거래 목적을 확인할 수 있다. 목적 확인은 대포통장과 보이스피싱 피해 예방을 위한 절차로 설명된다.

RAG search tags: 금융거래 목적 확인, 계좌 개설, 한도 해제, 거래중지계좌 부활, 보이스피싱 예방, 대포통장 방지

연결 rule/finding:
- `required_documents_present`
- `required_evidence_present`
- `MISSING_REQUIRED_DOCUMENT`
- `MISSING_REQUIRED_EVIDENCE`

담당자 체크포인트:
- 고객이 선택한 playbook의 목적과 제출 증빙의 목적이 같은지 확인한다.
- 목적 증빙이 없거나 불충분하면 자동 승인 표현을 만들지 않고 보완 요청 또는 담당자 검토로 보낸다.
- RAG는 목적 확인 근거를 제시할 뿐, 계좌 개설 승인 여부를 결정하지 않는다.

## Section LA-002: 객관적 증빙 부족과 한도제한계좌

금융위원회 공개 자료는 한도제한계좌를 금융거래 목적 확인에 필요한 객관적 증빙을 제출하기 어려운 고객도 입출금 통장을 개설할 수 있도록 만든 제도로 설명한다. 은행 안내 자료도 목적 증빙이 없거나 부족한 경우 금융거래한도계좌로 개설될 수 있음을 안내한다.

RAG search tags: 객관적 증빙 부족, 한도제한계좌, 금융거래한도계좌, 제한계좌, 보완 요청

연결 rule/finding:
- `required_documents_present`
- `required_evidence_present`
- `MISSING_REQUIRED_DOCUMENT`
- `MISSING_REQUIRED_EVIDENCE`

담당자 체크포인트:
- 증빙이 부족한 상태에서 일반계좌 개설 가능처럼 표현하지 않는다.
- 제한계좌 발급 가능성은 담당자 검토 패킷의 후보 조치로만 제시한다.
- 고객 안내 문구는 “제출된 자료만으로 목적 확인이 충분하지 않다”는 식으로 제한한다.

## Section LA-003: 대표 증빙서류 예시

공개 은행 안내는 목적별 대표 증빙서류 예시를 제시한다. 예시는 급여 수령의 경우 재직증명서나 근로소득 관련 서류, 아르바이트비 수령의 경우 고용주 사업자등록증과 근로계약서, 해외사용의 경우 입학허가서와 유학/장기체류 비자 등으로 요약할 수 있다.

RAG search tags: 금융거래 목적 증빙서류, 급여수령, 아르바이트비, 해외사용, 입학허가서, 비자, 근로계약서

연결 rule/finding:
- `employment_evidence_present`
- `admission_evidence_present`
- `visa_type_allowed`
- `EMPLOYMENT_EVIDENCE_MISSING`
- `ADMISSION_EVIDENCE_MISSING`
- `VISA_TYPE_MISMATCH`

담당자 체크포인트:
- 제출 증빙이 대표 예시에 없더라도 목적 확인에 충분한 다른 객관 자료인지 검토할 수 있다.
- 대표 증빙은 자동 승인 조건이 아니라 검토에 사용할 수 있는 근거 후보이다.
- 유학생/근로자 playbook은 목적 증빙을 playbook별 필수 서류와 함께 본다.

## Section LA-004: 추가 자료 요청과 거절/해지 표현 제한

공개 안내는 은행이 필요 시 추가 증빙자료를 요청할 수 있고, 정보 제공 거부나 전기통신금융사기 관련 목적이 확인되는 경우에는 계좌 개설 거절 또는 기존 계좌 해지 가능성이 있음을 설명한다. Agent는 이러한 최종 판단을 직접 하지 않고 Human Gate 검토가 필요하다는 방식으로만 표현한다.

RAG search tags: 추가 증빙 요청, 정보 제공 거부, 계좌 개설 거절, 기존 계좌 해지, 담당자 검토, Human Gate

연결 rule/finding:
- `purpose_allowed`
- `required_evidence_present`
- `PURPOSE_NOT_ALLOWED`
- `MISSING_REQUIRED_EVIDENCE`

담당자 체크포인트:
- “거절됨”, “해지됨”, “사기 목적임” 같은 확정 표현을 생성하지 않는다.
- 담당자 패킷에는 확인이 필요한 이유, 부족한 자료, 관련 공개 근거만 정리한다.
- 고객에게는 추가 제출 가능한 자료 목록과 제출 목적을 설명한다.

## Section LA-005: 한도 및 거래 제한 설명

공개 자료에 따르면 한도제한계좌는 거래 채널별 1일 한도가 제한될 수 있다. 금융위원회와 은행 안내 자료는 창구, ATM, 전자금융 거래 한도가 각각 다를 수 있음을 설명한다. 데모에서는 실제 은행 한도를 확정값으로 판단하지 않고 mock banking sandbox의 제한 기준과 분리한다.

RAG search tags: 1일 거래한도, ATM 한도, 전자금융 한도, 창구 한도, 제한계좌 거래한도

연결 rule/finding:
- `amount_within_limit`
- `LIMIT_EXCEEDED`

담당자 체크포인트:
- 공개 자료의 한도는 제도 설명 근거로 사용한다.
- 실제 거래 가능 여부와 금액 제한은 mock banking sandbox의 fixture 및 담당자 결정과 분리한다.
- 한도 초과 finding은 자동 차단 사유가 아니라 검토 route 근거로 전달한다.
