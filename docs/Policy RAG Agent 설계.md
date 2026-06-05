# Policy RAG Agent 설계

## 1. 설계 목적

현재 Arc Bridge Agent는 Playbook 기반 Rule Engine, LLM Evidence Reasoning, Human Gate를 통해 외국인 고객의 Pre-ARC 금융 온보딩과 8주 정착금융 흐름을 처리한다. 다음 고도화 목표는 계좌승인패킷을 담당자에게 전달하기 전에 내부 규정 또는 공개 규정 문서를 검색해, 담당자가 확인할 근거 후보를 함께 제공하는 것이다.

핵심 원칙은 다음과 같다.

```text
Policy RAG는 금융 판단자가 아니라 Policy Evidence Retrieval Layer이다.

Agent는 내부 규정 문서를 검색해 담당자 검토 패킷에 근거 후보와 확인 체크포인트를 추가한다.
계좌 승인, 보완 요청, 수동 심사, 반려 결정은 Human Gate에서 담당자가 확정한다.
```

이 기능의 목표는 LLM이 자체 판단으로 계좌 승인 여부를 추론하는 구조를 만들지 않는 것이다. 대신 Rule Engine이 만든 finding과 routing 결과를 기준으로, RAG가 관련 규정 근거를 찾아 담당자 검토 품질을 높인다.

## 2. 현재 구조와의 관계

| 구성요소 | 현재 역할 | RAG 추가 후 역할 |
|---|---|---|
| `RuleEngine` | 문서 누락, 비자 불일치, 이름 불일치 등 반복 가능한 rule finding 생성 | 그대로 유지. RAG query의 주요 입력이 됨 |
| `EvidenceReasoningClient` | 보완 요청, 담당자 요약, 복구 안내 생성 | 검색된 policy ref를 근거로 한 담당자 요약 생성 |
| `Human Gate` | 승인, 보완, 수동 심사, 반려 결정 확정 | 그대로 유지. RAG는 decision enum을 만들지 않음 |
| `ReviewPacket` | 담당자에게 전달되는 온보딩 검토 패킷 | policy assessment와 retrieved policy refs를 포함 |
| `SQLite Repository` | case, snapshot, gate, audit, document, banking ledger 저장 | policy document, chunk, retrieval log 저장 추가 |

RAG는 기존 Rule/LLM/Human Gate 경계를 바꾸지 않고, `create_review_packet` 직전에 정책 근거를 준비하는 계층으로 추가한다.

## 3. 핵심 경계

### 3.1 RAG가 할 수 있는 일

| 영역 | 설명 |
|---|---|
| 규정 검색 | Rule finding, Playbook, 제출 문서 유형, 신청자 맥락을 query로 변환해 관련 policy chunk 검색 |
| 근거 후보 제공 | 검색된 규정 조항, 출처, 섹션, relevance score를 담당자 패킷에 첨부 |
| 담당자 체크포인트 생성 | 검색된 규정 근거를 바탕으로 담당자가 확인해야 할 항목 생성 |
| 요약 보강 | LLM이 Rule finding과 policy refs를 연결해 검토 요약 작성 |
| 감사 추적 | 검색 query, 검색 결과, policy version, LLM output ref를 audit log와 DB에 저장 |

### 3.2 RAG가 하면 안 되는 일

```text
계좌 승인/반려 결정
Human Gate decision enum 생성
RuleEngine route 변경
검색되지 않은 규정 조항 생성
일반 금융 상식으로 규정 공백 보완
AML/STR 판단 확정
고객을 위험 고객으로 확정
비자 또는 문서 진위 확정
```

RAG가 검색한 정책 근거는 "담당자 검토를 위한 근거 후보"이다. 담당자 화면 또는 패킷에서는 확정 표현 대신 다음과 같은 표현을 사용한다.

```text
제출 자료와 검색된 규정 후보 기준으로 다음 항목의 담당자 확인이 필요합니다.
검색된 규정 근거는 최종 승인 여부를 확정하지 않습니다.
```

