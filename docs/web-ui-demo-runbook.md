# Web UI Demo Runbook

## 1. Backend

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
$env:PYTHONPATH="src"
python -m arc_bridge_agent.policy ingest policy_corpus
python -m uvicorn arc_bridge_agent.api.app:app --host 127.0.0.1 --port 8000 --reload
```

FastAPI는 `http://127.0.0.1:8000`에서 실행된다. API key는 `.env`에서 읽으며, 데모 중 터미널이나 문서에 출력하지 않는다.

## 2. Frontend

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm install
npm run dev
```

Open:

```text
Customer tab: http://127.0.0.1:5173/customer
Officer tab:  http://127.0.0.1:5173/officer
```

Vite proxy가 `/api` 요청을 backend로 전달한다.

## 3. Demo Path

1. 고객 탭에서 `/customer`를 연다. 기존 active case가 있으면 `/customer/cases/{case_id}`로 복원된다.
2. `Student` playbook을 선택한다.
3. 고객정보를 확인하고 `Case 생성`을 누른다.
4. 문서 업로드/파싱 화면에서 모든 필수 문서 슬롯에 생성된 파일을 업로드한다.
5. Parse Documents와 Agent run 진행 상태를 확인한다.
6. 고객 탭이 `온보딩 심사 대기` 카드로 멈추는지 확인한다. 담당자 Review Packet은 고객 탭에 직접 표시되지 않아야 한다.
7. 담당자 탭 `/officer`를 열고 `신규` 업무함에 온보딩 심사 업무가 생성되었는지 확인한다.
8. 업무 카드를 클릭해 `/officer/cases/{case_id}/gates/{gate_id}` 상세로 들어간다.
9. 담당자 Review Packet을 확인하고 `승인`한다.
10. 담당자 화면이 `/officer?tab=completed`로 이동하고, 승인된 업무가 `완료` 탭에 남는지 확인한다.
11. 고객 탭이 polling으로 승인 결과를 반영하고 제한계좌 화면으로 이동하는지 확인한다.
12. 고객 탭의 입금/송금 화면에서 `생활비 입금`을 실행한다.
13. `송금하기` slide-over에서 등록금 송금 값을 직접 입력하고 `SUCCESS` 거래를 확인한다.
14. `송금하기` slide-over에서 보증금 송금 값을 직접 입력한다.
15. 위험 송금이 `PENDING_REVIEW`로 보류되고 고객 탭이 `송금 사전심사 대기` 상태가 되는지 확인한다.
16. 담당자 탭 `/officer`의 `신규` 업무함에서 송금 사전심사 업무를 열고 `승인`한다.
17. 고객 탭에서 송금이 `SUCCESS`로 바뀌고 거래내역과 잔액이 갱신되는지 확인한다.
18. 고객 탭의 ARC 등록 화면에서 ARC 파일을 업로드한다.
19. ARC 파싱 및 전환 심사 Agent 실행 상태를 확인한다.
20. 고객 탭이 `일반계좌 전환 심사 대기` 상태가 되는지 확인한다.
21. 담당자 탭 `/officer`에서 일반계좌 전환 업무를 열고 `승인`한다.
22. 고객 탭 Journey Rail이 완료 상태까지 진행되는지 확인한다.

## 4. Expected Signals

- Journey Rail이 고객 탭에서 단계별로 이동한다.
- Customer View와 Officer View가 URL 기준으로 분리된다.
- 고객 탭은 담당자 검토 중 대기 카드만 보여준다.
- 담당자 탭은 `신규`, `보류`, `완료` 업무함과 패킷 상세 화면을 제공한다.
- 온보딩, 위험 송금, 일반계좌 전환 단계에서 각각 담당자 업무가 `/officer`에 생성된다.
- 담당자 승인 후 업무는 신규 탭에서 사라지고 완료 탭에 남는다.
- 위험 송금은 승인 전 `PENDING_REVIEW`, 승인 후 `SUCCESS`가 된다.
- Customer View에는 항상 보이는 Agent Timeline, Evidence, Raw Event 패널이 표시되지 않는다.
- Officer View에는 심사 체인, 검토 사유, 위험 신호, 확인된 사실, RAG 정책 근거, Agent Explanation이 표시된다.
- 화면은 독립 SaaS가 아니라 JB Bank host workspace 안에 들어간 agent runtime처럼 보인다.

## 5. Verification Commands

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
pytest -q

cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm test
npm run build
```
