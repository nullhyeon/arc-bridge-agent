# Policy RAG Corpus

이 디렉터리는 Arc Bridge Agent의 Policy RAG v1 구현 전에 ingest할 규정 근거 corpus이다. RAG는 금융 판단자가 아니라 `Policy Evidence Retrieval Layer`로 동작하며, Rule Engine이 만든 finding과 playbook context에 맞는 공개/제출용 mock 정책 근거를 찾아 담당자 검토 패킷에 붙인다.

## 구성 원칙

- `source_type: web` 문서는 공개적으로 확인 가능한 정부, 법령, 은행 공식 안내를 요약한 문서이다.
- `source_type: mock` 문서는 공개 자료만으로 제출 데모에 필요한 세부 업무 기준을 구성하기 어려운 영역을 보완한다.
- mock 문서는 실제 은행 내부 규정이 아니며, 각 문서에 제출용 mock임을 명시한다.
- 공개 자료는 장문 복사하지 않고, RAG 검색용 업무 기준과 짧은 근거 후보로 재구성한다.
- 최종 승인, 거절, 차단, 예외 허용은 Human Gate에서 담당자가 결정한다.

## Corpus Index

| 파일 | source_type | 목적 | 연결 playbook | 주요 rule/finding |
|---|---|---|---|---|
| `limited_account_opening_policy.md` | web | 한도제한계좌, 금융거래 목적 확인, 목적 증빙 부족 시 처리 근거 | `student`, `foreign_worker` | `required_documents_present`, `required_evidence_present`, `MISSING_REQUIRED_DOCUMENT`, `MISSING_REQUIRED_EVIDENCE` |
| `foreign_customer_identity_policy.md` | web | 외국인 실명확인, 고객확인(CDD), 외국인등록/체류 정보 확인 근거 | `student`, `foreign_worker` | `name_consistency`, `birth_date_consistency`, `visa_type_allowed`, `NAME_MISMATCH`, `VISA_TYPE_MISMATCH` |
| `student_onboarding_policy.md` | mock | 유학생 입학/등록금/기숙사비/거주 증빙 검토 기준 | `student` | `admission_evidence_present`, `residence_evidence_present`, `ADMISSION_EVIDENCE_MISSING`, `RESIDENCE_PROOF_MISSING` |
| `foreign_worker_onboarding_policy.md` | mock | 외국인 근로자 고용계약, 급여 계좌, 고용주/지급자 확인 기준 | `foreign_worker` | `employment_evidence_present`, `salary_payer_match`, `EMPLOYMENT_EVIDENCE_MISSING`, `SALARY_PAYER_MISMATCH` |
| `document_mismatch_review_policy.md` | mock | 이름 순서, 영문 표기, 생년월일, 기관명 불일치 담당자 검토 기준 | `student`, `foreign_worker` | `name_consistency`, `birth_date_consistency`, `payee_match`, `NAME_MISMATCH`, `BIRTH_DATE_MISMATCH` |
| `settlement_transaction_review_policy.md` | mock | 보증금, 등록금, 급여, 해외송금, `PENDING_REVIEW` 등 8주 정착금융 거래 예외 검토 기준 | `student`, `foreign_worker` | `amount_within_limit`, `payee_match`, `remittance_purpose_present`, `transfer_pre_authorization`, `LIMIT_EXCEEDED`, `PAYEE_MISMATCH`, `MISSING_REMITTANCE_PURPOSE`, `PENDING_REVIEW` |

## 공개 자료로 충분한 부분

- 한도제한계좌의 도입 목적, 금융거래 목적 확인, 객관적 증빙 부족 시 한도제한계좌 개설 가능성
- 계좌 개설 및 한도 해제 시 금융거래 목적 확인이 필요하다는 제도적 근거
- 고객확인제도(CDD/EDD)에서 거래목적, 거래당사자, 실제소유자 등 확인이 필요하다는 일반 원칙
- 은행 공식 금융거래목적 확인 안내에서 급여 수령, 해외사용, 사업영위 등 목적별 증빙 예시가 제시된다는 점
- 한도계좌는 금융거래목적 증빙자료 확인 전 출금/이체한도가 제한될 수 있고, 입금은 제한되지 않는다는 은행 공식 안내
- 외국인의 실명확인증표, 외국인등록 대상, 여권/외국인등록증/체류정보 확인의 공개 근거
- 유학생 D-2/D-4 비자와 표준입학허가서 등 공개적으로 확인 가능한 입국/비자 서류 항목
- 외국인근로자 표준근로계약서, 외국인등록증, 여권 사본 등 고용 절차 관련 공개 항목
- 해외송금/대외지급에서 목적, 원인 거래, 신고/확인 필요성이 생길 수 있다는 공개 근거

## Mock으로 보완한 부분

- 은행 담당자가 이름 순서 차이, 학교명/회사명 약칭, 수취인 표기 차이를 어느 수준에서 자동 보완하지 않고 검토해야 하는지
- 유학생 등록금, 기숙사비, 보증금 송금에서 학교/임대인/수취인 일치 여부를 어떻게 체크포인트화할지
- 외국인 근로자 급여 계좌에서 고용계약서상 사용자와 실제 급여 지급자가 다른 경우의 검토 기준
- 8주 정착금융 모드에서 보증금, 등록금, 급여, 해외송금 목적별 예외 route와 보완 요청 기준
- Mock Banking API에서 위험 송금을 실행 전 `PENDING_REVIEW`로 보류하고, 담당자 승인 전에는 잔액을 차감하지 않는 데모용 ledger 기준
- Rule finding을 담당자 검토 패킷의 정책 근거, 한계, 확인 질문으로 변환하는 제출용 업무 기준

## Ingest 대상

v1 구현 시 다음 순서로 ingest한다.

1. `policy_corpus/limited_account_opening_policy.md`
2. `policy_corpus/foreign_customer_identity_policy.md`
3. `policy_corpus/student_onboarding_policy.md`
4. `policy_corpus/foreign_worker_onboarding_policy.md`
5. `policy_corpus/document_mismatch_review_policy.md`
6. `policy_corpus/settlement_transaction_review_policy.md`

각 문서는 section heading 단위로 chunking한다. 검색 query는 `playbook_id`, `rule_id`, `finding_type`, `affected_documents`, `recommended_action`, `transaction_purpose`를 조합해서 만든다.

거래 예외 RAG query는 다음 키워드를 추가로 조합한다.

```text
settlement_mode
transaction_exception
transaction_type
purpose_id
sandbox_result
sandbox_reason_codes
risk_signals
required_evidence
default_route
PENDING_REVIEW
pre_authorization
payee_mismatch
payer_mismatch
missing_evidence
```