## 4. v1 구현 결정

| 항목 | 결정 |
|---|---|
| DB | SQLite 유지 |
| Vector DB | 사용하지 않음 |
| Embedding 저장 | SQLite `policy_chunks.embedding_json`에 float list 저장 |
| Similarity 계산 | Python에서 cosine similarity 직접 계산 |
| Embedding provider | OpenAI embedding API |
| 기본 embedding model | `text-embedding-3-small` |
| Corpus 위치 | `policy_corpus/` |
| 공개 규정 문서 | 우선 탐색. 확보 가능 시 web source로 저장 |
| 공개 문서 부족 시 | mock internal policy corpus 생성 |
| LLM 없는 버전 | 만들지 않음 |
| embedding model 설정 | `OPENAI_EMBEDDING_MODEL`을 지원하고, 없으면 `text-embedding-3-small` 사용 |

v1에서 chunk 수는 작을 가능성이 높으므로 SQLite에서 embedding을 읽어 Python에서 top-k를 계산해도 충분하다. 추후 corpus 규모가 커지면 FAISS, Chroma, pgvector 등으로 교체할 수 있지만, v1에서는 adapter 경계만 분리한다.

## 5. 전체 흐름

기존 온보딩 흐름은 다음처럼 보강한다.

```text
validate_documents
→ route_after_validation
→ retrieve_policy_context
→ create_policy_grounded_assessment
→ create_review_packet
→ wait_for_officer_decision
```

의미상 흐름은 다음과 같다.

```text
RuleEngine
  → validation_findings 생성

PolicyRetriever
  → finding/playbook/document context 기반 query 생성
  → policy_chunks에서 top-k 검색

PolicyAssessmentService
  → retrieved policy refs와 findings 연결
  → officer_checkpoints와 limitations 생성

EvidenceReasoningClient
  → policy-grounded officer summary 생성

Human Gate
  → 담당자가 최종 decision 입력
```

## 6. 공개 규정 문서 확보 전략

RAG corpus는 가능한 한 공개적으로 확인 가능한 자료를 우선 사용한다. 공개 문서를 찾을 수 있으면 `source_type=web`으로 저장하고, 출처 URL과 문서 버전을 기록한다.

### 6.1 탐색 대상

| 대상 | 목적 |
|---|---|
| 금융위원회 | 금융거래 목적 확인, 한도제한계좌, 보이스피싱 예방 관련 제도 |
| 금융감독원 | 금융소비자 안내, 은행 계좌 개설 관련 유의사항 |
| 은행연합회 | 은행권 공통 업무 안내, 금융거래 목적 확인 안내 |
| 국가법령정보센터 | 금융실명법, 특정금융정보법 등 근거 법령 |
| 개별 은행 안내 페이지 | 외국인 계좌개설, 금융거래 목적 증빙, 한도제한계좌 해제 안내 |
| 출입국/정부24 자료 | 외국인등록, 체류자격, ARC 관련 기본 요건 |

### 6.2 탐색 키워드

```text
외국인 계좌 개설
한도제한계좌
금융거래 목적 확인
금융거래 목적 증빙서류
외국인등록증 계좌 개설
비대면 계좌개설 제한
보이스피싱 예방 금융거래 한도
실명확인 외국인 금융거래
유학생 계좌 개설 증빙
외국인 근로자 급여 계좌 증빙
```

### 6.3 공개 문서 채택 기준

| 기준 | 설명 |
|---|---|
| 출처 신뢰도 | 정부, 감독기관, 은행권 공통 기관, 은행 공식 페이지 우선 |
| 업무 관련성 | 계좌 개설, 한도제한, 금융거래 목적 확인, 외국인 신원확인과 직접 관련 |
| 인용 가능성 | 담당자 패킷에 짧은 근거 문구로 요약 가능 |
| 버전 추적 | 게시일, 개정일, 접근일, URL을 기록 가능 |
| 제출 적합성 | 공개 자료이며 데모/문서에 출처를 명시할 수 있음 |

