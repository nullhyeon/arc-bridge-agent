# Policy Corpus 조사 결과

## 1. 조사 목적

Arc Bridge Agent의 Policy RAG v1 구현 전에 사용할 규정 corpus를 확정하기 위해 공개 자료를 조사했다. 이번 작업은 RAG backend 구현이 아니라 `policy_corpus/`에 ingest 가능한 markdown 문서를 준비하는 것이다.

Policy RAG의 위치는 다음과 같이 유지한다.

```text
RAG는 금융 판단자가 아니라 Policy Evidence Retrieval Layer이다.
Rule finding과 Playbook 맥락에 맞는 정책 근거를 검색해 담당자 검토 패킷에 붙인다.
승인, 거절, 차단, 예외 허용은 Human Gate에서 담당자가 결정한다.
```

## 2. 채택한 공개 자료

| 출처 | URL | 접근일 | 채택 영역 | 연결 playbook/rule/finding |
|---|---|---:|---|---|
| 금융위원회: 한도제한계좌 거래한도 개선 보도자료 | https://www.fsc.go.kr/po010104/82205?curPage=66&srchBeginDt=&srchCtgry=&srchEndDt=&srchKey=&srchText= | 2026-06-05 | 한도제한계좌의 목적, 객관적 증빙 부족, 금융거래 목적 확인 | `student`, `foreign_worker` / `required_evidence_present` / `MISSING_REQUIRED_EVIDENCE` |
| 금융위원회: 통신사기피해환급법 시행령 개정 보도자료 | https://www.fsc.go.kr/edu/news/83078?curPage=9&srchCtgry=&srchKey=&srchText= | 2026-06-05 | 계좌개설 및 한도 해제 시 금융거래 목적 확인, 증빙 제출, 한도제한계좌 | `student`, `foreign_worker` / `purpose_allowed` / `PURPOSE_NOT_ALLOWED` |
| 하나은행: 금융거래의 목적 확인 안내 | https://image.kebhana.com/cont/customer/customer07/customer0701/customer070101/__icsFiles/afieldfile/2024/08/29/240827-0283_1.pdf | 2026-06-05 | 금융거래 목적별 대표 증빙서류, 해외사용 목적의 입학허가서/비자 예시 | `student`, `foreign_worker` / `admission_evidence_present`, `employment_evidence_present` |
| 하나은행: 금융거래 한도계좌 개설 안내 | https://image.kebhana.com/cont/customer/customer07/customer0701/customer070101/__icsFiles/afieldfile/2024/08/29/240827-0284.pdf | 2026-06-05 | 객관적 증빙서류 부족 시 한도계좌, 거래한도 안내 | `student`, `foreign_worker` / `amount_within_limit` / `LIMIT_EXCEEDED` |
| KB국민은행: 고객확인제도(CDD/EDD) | https://obank.kbstar.com/quics?page=C029250 | 2026-06-05 | 거래목적 확인, 거래당사자/관련자, 의심 정보 재확인 | `student`, `foreign_worker` / `purpose_allowed`, `payee_match` |
| 국가법령정보센터: 금융실명거래 및 비밀보장에 관한 법률 시행령 | https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=227339&viewCls=lsRvsDocInfoR | 2026-06-05 | 외국인 실명확인증표 후보 | `student`, `foreign_worker` / `name_consistency`, `birth_date_consistency` |
| 국가법령정보센터: 특정 금융거래정보의 보고 및 이용 등에 관한 법률 시행령 | https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=281385&viewCls=lsRvsDocInfoR | 2026-06-05 | 고객확인 사항이 의심스러운 경우 신뢰 가능한 자료로 재확인하는 방향 | `student`, `foreign_worker` / `name_consistency`, `document_not_expired` |
| 찾기쉬운 생활법령정보: 외국인유학생 외국인등록 | https://www.easylaw.go.kr/CSP/CnpClsMain.laf?ccfNo=2&cciNo=3&cnpClsNo=1&csmSeq=2853&popMenu=ov | 2026-06-05 | 90일 초과 체류 시 외국인등록, 성명/생년월일/국적/여권 정보 | `student` / `residence_evidence_present`, `visa_type_allowed` |
| Study in Korea: Student Visa and Stay Status | https://was1.studyinkorea.go.kr/ko/plan/visaAndStay.do | 2026-06-05 | D-2/D-4, 표준입학허가서 등 유학생 비자 제출서류 | `student` / `admission_evidence_present`, `visa_type_allowed` |
| EPS 고용24: 일반외국인 고용/취업절차 | https://www.eps.go.kr/eo/EmployJobProc.eo?tabGb=01 | 2026-06-05 | 고용허가, 표준근로계약서 체결 흐름 | `foreign_worker` / `employment_evidence_present` |
| EPS 고용24: 특례외국인 고용/취업절차 | https://www.eps.go.kr/eo/EmployJobProc.eo?tabGb=03 | 2026-06-05 | 표준근로계약서, 외국인등록증, 여권 사본 등 고용 절차 자료 | `foreign_worker` / `employment_evidence_present`, `salary_payer_match` |
| 한국은행: 외환거래별 신고 | https://www.bok.or.kr/portal/main/contents.do?menuNo=200404 | 2026-06-05 | 대외지급, 제3자 지급, 신고/확인 필요성 등 해외송금 맥락 | `foreign_worker`, `student` / `remittance_purpose_present` |
| 국가법령정보센터: 외국환거래규정 | https://www.law.go.kr/LSW/admRulLsInfoP.do?admRulSeq=2100000225830 | 2026-06-05 | 지급 사유와 금액을 입증하는 서류 개념 | `foreign_worker`, `student` / `MISSING_REMITTANCE_PURPOSE` |

