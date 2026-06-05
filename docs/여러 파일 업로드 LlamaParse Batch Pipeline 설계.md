# 여러 파일 업로드 LlamaParse Batch Pipeline 설계

## 1. 설계 목적

현재 FastAPI backend는 단일 파일을 업로드한 뒤 LlamaParse로 `ParsedDocument`를 만들고, 기존 structured document 저장 흐름을 재사용한다. 다음 단계에서는 사용자가 온보딩에 필요한 문서 묶음을 한 번에 업로드할 수 있도록 batch 업로드 API를 추가한다.

핵심 원칙은 다음과 같다.

```text
Batch upload는 새 workflow가 아니다.
여러 파일을 ParsedDocument 묶음으로 변환한 뒤 기존 CaseState.documents 반영 흐름에 한 번에 합류시키는 입력 계층이다.
```

## 2. 범위

| 구분 | 포함 여부 | 설명 |
|---|---:|---|
| 여러 파일 multipart 업로드 | O | 하나의 요청에서 여러 파일 수신 |
| 파일별 `document_type` 지정 | O | `files` 배열과 `document_types` 배열을 index로 매칭 |
| LlamaParse 동기 순차 파싱 | O | background job 없이 요청 안에서 순서대로 파싱 |
| batch all-or-nothing 상태 반영 | O | 모든 파일 파싱 성공 시에만 DB/CaseState/snapshot 반영 |
| 중복 `document_type` 차단 | O | 같은 batch 안에서 같은 문서 타입이 2개 이상이면 422 |
| 기존 단일 업로드 API 유지 | O | `POST /cases/{case_id}/document-files`는 계속 지원 |
| 기존 structured JSON API 유지 | O | `POST /cases/{case_id}/documents`는 계속 지원 |
| 부분 성공 응답 | X | 성공 문서만 반영하는 partial success는 v1에서 제외 |
| background parsing/progress polling | X | 동기 처리만 구현 |
| S3/external storage | X | local storage만 사용 |
| 여러 파일 동시 병렬 파싱 | X | v1은 순차 파싱 |
| 파일 미리보기/다운로드/삭제 API | X | batch 구현 범위에서 제외 |

## 3. API 설계

### 3.1 Batch 파일 업로드

```text
POST /cases/{case_id}/document-files/batch
Content-Type: multipart/form-data
```

Form fields:

| 필드 | 타입 | 설명 |
|---|---|---|
| `files` | `List[UploadFile]` | 업로드할 PDF/이미지 파일 목록 |
| `document_types` | `List[str]` | 각 파일에 대응하는 `DocumentType` 값 목록 |

매칭 규칙:

```text
files[0] <-> document_types[0]
files[1] <-> document_types[1]
files[2] <-> document_types[2]
```

요청 예시:

```text
files[0] = passport.pdf
document_types[0] = passport

files[1] = visa.pdf
document_types[1] = visa

files[2] = admission_letter.pdf
document_types[2] = admission_letter
```

성공 응답:

```json
{
  "case_id": "case-student-1234abcd",
  "documents": [
    {
      "case_id": "case-student-1234abcd",
      "document_id": "doc-passport-a1b2c3d4",
      "document_type": "passport",
      "source_type": "uploaded_file",
      "file_path": "storage/uploads/case-student-1234abcd/doc-passport-a1b2c3d4/original.pdf",
      "file_hash": "sha256...",
      "parsed_document": {
        "document_id": "doc-passport-a1b2c3d4",
        "document_type": "passport",
        "fields": [],
        "raw_text_ref": "llama_parse:original.pdf"
      }
    }
  ]
}
```

## 4. 상태 반영 정책

Batch 업로드는 다음 정책을 따른다.

```text
Pre-validate + Sequential Parse + Final Commit
```

처리 순서:

1. case 존재 확인
2. `files`가 비어 있지 않은지 확인
3. `files` 개수와 `document_types` 개수 일치 확인
4. 모든 `document_type` 검증
5. batch 안의 중복 `document_type` 검증
6. 모든 파일 확장자/크기 사전 검증
7. 각 파일별 `document_id` 생성
8. local storage 저장
9. LlamaParse 순차 호출
10. `ParsedDocument.document_id`와 `fields[].document_id`를 서버 생성 `document_id`로 정규화
11. 모든 파싱 결과가 schema에 맞는지 검증
12. 모든 파일이 성공한 경우에만 documents 테이블 저장
13. `CaseState.documents`에 batch 결과를 한 번에 반영
14. case snapshot 1개 저장
15. documents 배열 응답 반환

중요한 불변식:

```text
batch 중 하나라도 실패하면 documents 테이블, CaseState.documents, case_snapshots에는 반영하지 않는다.
```

파일 저장은 DB transaction 밖의 local filesystem 작업이므로 파싱 실패 시 이미 저장된 파일이 남을 수 있다. 구현에서는 best-effort cleanup을 시도한다.

```text
파싱 실패 또는 parser schema 실패:
- batch에서 저장한 파일 경로들을 best-effort로 삭제 시도
- 삭제 실패해도 API 오류는 parser 실패 원인을 기준으로 반환
- DB/CaseState/snapshot에는 반영하지 않음
```

## 5. 중복 문서 타입 정책

같은 batch 안에서 동일한 `document_type`이 두 번 이상 들어오면 `422 Unprocessable Entity`로 거부한다.

예:

```text
files = [passport-front.pdf, passport-back.pdf]
document_types = [passport, passport]
```

