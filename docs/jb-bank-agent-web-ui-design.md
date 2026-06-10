# JB Bank Agent Web UI Design

작성일: 2026-06-08

상태: 설계 확정 초안

## 1. 목표

이 문서는 Arc Bridge Agent backend 위에 붙일 1차 Web UI의 제품/화면 설계를 정리한다.

프론트엔드는 단순 API 테스트 콘솔이 아니라, JB은행 사이트나 앱 안에 Agent Runtime이 그대로 삽입될 수 있다는 인상을 주는 데모 운영 화면이어야 한다. 사용자는 하나의 케이스 워크스페이스에서 외국인 고객의 금융 여정을 따라가며, Agent가 문서, 규정, 거래 위험, 담당자 검토 지점을 어떻게 연결하는지 확인한다.

1차 구현은 React + Vite + TypeScript로 진행한다. Backend는 현재 구현된 FastAPI + SQLite + Agent Graph + Mock Banking API를 사용한다.

## 2. 핵심 방향

최종 선택안은 Single Journey Workspace이다.

대안으로 검토한 구조는 다음과 같다.

| 접근안 | 장점 | 단점 | 결론 |
|---|---|---|---|
| Single Journey Workspace | 금융 여정과 Agent 개입 지점이 한 화면에서 이어진다. 발표 흐름이 자연스럽다. | 화면 상태 관리가 중요하다. | 채택 |
| Role-Based Dashboard | Customer, Officer, Banking 역할 구분이 명확하다. | 탭 이동이 많아 여정성이 약해진다. | 미채택 |
| Scripted Demo Console | 발표 안정성이 높다. | 실제 제품보다 데모 리모컨처럼 보일 수 있다. | 미채택 |

채택 구조:

```text
Top Bar
→ Playbook Selector + Case Status + Account Status

Journey Rail
→ 고객정보 → 문서 업로드/파싱 → 온보딩 심사 → 제한계좌 발급
→ 입금/송금 → 송금 사전심사 → ARC 등록 → 일반계좌 전환

Main Workspace
→ 현재 단계의 Customer View 또는 Officer View

Right Inspector
→ Agent Timeline + 선택된 단계의 근거
```

## 3. 사용자 여정

1차 데모는 happy path만 보여준다. 파싱 실패, 문서 누락, API 오류 화면은 구현 내부에서 최소 처리하되 발표 흐름에는 노출하지 않는다.

확정된 end-to-end 흐름:

1. Playbook을 선택한다.
2. 고객정보를 직접 입력한다.
3. Playbook 기반 문서 슬롯에 파일을 업로드한다.
4. 업로드 완료 후 자동 파싱과 Agent 실행이 시작된다.
5. 온보딩 Human Gate가 생성된다.
6. Officer View에서 담당자가 온보딩 Review Packet을 확인하고 Approve한다.
7. 제한계좌가 발급된다.
8. 고객이 생활비 입금을 실행한다.
9. 고객이 정상 등록금 송금을 실행한다.
10. 고객이 위험 보증금 송금을 실행한다.
11. Agent가 송금 사전심사에서 위험 송금을 PENDING_REVIEW로 보류한다.
12. Officer View에서 담당자가 위험 송금 Review Packet을 확인하고 Approve한다.
13. 송금이 SUCCESS 처리된다.
14. Customer View에서 고객이 ARC 파일을 업로드한다.
15. ARC 파싱 진행 상태를 Customer View에서 확인한다.
16. Agent가 ARC 정보와 기존 고객정보, 여권, 온보딩 이력을 비교한다.
17. 일반계좌 전환 Human Gate가 생성된다.
18. Officer View에서 담당자가 전환 Review Packet을 확인하고 Approve한다.
19. 일반계좌 발급이 완료된다.

거래 범위는 입금과 송금만 포함한다. 입금은 항상 정상 성공으로 처리하고, 송금은 실행 직전 Agent 사전심사를 거친다.

## 4. 역할 경계

하나의 Journey Workspace 안에서 Customer View와 Officer View를 전환해 보여주되, 역할별 책임은 명확히 분리한다.

### Customer View

- 고객정보 입력
- 초기 문서 업로드
- 문서 파싱 진행 확인
- 제한계좌 상태 확인
- 입금/송금 입력
- ARC 파일 업로드
- ARC 파싱 진행 확인

### Officer View

- 온보딩 Review Packet 확인 및 승인
- 위험 송금 Review Packet 확인 및 승인
- ARC 파싱 결과 확인
- 기존 고객정보, 여권, 온보딩 이력과 ARC 정보의 비교 결과 확인
- 일반계좌 전환 Review Packet 확인 및 승인

담당자 검토 버튼은 다음 우선순위로 둔다.

```text
Primary: Approve
Secondary: Request Supplement
Secondary: Reject
```

발표 흐름은 Approve 중심으로 진행하지만, 보조 버튼을 배치해 실제 금융 심사 콘솔처럼 보이게 한다.

## 5. 주요 화면 컴포넌트

