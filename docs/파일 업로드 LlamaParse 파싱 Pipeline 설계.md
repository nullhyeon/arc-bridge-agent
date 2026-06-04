# 파일 업로드 LlamaParse 파싱 Pipeline 설계

## 1. 설계 목적

현재 FastAPI backend는 `ParsedDocument` 형태의 구조화 JSON을 입력받아 `CaseState.documents`, SQLite `documents`, `case_snapshots`에 반영한다. 이 문서는 다음 단계에서 실제 고객 문서 파일을 업로드하고, LlamaParse를 통해 `ParsedDocument`로 변환한 뒤 기존 agent workflow로 이어지게 만드는 2차 구현 범위를 정의한다.

핵심 원칙은 다음과 같다.

```text
파일 업로드 API는 새 workflow를 만들지 않는다.
파일을 ParsedDocument로 변환한 뒤 기존 structured document 저장 흐름을 재사용한다.
```

## 2. 구현 범위

| 구분 | 포함 여부 | 설명 |
|---|---:|---|
| multipart 파일 업로드 | O | 단일 파일 업로드 |
| `document_type` form field | O | Playbook 문서 타입 지정 |
| Local file storage | O | `storage/uploads/{case_id}/{document_id}/original.{ext}` |
| SHA-256 file hash | O | 파일 무결성 및 중복 추적용 |
| LlamaParse 동기 파싱 | O | 업로드 요청 안에서 즉시 파싱 |
| `ParsedDocument` 생성 | O | 기존 `LlamaParseDocumentParser` 재사용 |
| SQLite documents 저장 | O | `source_type=uploaded_file`, `file_path`, `file_hash` 저장 |
| `CaseState.documents` 반영 | O | 기존 document state와 동일하게 반영 |
| snapshot 저장 | O | 업로드/파싱 후 상태 복원 가능 |
| 문서 목록 조회 | O | 프론트 연결을 위한 `GET /cases/{case_id}/documents` |
| 여러 파일 동시 업로드 | X | v1에서는 단일 파일만 지원 |
| background parsing job | X | v1은 동기 처리 |
| parser progress 상태 | X | job queue가 없으므로 제외 |
| 파일 미리보기/다운로드 | X | v1 scope 제외 |
| 파일 삭제 | X | v1 scope 제외 |
| S3/external storage | X | local storage만 사용 |
| OCR fallback | X | LlamaParse 실패 시 명확한 오류 반환 |

## 3. API 설계

### 3.1 파일 업로드

```text
POST /cases/{case_id}/document-files
Content-Type: multipart/form-data
```

Form fields:

| 필드 | 타입 | 설명 |
|---|---|---|
| `file` | `UploadFile` | 업로드할 PDF/이미지 파일 |
| `document_type` | `str` | `passport`, `visa`, `admission_letter` 등 `DocumentType` 값 |

응답 예시:

```json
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
```

### 3.2 문서 목록 조회

```text
GET /cases/{case_id}/documents
```

응답 예시:

```json
[
  {
    "document_id": "doc-passport-a1b2c3d4",
    "case_id": "case-student-1234abcd",
    "document_type": "passport",
    "source_type": "uploaded_file",
    "file_path": "storage/uploads/case-student-1234abcd/doc-passport-a1b2c3d4/original.pdf",
    "file_hash": "sha256...",
    "parsed_document": {
      "document_id": "doc-passport-a1b2c3d4",
      "document_type": "passport",
      "fields": [],
      "raw_text_ref": "llama_parse:original.pdf"
    },
    "created_at": "2026-06-05T..."
  }
]
```

기존 구조화 JSON endpoint는 유지한다.

```text
POST /cases/{case_id}/documents
```

이 endpoint는 테스트, seed data, parser 실패 시 수동 보정 데모에 계속 유용하다.