## 7. Mock Policy Corpus Fallback

공개 규정 문서만으로 데모에 필요한 업무 시나리오를 충분히 구성하기 어렵다면, mock internal policy corpus를 만든다. 이 경우 문서 상단에 명확히 표시한다.

```text
이 문서는 제출용 mock internal policy이다.
실제 은행 내부 규정이 아니며, 공개 자료를 참고한 데모용 업무 기준이다.
```

### 7.1 mock corpus 후보

| 파일 | 목적 |
|---|---|
| `limited_account_opening_policy.md` | 한도제한계좌 발급, 금융거래 목적 확인, 증빙 부족 처리 |
| `foreign_customer_identity_policy.md` | 외국인 신원확인, 여권/비자/ARC 전환 전 검토 |
| `student_onboarding_policy.md` | 유학생 입학/등록금/거주 증빙 기준 |
| `foreign_worker_onboarding_policy.md` | 고용계약, 사업장 확인, 급여 지급자 확인 기준 |
| `document_mismatch_review_policy.md` | 이름 순서 차이, 생년월일 불일치, 기관명 표기 차이 처리 |
| `settlement_transaction_review_policy.md` | 보증금, 등록금, 급여, 해외송금 예외 검토 기준 |

### 7.2 mock corpus 필수 내용

| 업무 상황 | 포함할 정책 내용 |
|---|---|
| 필수 서류 누락 | 보완 요청 필요, 담당자 승인 전 제한계좌 활성화 금지 |
| 이름 순서 차이 | 동일 토큰이나 순서 차이인 경우 담당자 확인 필요 |
| 비자 목적 불일치 | Playbook과 체류 목적 불일치 시 수동 심사 필요 |
| 거주증빙 누락 | 유학생/근로자 모두 거주지 확인 자료 보완 필요 |
| 유학생 등록금 | 입학허가서와 등록금 고지서의 학교명/학생명 확인 |
| 외국인 근로자 급여 | 고용계약서상 고용주와 급여 지급자 확인 |
| 보증금 송금 | 임대차계약서, 임대인, 계좌명의 확인 필요 |
| 해외송금 목적 누락 | 송금 목적 설명과 관계 증빙 또는 담당자 확인 필요 |

## 8. SQLite 설계

### 8.1 policy_documents

| column | 설명 |
|---|---|
| `policy_id` | 정책 문서 id |
| `title` | 문서 제목 |
| `source_type` | `web`, `mock`, `internal` |
| `source_url` | 공개 문서 URL 또는 null |
| `source_path` | local corpus path |
| `version` | 문서 버전 |
| `effective_date` | 시행일 또는 게시일 |
| `retrieved_at` | web 문서 확보 시각 |
| `content_hash` | 문서 본문 hash |
| `created_at` | 저장 시각 |
| `updated_at` | 수정 시각 |

### 8.2 policy_chunks

| column | 설명 |
|---|---|
| `chunk_id` | chunk id |
| `policy_id` | 연결된 policy document |
| `section` | 장/절/문단 식별자 |
| `text` | chunk 원문 |
| `embedding_json` | OpenAI embedding vector |
| `token_count` | 대략 token 수 |
| `metadata_json` | page, heading, tags 등 |
| `created_at` | 저장 시각 |

### 8.3 policy_retrieval_logs

| column | 설명 |
|---|---|
| `retrieval_id` | retrieval 실행 id |
| `case_id` | case id |
| `query` | embedding 생성에 사용한 query |
| `top_k` | 요청 top-k |
| `score_threshold` | 적용 threshold |
| `retrieved_chunks_json` | 검색 결과 chunk와 score |
| `created_at` | 실행 시각 |

### 8.4 policy_assessments