## 3. 제외한 자료와 사유

| 자료 유형 | 제외 사유 |
|---|---|
| 개인 블로그의 한도제한계좌 해제 방법 | 실제 사용자 경험 중심이고 출처 검증이 어려워 corpus 근거로 사용하지 않음 |
| 카페/커뮤니티 글 | 공식 정책 또는 은행 안내가 아니므로 제외 |
| 특정 증권사/비은행의 세부 약관 중 본 프로젝트와 직접 관련이 약한 자료 | 은행 제한계좌/외국인 온보딩 데모와 직접 연결성이 낮음 |
| 대학별 입학요강 PDF | 특정 학교의 입학 절차일 뿐 공통 금융 온보딩 기준으로 쓰기 어려움 |
| 실제 은행 내부 규정 추정 자료 | 접근 권한이 없고 실제 내부 기준처럼 표현하면 안 되므로 제외 |

## 4. 공개 자료만으로 충분한 영역

- 계좌 개설 및 한도 해제 시 금융거래 목적 확인이 필요하다는 공개 근거
- 금융거래 목적 증빙이 부족하면 한도제한계좌가 될 수 있다는 공개 근거
- 급여, 아르바이트, 해외사용 등 목적별 대표 증빙서류 예시
- 고객확인제도에서 거래목적과 거래당사자 정보를 확인하는 일반 원칙
- 외국인 실명확인증표와 외국인등록/체류 정보의 기본 항목
- 유학생 D-2/D-4, 표준입학허가서 등 공개 비자 서류 항목
- 외국인근로자 고용허가/표준근로계약서 흐름
- 해외송금에서 지급 사유와 증빙서류 확인이 중요하다는 외환거래 맥락

## 5. Mock policy가 필요한 이유

공개 자료는 제도와 대표 증빙을 설명하지만, 제출 데모에서 필요한 다음 판단 보조 기준까지는 제공하지 않는다.

- `ZHANG WEI`와 `WEI ZHANG` 같은 이름 순서 차이를 담당자 패킷에서 어떻게 설명할지
- 학교명, 회사명, 수취인명이 약칭 또는 영문명으로 다를 때 어떤 checkpoint를 세울지
- 유학생 등록금/기숙사비/보증금 송금에서 수취인과 증빙을 어떻게 연결할지
- 외국인 근로자의 고용주와 급여 지급자가 다를 때 어떤 추가 자료를 요청할지
- 8주 정착금융 모드에서 보증금, 급여, 해외송금 예외를 어떤 route로 넘길지
- Rule finding을 policy-grounded officer summary로 변환할 때 어떤 금지 표현과 한계를 둘지

따라서 `student_onboarding_policy.md`, `foreign_worker_onboarding_policy.md`, `document_mismatch_review_policy.md`, `settlement_transaction_review_policy.md`는 제출용 mock internal policy로 작성했다.

## 6. 최종 corpus 파일 목록

| 파일 | source_type | ingest 목적 |
|---|---|---|
| `policy_corpus/limited_account_opening_policy.md` | web | 금융거래 목적 확인과 한도제한계좌 근거 검색 |
| `policy_corpus/foreign_customer_identity_policy.md` | web | 외국인 실명확인, 고객확인, 외국인등록 근거 검색 |
| `policy_corpus/student_onboarding_policy.md` | mock | 학생 playbook의 입학/등록금/거주 증빙 검토 |
| `policy_corpus/foreign_worker_onboarding_policy.md` | mock | 근로자 playbook의 고용/급여/거주 증빙 검토 |
| `policy_corpus/document_mismatch_review_policy.md` | mock | 문서 간 불일치 설명과 담당자 확인 기준 |
| `policy_corpus/settlement_transaction_review_policy.md` | mock | 8주 정착금융 거래 예외 검토 기준 |

## 7. 향후 RAG 구현 시 ingest 대상

RAG v1에서는 위 6개 markdown 파일을 section heading 단위로 chunking한다. 각 chunk metadata에는 `policy_id`, `section`, `source_type`, `source_url` 또는 `source_note`, `related_playbooks`, `related_rules`, `related_findings`를 보존한다.

우선 retrieval query는 다음 입력을 조합한다.

- `playbook_id`
- `route_key`
- `rule_id`
- `finding_type`
- `affected_documents`
- `affected_fields`
- `transaction_purpose`
- `recommended_action`

검색 결과는 `PolicyGroundedAssessment`에 들어가며, `ReviewPacket.policy_assessment`로 담당자 검토 화면 또는 API 응답에 포함한다. RAG 결과가 없거나 약할 경우 workflow는 계속 진행하되, assessment의 limitations에 “정책 근거 부족”을 남긴다.