## 4. 처리 흐름

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI
    participant S as AgentService
    participant FS as Local Storage
    participant P as LlamaParseDocumentParser
    participant DB as SQLite

    C->>API: POST /cases/{case_id}/document-files
    API->>S: upload_document_file(case_id, file, document_type)
    S->>DB: case 존재 확인
    S->>S: document_type, extension, size 검증
    S->>FS: storage/uploads/{case_id}/{document_id}/original.ext 저장
    S->>S: sha256 hash 계산
    S->>P: parse_document(file_path, document_type)
    P-->>S: ParsedDocument
    S->>DB: documents 저장
    S->>DB: CaseState.documents 반영 snapshot 저장
    API-->>C: uploaded_file metadata + parsed_document
```

## 5. Storage 설계

### 5.1 저장 경로

```text
storage/uploads/{case_id}/{document_id}/original.{ext}
```

예시:

```text
storage/uploads/case-student-1234abcd/doc-passport-a1b2c3d4/original.pdf
```

### 5.2 document_id 생성

`document_id`는 서버에서 생성한다.

```text
doc-{document_type}-{uuid8}
```

예시:

```text
doc-passport-a1b2c3d4
doc-admission-letter-d4e5f6a7
```

파일명은 신뢰하지 않는다. 원본 파일명은 v1 DB schema에 별도 컬럼이 없으므로 저장하지 않고, 저장 파일명은 `original.{ext}`로 정규화한다.

### 5.3 허용 확장자와 크기

v1 허용 확장자는 다음으로 제한한다.

| 확장자 | 용도 |
|---|---|
| `.pdf` | PDF 문서 |
| `.png` | 이미지 문서 |
| `.jpg` | 이미지 문서 |
| `.jpeg` | 이미지 문서 |

기본 파일 크기 제한은 10MB로 둔다. 제한을 넘으면 `413 Payload Too Large`로 실패시킨다.

## 6. SQLite 저장 설계

기존 `documents` 테이블은 파일 업로드 확장을 받을 수 있는 형태다.

| 컬럼 | 파일 업로드 시 값 |
|---|---|
| `document_id` | 서버 생성 id |
| `case_id` | 대상 case id |
| `document_type` | form field 값 |
| `source_type` | `uploaded_file` |
| `parsed_document_json` | LlamaParse 결과 `ParsedDocument` |
| `file_path` | local storage 경로 |
| `file_hash` | SHA-256 |
| `created_at` | 저장 시각 |

structured JSON 입력은 계속 `source_type=structured_json`, `file_path=null`, `file_hash=null`을 사용한다.

## 7. Service 설계

`AgentService.add_document()`는 현재 구조화 JSON만 저장한다. 파일 업로드 구현에서 이 메서드를 확장한다.

```text
add_document(
    case_id,
    document,
    source_type="structured_json" | "uploaded_file",
    file_path=None,
    file_hash=None,
)
```

새 메서드는 다음 책임을 가진다.

```text
upload_document_file(case_id, upload_file, document_type)
```

처리 순서:

1. case 조회
2. `DocumentType(document_type)` 검증
3. 파일 확장자와 크기 검증
4. `document_id` 생성
5. local storage 저장
6. file hash 계산
7. parser 호출
8. parser가 반환한 `ParsedDocument.document_id`를 서버 생성 `document_id`로 정규화
9. `add_document(..., source_type="uploaded_file", file_path=..., file_hash=...)` 호출
10. 업로드 응답 반환

## 8. Parser 설계

기존 parser adapter를 재사용한다.

```text
LlamaParseDocumentParser.parse_document(path, document_type) -> ParsedDocument
```

FastAPI app 생성 시 parser를 dependency로 주입 가능하게 한다.

```text
create_app(
    database_url=...,
    reasoning_client=...,
    document_parser=...
)
```

운영 기본값:

```text
document_parser = LlamaParseDocumentParser(AppConfig.from_env())
```

테스트에서는 fake parser를 주입한다.

```text
class FakeDocumentParser:
    def parse_document(self, path, document_type):
        return ParsedDocument(...)
