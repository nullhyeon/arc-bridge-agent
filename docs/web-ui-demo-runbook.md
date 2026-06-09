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
http://127.0.0.1:5173
```

Vite proxy가 `/api` 요청을 backend로 전달한다.

## 3. Demo Path

1. `Student` playbook을 선택한다.
2. 고객정보를 확인하고 `Case 생성`을 누른다.
3. 문서 업로드/파싱 화면에서 모든 필수 문서 슬롯에 생성된 파일을 업로드한다.
4. Parse Documents와 Agent run 진행 상태를 확인한다.
5. Officer View에서 온보딩 Review Packet을 확인하고 `Approve`한다.
6. 제한계좌 발급 상태와 계좌번호, 잔액, 일일 송금한도를 확인한다.
7. Customer View의 입금/송금 화면에서 `생활비 입금`을 실행한다.
8. `송금하기` slide-over에서 등록금 송금 값을 직접 입력하고 `SUCCESS` 거래를 확인한다.
9. `송금하기` slide-over에서 보증금 송금 값을 직접 입력한다.
10. 위험 송금이 `PENDING_REVIEW`로 보류되고 2컬럼 Officer Review Console이 표시되는지 확인한다.
11. Officer View에서 위험 송금 Review Packet을 확인하고 `Approve`한다.
12. 송금이 `SUCCESS`로 바뀌고 거래내역과 잔액이 갱신되는지 확인한다.
13. Customer View의 ARC 등록 화면에서 ARC 파일을 업로드한다.
14. ARC 파싱 및 전환 심사 Agent 실행 상태를 확인한다.
15. Officer View에서 일반계좌 전환 Review Packet을 확인하고 `Approve`한다.
16. Journey Rail이 일반계좌 전환 완료 상태까지 진행되는지 확인한다.

## 4. Expected Signals

- Journey Rail이 수동 URL 변경 없이 단계별로 이동한다.
- Customer View와 Officer View가 명확히 구분된다.
- 온보딩, 위험 송금, 일반계좌 전환 단계에서 각각 Officer View가 표시된다.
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
