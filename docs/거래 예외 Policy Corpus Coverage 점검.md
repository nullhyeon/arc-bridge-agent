# 거래 예외 Policy Corpus Coverage 점검

## 1. 목적

이 문서는 거래 예외 Policy RAG 확장 전에 현재 `policy_corpus`가 위험 송금/입금 이상 징후 검토에 충분한 검색 근거를 제공하는지 점검한 결과이다. 이번 점검은 corpus와 query 설계 보강까지만 다루며 backend schema, graph node, FastAPI endpoint는 수정하지 않는다.

## 2. 공개 출처 확인 결과

| 출처 | URL | 확인한 근거 | corpus 반영 |
|---|---|---|---|
| 금융위원회 금융정보분석원 고객확인제도 안내 | `https://www.kofiu.go.kr/kor/policy/amls05.do` | 고객확인제도는 고객 신원 확인/검증뿐 아니라 실제 소유자, 거래 목적, 자금 원천 확인을 포함한다. | `foreign_customer_identity_policy.md`, `settlement_transaction_review_policy.md`의 거래 목적/자금 원천 근거 |
| 우리은행 금융거래 목적 확인 안내 | `https://spot.wooribank.com/pot/Dream?ARTICLE_ID=46497&BOARD_ID=B00445&bbsMode=view&withyou=CQCNT0009` | 입출금 예금 신규, 한도제한계좌 해제, 거래중지계좌 복원 등에서 금융거래 목적 확인과 목적별 증빙 예시를 안내한다. | 급여 수령, 해외사용, 사업영위, 임대차계약서 등 증빙 keyword 보강 |
| 우리은행 모바일 계좌개설 안내 | `https://m.wooribank.com/mw/mws?withyou=MWPRD0199` | 금융거래목적 증빙 확인 전 한도계좌의 출금/이체한도가 제한될 수 있고, 한도제한계좌로 입금하는 것은 제한이 없다고 안내한다. | 입금은 `SUCCESS`, 이상 징후는 `REVIEW_REQUIRED`로 두는 mock banking 설계 근거 |
| 한국은행 외환 지급 안내 | `https://www.bok.or.kr/portal/main/contents.do?menuNo=200404` | 제3자 지급 등 해외 지급 맥락에서 거래 당사자, 지급/수령 구조, 신고 또는 확인 절차가 문제될 수 있음을 설명한다. | 해외송금 목적 누락, 수취인/당사자 불명확성, 원인 문서 확인 keyword 보강 |

공개 출처는 제도적 근거와 증빙 예시를 제공하지만, 학생 보증금 송금, 외국인 근로자 급여 지급자 불일치, `PENDING_REVIEW` ledger 처리 같은 데모 세부 기준은 직접 제공하지 않는다. 해당 영역은 `source_type: mock` 문서에서 제출용 mock internal policy임을 명시해 보강한다.

## 3. 시나리오별 Coverage

| 시나리오 | coverage | 관련 section | 비고 |
|---|---|---|---|
| 학생 `housing_deposit` 송금 한도 초과 | 충분 | `TX-002`, `TX-007`, `LA-005` | `LIMIT_EXCEEDED`, `PENDING_REVIEW`, balance hold keyword 보강 |
| 수취인명 불일치 | 충분 | `TX-002`, `MM-004`, `FI-002` | 계약서상 임대인/대리인과 계좌 수취인 관계 확인 |
| 임대차계약서/거주증빙 누락 | 충분 | `TX-002`, `ST-004`, `FW-004` | lease contract, residence proof, missing evidence keyword 보강 |
| 등록금/기숙사비/보증금 목적별 증빙 | 충분 | `TX-001`, `TX-002`, `TX-003`, `ST-003`, `ST-004` | school invoice, dormitory, housing deposit 검색 가능 |
| 외국인 근로자 `salary_receipt` payer mismatch | 충분 | `TX-004`, `FW-002`, `FW-005` | employer payroll, payer mismatch keyword 보강 |
| `overseas_remittance` 목적 설명/증빙 누락 | 충분 | `TX-005`, `FW-005`, `FI-002` | missing purpose evidence, third party payment keyword 보강 |
| 위험 송금 `PENDING_REVIEW` 처리 근거 | 보강 완료 | `TX-007`, `LA-005`, `README` | 기존 corpus에 약했던 전용 section 추가 |
| 담당자 확인 체크포인트 | 충분 | `TX-001`~`TX-007` | 각 section에 officer checkpoint 유지 |

## 4. 거래 예외 Query Keyword 설계

거래 예외 query builder는 기존 onboarding query 요소에 더해 거래 이벤트와 sandbox 결과를 명시해야 한다.

공통 query 구성:

```text
playbook_id
settlement_mode
transaction_exception
transaction_type
purpose_id
sandbox_result
sandbox_reason_codes
risk_signals
recommended_actions
required_evidence
default_route
```

학생 보증금 위험 송금:

```text
student settlement_mode transaction_exception transfer housing_deposit
PENDING_REVIEW LIMIT_EXCEEDED PAYEE_MISMATCH MISSING_EVIDENCE
lease_contract residence_proof recipient verification balance hold officer_review
```

학생 등록금/기숙사비:

```text
student settlement_mode transaction_exception transfer tuition dormitory_fee
school invoice admission letter virtual account recipient verification
required_evidence amount_within_limit officer_review
```

외국인 근로자 급여 입금 이상 징후:

```text
foreign_worker settlement_mode transaction_exception deposit salary_receipt
SUCCESS REVIEW_REQUIRED SALARY_PAYER_MISMATCH employer payroll payer mismatch
employment_contract payroll agency officer_review
```

외국인 근로자 해외송금 목적 누락:

```text
foreign_worker settlement_mode transaction_exception transfer overseas_remittance
PENDING_REVIEW MISSING_REMITTANCE_PURPOSE MISSING_EVIDENCE
remittance purpose evidence recipient country source of funds third party payment
```

한도제한계좌 보류 송금:

```text
limited_account pending review transfer exception pre_authorization
PENDING_REVIEW balance hold officer approval officer rejection
```

## 5. Corpus 변경 요약

이번 보강에서 backend 코드는 수정하지 않았다.

변경 내용:

```text
policy_corpus/settlement_transaction_review_policy.md
- FIU/한국은행/은행 공식 안내 출처 보강
- 보증금, 급여, 해외송금 section의 query keyword 보강
- Section TX-007: 송금 사전심사와 PENDING_REVIEW 보류 추가

policy_corpus/README.md
- 거래 예외 query keyword 설계 추가
- PENDING_REVIEW와 mock ledger 기준을 mock 보완 영역으로 명시
```

## 6. 검증할 검색어

RAG CLI 검증 검색어는 다음을 기준으로 한다.

```text
housing deposit limit exceeded payee mismatch missing evidence
student housing_deposit lease contract recipient verification
foreign worker salary payer mismatch employer payroll
overseas remittance missing purpose evidence
limited account pending review transfer exception
```

기대 결과:

```text
housing deposit/payee mismatch 검색 -> settlement_transaction_review_policy TX-002 또는 TX-007 포함
salary payer mismatch 검색 -> TX-004 또는 foreign_worker_onboarding_policy FW-002/FW-005 포함
overseas remittance 검색 -> TX-005 포함
pending review transfer exception 검색 -> TX-007 포함
```