```

이는 LLM 없는 fallback이 아니라 API 테스트 안정성을 위한 parser dependency injection이다.

## 9. 오류 처리

| 상황 | 응답 |
|---|---|
| case 없음 | `404 Not Found` |
| 잘못된 `document_type` | `422 Unprocessable Entity` |
| 파일 없음 | `422 Unprocessable Entity` |
| 허용하지 않는 확장자 | `400 Bad Request` |
| 파일 크기 초과 | `413 Payload Too Large` |
| storage 저장 실패 | `500 Internal Server Error` |
| LlamaParse API key 없음 | `500 Internal Server Error`, 설정 오류 메시지 반환 |
| LlamaParse 호출 실패 | `502 Bad Gateway`, case state는 변경하지 않음 |
| parser 결과 schema 불일치 | `500 Internal Server Error`, case state는 변경하지 않음 |

원칙:

```text
파일 저장에는 성공했지만 parser 실패가 발생한 경우,
CaseState.documents와 documents 테이블에는 반영하지 않는다.
```

즉, v1에서는 partially parsed document 상태를 만들지 않는다.

## 10. 보안/안전 기준

v1은 제출용 local backend이지만 다음 기준은 지킨다.

| 기준 | 내용 |
|---|---|
| 파일명 신뢰 금지 | 원본 파일명을 저장 경로에 사용하지 않음 |
| 경로 traversal 방지 | 서버 생성 `case_id`, `document_id`, `original.ext`만 사용 |
| 확장자 allowlist | `.pdf`, `.png`, `.jpg`, `.jpeg`만 허용 |
| 크기 제한 | 기본 10MB |
| secret 출력 금지 | `LLAMA_CLOUD_API_KEY` 로그/응답/커밋 금지 |
| 원본 파일 반환 제외 | v1에서는 다운로드/미리보기 endpoint 없음 |

## 11. 테스트 계획

필수 테스트:

| 테스트 | 기대 결과 |
|---|---|
| 파일 업로드 성공 | `201`, `source_type=uploaded_file`, `file_hash`, `file_path`, `parsed_document` 반환 |
| local storage 저장 | `storage/uploads/{case_id}/{document_id}/original.ext` 파일 존재 |
| documents 테이블 저장 | `file_path`, `file_hash`, `parsed_document_json` 저장 |
| CaseState 반영 | latest snapshot의 `CaseState.documents`에 parsed document 존재 |
| GET documents | structured JSON 문서와 uploaded file 문서 목록 반환 |
| 잘못된 document_type | `422` 반환 |
| 허용하지 않는 확장자 | `400` 반환 |
| parser 실패 | API 오류 반환, CaseState/documents table 미반영 |
| 기존 structured JSON API | 기존 테스트 계속 통과 |
| workflow run | 업로드 문서 기반으로 기존 `/run` 흐름 진행 가능 |

테스트 전략:

```text
API 테스트: FakeDocumentParser 주입
Parser integration 테스트: env가 있을 때 LlamaParseDocumentParser 직접 검증
```

## 12. 구현 지침 요약

구현 우선순위:

```text
1. pyproject.toml에 python-multipart 추가
2. `src/arc_bridge_agent/services/file_storage.py` 저장 helper 추가
3. repository.save_document가 source_type, file_path, file_hash를 받도록 확장
4. repository.list_documents(case_id) 추가
5. AgentService.add_document 확장
6. AgentService.upload_document_file 추가
7. FastAPI create_app에 document_parser 주입 추가
8. POST /cases/{case_id}/document-files 구현
9. GET /cases/{case_id}/documents 구현
10. TestClient 기반 API 테스트 추가
11. 기존 pytest와 CLI demo 회귀 검증
```

검증 명령:

```powershell
pytest
python -m arc_bridge_agent.demo student
python -m arc_bridge_agent.demo foreign_worker
```

완료 기준:

```text
업로드 파일이 local storage에 저장되고,
LlamaParse 또는 fake parser를 통해 ParsedDocument로 변환되며,
SQLite documents와 CaseState snapshot에 반영되고,
기존 agent workflow가 그 문서를 사용해 계속 실행되는 상태.
```