| column | 설명 |
|---|---|
| `assessment_id` | assessment id |
| `case_id` | case id |
| `playbook_id` | playbook id |
| `related_finding_ids_json` | 연결된 finding ids |
| `retrieved_policy_refs_json` | 검색된 policy refs |
| `summary` | 담당자용 규정 근거 요약 |
| `officer_checkpoints_json` | 담당자 확인 항목 |
| `limitations_json` | 한계/주의 문구 |
| `created_at` | 생성 시각 |

## 9. Schema 설계

### 9.1 PolicyDocument

```text
policy_id: str
title: str
source_type: Literal["web", "mock", "internal"]
source_url: str | None
source_path: str | None
version: str
effective_date: str | None
retrieved_at: datetime | None
content_hash: str
```

### 9.2 PolicyChunk

```text
chunk_id: str
policy_id: str
section: str
text: str
embedding: list[float]
token_count: int
metadata: dict
```

### 9.3 RetrievedPolicyRef

```text
chunk_id: str
policy_id: str
title: str
section: str
quote: str
relevance_score: float
source_type: str
source_url: str | None
source_path: str | None
version: str
```

### 9.4 PolicyRetrievalResult

```text
retrieval_id: str
case_id: str
query: str
top_k: int
score_threshold: float
retrieved_policy_refs: list[RetrievedPolicyRef]
embedding_model: str
```

### 9.5 PolicyGroundedAssessment

```text
assessment_id: str
case_id: str
playbook_id: str
related_finding_ids: list[str]
retrieved_policy_refs: list[RetrievedPolicyRef]
officer_checkpoints: list[str]
summary: str
limitations: list[str]
```

### 9.6 CaseState 보강

v1에서 `CaseState`에는 담당자 패킷에 필요한 assessment만 저장한다.

```text
policy_assessments: list[PolicyGroundedAssessment]
```

상세 retrieval trace는 snapshot을 키우지 않기 위해 SQLite `policy_retrieval_logs`에만 저장한다.

## 10. Service 설계

### 10.1 PolicyIngestionService

역할:

```text
markdown/web 문서 수집
문서 hash 계산
section 기반 chunking
OpenAI embedding 생성
SQLite 저장
중복 ingest 방지
```

주요 메서드:

```text
ingest_markdown_file(path, source_type, source_url=None) -> PolicyDocument
split_into_chunks(markdown_text) -> list[PolicyChunkDraft]
embed_chunk(text) -> list[float]
save_policy_document(...)
save_policy_chunks(...)
```

### 10.2 PolicyRetriever

역할:

```text
case state와 validation findings를 retrieval query로 변환
query embedding 생성
SQLite에서 policy_chunks 로드
Python cosine similarity 계산
top-k policy refs 반환
retrieval log 저장
```

주요 메서드:

```text
build_query_from_case(state, playbook, findings) -> str
retrieve(case_id, query, top_k=5, score_threshold=0.25) -> PolicyRetrievalResult
cosine_similarity(query_embedding, chunk_embedding) -> float
```

### 10.3 PolicyAssessmentService

역할:

```text
Rule finding과 retrieved policy refs 연결
담당자 체크포인트 생성
LLM policy-grounded summary 생성
금지 표현 guardrail 적용
PolicyGroundedAssessment 반환
```

주요 메서드:

```text
create_assessment(state, playbook, findings, policy_refs) -> PolicyGroundedAssessment
```

## 11. Retrieval Query 설계

RAG query는 단순히 고객 이름이나 문서 전문을 넣지 않는다. Rule finding과 업무 맥락을 중심으로 만든다.

### 11.1 Query 구성 요소

| 입력 | 예시 |
|---|---|
| playbook | `student`, `foreign_worker` |
| route | `officer_review_required`, `supplement_required` |
| finding_type | `MISSING_REQUIRED_DOCUMENT`, `NAME_MISMATCH`, `VISA_TYPE_MISMATCH` |
| rule_id | `required_documents_present`, `name_consistency`, `visa_type_allowed` |
| affected_documents | `passport`, `visa`, `admission_letter` |
| recommended_action | `request_residence_proof`, `officer_review` |
| onboarding stage | `pre_arc_limited_account_opening` |