응답:

```text
422 duplicate_document_type_in_batch
```

이 정책을 두는 이유:

```text
v1에서는 "같은 문서 타입의 여러 파일이 하나의 증빙인지" 또는 "최신 문서로 덮어쓰기인지"를 판단하지 않는다.
중복 문서 타입을 허용하면 CaseState.documents 반영, rule evaluation, 담당자 검토 패킷에서 해석 정책이 추가로 필요해진다.
```

추후 필요하면 `document_group_id`, `page_index`, `side=front/back` 같은 metadata를 도입해 확장한다.

## 6. Service 설계

기존 단일 업로드 흐름은 유지하되, batch 로직을 중심으로 재사용 가능하게 분리한다.

```text
AgentService.upload_document_files(
    case_id,
    files=[
        UploadedDocumentInput(filename, content, document_type),
        ...
    ],
) -> dict
```

내부 단계:

```text
validate_batch_upload_request(...)
save_batch_files(...)
parse_batch_files_sequentially(...)
normalize_parsed_documents(...)
add_documents_batch(...)
```

단일 업로드는 batch 로직을 재사용할 수 있다.

```text
upload_document_file(...)
→ upload_document_files(... 단일 원소 ...)
→ documents[0] 반환
```

단, 단일 업로드의 응답 shape은 기존 계약을 유지한다.

## 7. Repository 설계

현재 `save_document()`는 문서 1개를 저장한다. Batch에서는 여러 문서를 저장하고 CaseState를 한 번만 업데이트해야 하므로 repository/service 경계에 batch 저장 메서드를 추가한다.

권장 메서드:

```text
repository.save_documents(case_id, documents_with_metadata)
```

또는 service 내부에서 다음 순서를 하나의 상태 업데이트로 묶는다.

```text
1. documents 테이블에 여러 record 저장
2. CaseState.documents 교체/추가
3. repository.update_case_progress(... snapshot=True) 1회 호출
```

구현 기준:

```text
batch 성공 시 snapshot은 1개만 추가한다.
batch 실패 시 snapshot은 추가하지 않는다.
```

## 8. 오류 처리

| 상황 | 응답 |
|---|---|
| case 없음 | `404 Not Found` |
| `files` 없음 또는 빈 배열 | `422 Unprocessable Entity` |
| `files`와 `document_types` 개수 불일치 | `422 Unprocessable Entity` |
| 잘못된 `document_type` | `422 Unprocessable Entity` |
| batch 내 중복 `document_type` | `422 Unprocessable Entity` |
| 허용하지 않는 확장자 | `400 Bad Request` |
| 파일 크기 초과 | `413 Payload Too Large` |
| LlamaParse API key 없음 | `500 Internal Server Error` |
| LlamaParse 호출 실패 | `502 Bad Gateway` |
| parser 결과 schema 불일치 | `500 Internal Server Error` |

사전 검증 실패:

```text
파일 저장 없음
documents DB 미반영
CaseState 미반영
snapshot 없음
```

파싱 중 실패:

```text
저장된 파일 best-effort 삭제
documents DB 미반영
CaseState 미반영
snapshot 없음
```

## 9. 테스트 계획

필수 테스트:

| 테스트 | 기대 결과 |
|---|---|
| batch 업로드 성공 | `201`, `documents` 배열 반환 |
| local storage 저장 | 각 파일이 `{case_id}/{document_id}/original.ext`에 저장 |
| 원본 파일명 미사용 | 저장 경로에 원본 파일명 없음 |
| file hash 저장 | 각 문서에 `file_hash` 존재 |
| documents 테이블 저장 | 모든 문서의 `source_type=uploaded_file`, `file_path`, `file_hash`, `parsed_document_json` 저장 |
| CaseState 반영 | latest snapshot의 `CaseState.documents`에 batch 문서 모두 존재 |
| snapshot 수 | batch 성공 시 snapshot 1개만 추가 |
| GET documents | structured_json과 uploaded_file 문서 모두 조회 |
| 빈 files | `422` |
| files/document_types 개수 불일치 | `422` |
| 잘못된 document_type | `422` |
| 중복 document_type | `422` |
| 허용하지 않는 확장자 | `400` |
| 파일 크기 초과 | `413` |
| 중간 parser 실패 | API 오류, DB/CaseState/snapshot 미반영 |
| batch 업로드 문서 기반 run | `/cases/{case_id}/run` 진행 가능 |
| 기존 단일 업로드 API | 계속 통과 |

## 10. 구현 제외 사항

이번 batch 설계에서는 다음을 구현하지 않는다.

```text
부분 성공 저장
파일별 progress status
background job queue
동시 병렬 LlamaParse 호출
프론트엔드 업로드 UI
파일 다운로드/미리보기
파일 삭제 API
S3 또는 외부 object storage
같은 document_type의 front/back/page 묶음 처리
```

## 11. 완료 기준

완료 기준:

```text
여러 파일을 한 요청에서 업로드할 수 있고,
각 파일이 LlamaParse를 통해 ParsedDocument로 변환되며,
모든 파싱이 성공한 경우에만 SQLite documents와 CaseState snapshot에 한 번에 반영되고,
기존 단일 업로드와 structured JSON 입력, workflow run이 계속 동작한다.
```

검증 명령:

```powershell
pytest
python -m arc_bridge_agent.demo student
python -m arc_bridge_agent.demo foreign_worker
```