### Case Setup Panel

Customer View에 표시한다. Playbook 선택 후 고객정보를 직접 입력한다.

지원 Playbook:

- Student
- Foreign Worker

Playbook 선택에 따라 고객 입력 필드 일부, 필수 문서 슬롯, Review Packet 제목, Policy Evidence 참조 규정이 달라진다.

### Document Checklist Upload

Customer View에 표시한다. Playbook 기반 문서 슬롯형 업로드를 사용한다.

문서 슬롯 상태:

```text
Empty
Uploaded
Parsed
```

1차 데모에서는 Failed, Missing 상태를 화면에 노출하지 않는다.

### Parsing & Agent Progress

문서 업로드 후 자동으로 진행된다. 중앙 영역에는 Parse Documents 진행률을 표시하고, 우측 Agent Timeline에는 파싱, 구조화, Rule 평가, Policy RAG, Human Gate 생성 과정을 순서대로 표시한다.

### Officer View / Review Panel

온보딩 심사, 위험 송금 사전심사, 일반계좌 전환 심사에서 중앙 영역으로 표시한다.

패널 구성:

- Review Packet summary
- Rule findings
- Policy RAG 근거
- LLM summary
- 담당자 결정 버튼

### Limited Account & Banking Panel

Customer View에 표시한다. 제한계좌 발급 후 계좌번호, 상태, 잔액, 일일 송금한도를 보여준다.

거래 입력 방식:

- 프리셋 거래 버튼
- 수정 가능한 입력폼

프리셋:

- 생활비 입금
- 정상 등록금 송금
- 위험 보증금 송금

거래 결과:

```text
입금: SUCCESS
정상 송금: SUCCESS
위험 송금: PENDING_REVIEW → Officer View
```

### ARC Upload & Conversion Review

ARC 단계는 Customer View와 Officer View로 분리한다.

Customer View:

- ARC 파일 업로드
- ARC 파싱 진행 확인

Agent:

- ARC 정보 구조화
- 기존 고객정보, 여권, 온보딩 이력과 비교
- 일반계좌 전환 Review Packet 생성

Officer View:

- ARC 파싱 결과 확인
- 비교 결과와 근거 확인
- 일반계좌 전환 승인

### Right Inspector

우측 보조 영역은 Agent Timeline 중심으로 구성한다.

상단:

- Case created
- Documents parsed
- Rule evaluated
- Policy RAG retrieved
- Officer gate created
- Decision submitted
- Banking status updated
- ARC parsed
- Account converted

하단:

- Rule Result
- Risk Signals
- Policy References
- LLM Summary
- Audit Event

Timeline 항목을 선택하면 하단 근거 영역이 해당 단계 기준으로 바뀐다.

## 6. API 연동과 상태 흐름

프론트는 React 상태로 case, account, transactions, gates, timeline을 관리한다.

주요 API:

| 목적 | API |
|---|---|
| Case 생성 | `POST /cases` |
| 문서 업로드 | `POST /cases/{case_id}/document-files/batch` |
| Agent 실행 | `POST /cases/{case_id}/run` |
| Case 조회 | `GET /cases/{case_id}` |
| Gate 조회 | `GET /cases/{case_id}/gates` |
| Audit 조회 | `GET /cases/{case_id}/audit-events` |
| 담당자 결정 제출 | `POST /cases/{case_id}/gates/{gate_id}/decisions` |
| 제한계좌 발급 | `POST /banking/cases/{case_id}/limited-account` |
| 입금 | `POST /banking/accounts/{account_id}/deposits` |
| 송금 사전심사/실행 | `POST /banking/accounts/{account_id}/transfers` |
| 계좌 조회 | `GET /banking/accounts/{account_id}` |
| 거래내역 조회 | `GET /banking/accounts/{account_id}/transactions` |

자동 실행은 backend가 완전 자율 background job으로 도는 구조가 아니라, 사용자 액션 이후 UI가 다음 backend step을 자동 호출하는 방식으로 설계한다.

```text
문서 업로드 완료
→ UI가 /run 호출
→ Human Gate에서 멈춤

담당자 Approve
→ UI가 decision API 호출
→ 다음 단계에 필요한 banking API 또는 /run 호출
→ 다음 Human Gate 또는 완료 상태에서 멈춤
```

ARC 업로드는 기존 문서 업로드 API를 재사용하고 `document_type=arc`로 전송한다. 업로드 후 UI가 `/run`을 호출해 일반계좌 전환 Review Packet 생성까지 진행한다.

## 7. JB Bank Native Theme

시각 방향은 일반 SaaS 콘솔이 아니라 JB Bank Native Runtime이다.

목표:

- JB은행 사이트나 앱 안에 Agent Runtime이 자연스럽게 들어간 것처럼 보이게 한다.
- 별도 AI 브랜드를 만들지 않고, JB은행 금융 업무 화면의 확장 모듈처럼 표현한다.
- 발표자가 “기존 은행 앱/사이트에 붙일 수 있는 Agent Layer”라고 설명하기 쉽게 한다.
- 데모 화면에 노출되는 은행명은 `JB은행`을 사용한다. 공식 참고 자료 출처를 설명할 때만 `전북은행` 명칭을 사용할 수 있다.
- 첫 화면은 Agent Runtime 자체가 아니라 JB은행 사이트의 서비스 허브처럼 보이게 하고, 그 안의 `외국인 금융정착` 메뉴에서 Runtime으로 진입한다.

테마 기준:

- 밝은 은행 업무 화면
- 짙은 남색/블루 계열 primary
- 흰색 surface와 연한 회색 구획
- 위험/검토 상태는 절제된 amber
- 승인/완료는 green
- 거절/차단은 red를 보조적으로만 사용
- 버튼, 탭, 상태 badge, Journey Rail에 JB blue/navy 계열 적용

디자인 원칙:

- 큰 hero, 마케팅식 카드 그리드, 장식적 gradient를 사용하지 않는다.
- 실제 은행 내부 운영 콘솔처럼 조밀하고 명확하게 만든다.
- Agent는 튀는 AI 제품이 아니라 기존 뱅킹 업무 안에 들어온 판단 레이어처럼 보이게 한다.
- 공식 로고나 CI 자산을 사용할 경우 형태와 색상을 임의 변경하지 않는다.
- 사이트맵 메뉴는 `My뱅킹`, `조회`, `이체`, `세금/공과금`, `예금`, `대출`, `외환` 같은 은행 업무 카테고리와 함께 보여준다.
- Runtime 진입 후 큰 제목은 `외국인 금융정착` 또는 `유학생 금융지원`으로 두고, `Agent Runtime`은 보조 설명으로 낮춘다.

참조:

- 전북은행 공식 홈페이지: https://www.jbbank.co.kr/MAIN.act
- JB금융그룹 CI 소개: https://www.jbfg.com/group-evacuation/ci/contentsid/60/index.do

구현 단계에서는 공식 화면과 CI 기준을 참고해 색상 토큰을 추출하고, 임의로 변형한 로고를 만들지 않는다.

## 8. 구현 포함 범위

1차 프론트 구현에 포함한다.

- React + Vite + TypeScript 프론트엔드 생성
- FastAPI backend 연동
- Playbook selector
- 고객정보 직접 입력
- Playbook 기반 문서 슬롯 업로드
- 업로드 후 자동 파싱 및 자동 Agent 실행 진행 표시
- 온보딩 Officer Review 승인
- 제한계좌 발급
- 생활비 입금
- 정상 등록금 송금
- 위험 보증금 송금
- 위험 송금 PENDING_REVIEW 표시
- 위험 송금 Officer Review 승인
- ARC 업로드 및 파싱 진행
- 일반계좌 전환 Review Packet
- 일반계좌 전환 Officer Review 승인
- Agent Timeline 및 Policy Evidence inspector

## 9. 제외 범위

1차 프론트 구현에서 제외한다.

- 실제 은행 API
- 인증, 권한, 로그인
- 실제 운영용 DB migration
- 모바일 최적화
- 파싱 실패/문서 누락 데모 화면
- 고객 메시지 발송 채널
- Policy corpus admin UI
- 실시간 WebSocket progress

진행 상태는 polling 또는 단계별 API 호출 결과로 갱신한다.

## 10. 테스트와 데모 검증

완료 기준은 기능 구현 자체보다 발표 흐름이 끊기지 않는 것이다.

기능 검증:

- 프론트 빌드 성공
- FastAPI 서버와 API 연동 성공
- 문서 업로드 API 호출 성공
- 자동 `/run` 호출 후 Human Gate 생성 확인
- Officer Approve 후 다음 단계 진행 확인
- 제한계좌 발급 확인
- 입금 후 잔액 증가 확인
- 정상 송금 SUCCESS 확인
- 위험 송금 PENDING_REVIEW 확인
- 위험 송금 승인 후 SUCCESS 및 잔액 차감 확인
- ARC 업로드 후 일반계좌 전환 Gate 생성 확인
- 일반계좌 전환 승인 후 completed 확인

시각 검증:

- Journey Rail에서 현재 단계가 명확히 보이는지 확인한다.
- Customer View와 Officer View가 헷갈리지 않는지 확인한다.
- Agent Timeline이 각 단계와 동기화되는지 확인한다.
- Policy Evidence가 너무 길거나 산만하지 않은지 확인한다.
- JB Bank Native Theme가 JB은행 host UI처럼 느껴지는지 확인한다.
- 발표용 데스크톱 화면에서 텍스트가 겹치지 않는지 확인한다.

구현 완료 후에는 dev server를 실행하고 브라우저에서 전체 demo path를 한 번 끝까지 진행한다.

## 11. 다음 단계

이 설계가 승인되면 별도 구현 계획 문서를 작성한 뒤 프론트엔드 구현을 시작한다. 구현 계획은 기능 단위로 나누고, backend API contract와 화면 상태 전이를 함께 검증하는 순서로 작성한다.