### 11.2 Query 예시

```text
pre_arc_limited_account_opening student NAME_MISMATCH name_consistency
passport admission_letter officer_review
foreign customer identity document name order difference review policy
```

```text
pre_arc_limited_account_opening foreign_worker MISSING_REQUIRED_DOCUMENT
residence_proof employment_contract supplement required
foreign customer limited account purpose evidence policy
```

## 12. Cosine Similarity 구현

v1에서는 외부 vector DB를 사용하지 않고 Python에서 직접 계산한다.

```text
query_embedding = embed(query)
candidate_chunks = repository.list_policy_chunks()

score =
  dot(query_embedding, chunk_embedding)
  / (norm(query_embedding) * norm(chunk_embedding))

results = sort_by_score_desc(candidate_chunks)
filtered = score >= score_threshold
return top_k
```

구현 시 주의점:

| 항목 | 기준 |
|---|---|
| embedding dimension mismatch | 해당 chunk 제외 또는 명확한 오류 |
| 빈 embedding | 제외 |
| score threshold | v1 기본 `0.25`, 테스트에서 조정 가능 |
| top-k | v1 기본 `5` |
| 중복 chunk | 같은 `policy_id + section`은 높은 score 하나만 유지 |

## 13. LLM Structured Output 설계

RAG 이후 LLM은 검색된 근거를 바탕으로 담당자용 설명을 생성한다. 기존 LLM 금지 표현은 그대로 적용한다.

### 13.1 신규 LLM output

```text
PolicyGroundedAssessmentDraft
- output_id
- case_id
- prompt_version
- model
- confidence
- rationale
- source_refs
- prohibited_decision_claims
- summary
- officer_checkpoints
- policy_ref_ids
- limitations
```

### 13.2 LLM 입력

```text
case_id
playbook_id/version
validation_findings
retrieved_policy_refs
submitted_documents
officer_checkpoints from playbook
allowed_output_schema
forbidden_decision_claims
```

### 13.3 LLM 출력 규칙

```text
검색된 policy_ref에 없는 규정은 언급하지 않는다.
각 checkpoint는 policy_ref_ids 중 하나 이상과 연결되어야 한다.
승인/반려/안전/사기 확정 표현을 사용하지 않는다.
규정 근거가 부족하면 limitations에 명시한다.
```

## 14. ReviewPacket 보강

기존 `ReviewPacket`은 제출 문서, finding, officer checkpoints, summary를 포함한다. v1에서는 담당자 패킷 하나에서 규정 근거를 바로 볼 수 있도록 `ReviewPacket`에 assessment를 직접 포함한다.

### 14.1 ReviewPacket 필드 추가

```text
ReviewPacket.policy_assessment: PolicyGroundedAssessment | None
```

적용 기준:

```text
담당자 패킷 조회 시 한 번에 확인 가능
FastAPI response가 단순함
제출용 데모에서 규정 근거가 명확히 드러남
```

기존 패킷과의 호환성:

```text
policy_assessment 기본값은 None으로 둔다.
RAG corpus가 비어 있거나 retrieval 실패 시에도 ReviewPacket 생성은 계속 진행한다.
```

## 15. Graph Node 설계

### 15.1 retrieve_policy_context

책임:

```text
state.validation_findings를 읽는다.
finding이 없더라도 review_ready 패킷용 기본 계좌개설 규정 query를 만든다.
PolicyRetriever를 호출해 retrieved policy refs를 얻는다.
retrieval log를 SQLite에 저장한다.
audit event POLICY_CONTEXT_RETRIEVED를 남긴다.
```

입력:

```text
CaseState
PlaybookConfig
validation_findings
```

출력:

```text
payload["retrieved_policy_refs"]
```

### 15.2 create_policy_grounded_assessment

책임:

```text
retrieved_policy_refs와 validation_findings를 연결한다.
PolicyGroundedAssessmentDraft를 LLM structured output으로 생성한다.
PolicyGroundedAssessment를 CaseState에 저장한다.
audit event POLICY_ASSESSMENT_CREATED를 남긴다.
```

출력:

```text
state.policy_assessments[-1]
```

### 15.3 create_review_packet 변경

책임:

```text
기존 담당자 패킷 생성 로직 유지
state.policy_assessments[-1]이 있으면 packet에 포함
LLM officer summary는 policy-grounded summary를 우선 사용
```

## 16. CLI와 운영 인터페이스

v1에서 RAG는 agent workflow 내부에서 자동 실행된다. 별도 UI는 만들지 않는다. corpus ingest와 상태 확인은 CLI로 제공한다.

### 16.1 v1 CLI

```powershell
python -m arc_bridge_agent.policy ingest policy_corpus
python -m arc_bridge_agent.policy list
python -m arc_bridge_agent.policy search "foreign customer name mismatch"
```

CLI를 우선 사용하는 이유는 corpus ingest가 운영 사용자 API가 아니라 개발/관리 작업에 가깝기 때문이다. FastAPI policy admin endpoint는 v1 구현 범위에서 제외한다.

## 17. Audit 설계

신규 audit event:

| event_type | actor_type | 설명 |
|---|---|---|
| `POLICY_DOCUMENT_INGESTED` | `system` | policy document/chunk 저장 |
| `POLICY_CONTEXT_RETRIEVED` | `agent` | case/finding 기반 policy search 수행 |
| `POLICY_ASSESSMENT_CREATED` | `llm` | 검색 근거 기반 담당자 assessment 생성 |
| `POLICY_RAG_GUARDRAIL_APPLIED` | `system` | 금지 표현 또는 무근거 문장 제거 |

audit payload에는 다음을 포함한다.

```text
policy_ids
chunk_ids
query
top_k
score_threshold
retrieval_scores
prompt_version
embedding_model
llm_model
policy_versions
```

secret/API key는 audit payload, response, log에 절대 포함하지 않는다.

## 18. 오류 처리

| 상황 | 처리 |
|---|---|
| policy corpus 없음 | `PolicyGroundedAssessment.limitations`에 근거 없음 기록, workflow는 계속 진행 |
| embedding API 설정 누락 | 설정 오류를 명확히 반환. LLM 없는 fallback 생성 금지 |
| embedding 실패 | ingestion 실패로 처리, 기존 저장 데이터는 유지 |
| retrieval 결과 없음 | LLM이 정책 근거를 생성하지 못하게 제한 |
| chunk embedding dimension mismatch | 해당 chunk 제외, audit에 제외 사유 기록 |
| policy source hash 변경 | 기존 document version과 새 version을 구분 저장 |
| LLM 금지 표현 생성 | guardrail로 제거 또는 안전 문구로 대체 |

RAG 실패가 자동으로 case 반려나 수동심사를 만들면 안 된다. RAG는 근거 보강 계층이므로, 실패 시에도 기존 RuleEngine route와 Human Gate 흐름은 유지한다.

## 19. 테스트 계획

필수 테스트:

| 테스트 | 기대 결과 |
|---|---|
| policy markdown ingest | `policy_documents`, `policy_chunks` 저장 |
| duplicate ingest | 같은 content hash는 중복 저장하지 않음 또는 version 정책에 따라 갱신 |
| cosine similarity | query와 관련 chunk가 높은 score로 반환 |
| empty corpus retrieval | 빈 결과와 limitation 생성 |
| name mismatch finding retrieval | 이름 불일치 관련 policy ref 반환 |
| missing residence proof retrieval | 거주증빙 보완 관련 policy ref 반환 |
| policy assessment schema | `PolicyGroundedAssessment` Pydantic 검증 |
| no hallucinated policy | retrieved refs가 없으면 summary에 규정 근거를 만들지 않음 |
| review packet includes policy assessment | 담당자 패킷에 policy refs와 checkpoints 포함 |
| Human Gate decision unchanged | RAG가 승인/반려 decision을 만들지 않음 |
| audit log | retrieval query, chunk ids, model names, scores 기록 |
| existing workflow/API tests | 기존 case/document/workflow/banking 테스트 계속 통과 |
| CLI demo | `student`, `foreign_worker` demo 계속 통과 |

검증 명령:

```powershell
pytest
python -m arc_bridge_agent.demo student
python -m arc_bridge_agent.demo foreign_worker
python -c "from arc_bridge_agent.api.app import create_app; app = create_app(database_url='sqlite:///:memory:'); print(app.title)"
git diff --check
```

## 20. 구현 순서

1. 공개 규정 문서 탐색 작업을 별도 thread 또는 sub-agent에 맡긴다.
2. 공개 문서가 충분하면 web source corpus를 만든다.
3. 공개 문서가 부족하면 mock internal policy corpus를 작성한다.
4. `schemas.py`에 policy schema와 assessment schema를 추가한다.
5. SQLite model/repository에 policy tables를 추가한다.
6. `PolicyIngestionService`를 구현한다.
7. OpenAI embedding client를 구현한다.
8. `PolicyRetriever`와 cosine similarity를 구현한다.
9. `PolicyAssessmentService`와 LLM structured output을 구현한다.
10. `retrieve_policy_context`, `create_policy_grounded_assessment` node를 추가한다.
11. WorkflowRunner와 graph route에 신규 node를 연결한다.
12. `ReviewPacket`에 policy assessment를 포함한다.
13. audit event와 retrieval log를 연결한다.
14. TDD로 테스트를 추가하고 RED/GREEN을 확인한다.
15. 전체 검증 후 커밋한다.

## 21. 공개 규정 탐색 지시문 초안

별도 thread 또는 sub-agent에 다음 작업을 맡긴다.

```text
Arc Bridge Agent의 Policy RAG corpus 후보를 조사하라.

목표:
- 외국인 계좌 개설
- 한도제한계좌
- 금융거래 목적 확인
- 금융거래 목적 증빙서류
- 외국인 실명확인
- 유학생/외국인 근로자 계좌 개설
- 보이스피싱 예방 계좌 한도

우선 출처:
- 금융위원회
- 금융감독원
- 은행연합회
- 국가법령정보센터
- 금융결제원
- 국내 은행 공식 안내 페이지
- 정부24/출입국 관련 공식 안내

산출물:
- 문서 제목
- source URL
- 발행/개정/접근일
- 관련 섹션 요약
- RAG corpus로 채택 가능한 짧은 근거 후보
- student/foreign_worker Playbook과 연결되는 업무 의미
- 공개 문서만으로 부족한 영역과 mock policy가 필요한 영역

주의:
- 출처 없는 블로그/카페 글 제외
- 실제 내부 규정처럼 표현하지 않기
- 공개 문서를 그대로 장문 복사하지 않고 요약과 짧은 인용 후보만 제공
```

## 22. 구현 제외 사항

v1에서 제외한다.

```text
FAISS/Chroma/pgvector 등 외부 vector DB
실제 은행 내부 규정 접근
자동 승인/자동 반려
AML/STR 확정 판단
대규모 corpus 최적화
문서 자동 크롤링 스케줄러
프론트엔드 UI
권한/인증 기반 policy admin
FastAPI policy admin endpoint
```

## 23. 완료 기준

완료 기준:

```text
계좌승인패킷 생성 전에 Rule finding과 Playbook 맥락을 기반으로 policy corpus를 검색하고,
검색된 규정 근거 후보와 담당자 확인 체크포인트가 ReviewPacket에 포함된다.
RAG는 route와 Human Gate decision을 변경하지 않으며,
검색 query, retrieved chunks, policy version, LLM output은 감사 추적 가능하게 저장된다.
SQLite와 Python cosine similarity만으로 v1 retrieval이 동작하고,
기존 workflow/API/banking/CLI demo 테스트가 계속 통과한다.
```
