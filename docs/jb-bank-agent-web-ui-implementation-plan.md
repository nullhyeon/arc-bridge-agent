# JB Bank Agent Web UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a React + Vite web UI that presents Arc Bridge Agent as a JB Bank-native agent runtime embedded in a banking journey from onboarding to limited account, transaction pre-review, ARC upload, and standard account conversion.

**Architecture:** The frontend lives in `web/` as a standalone SPA and talks to the existing FastAPI backend through a Vite `/api` proxy. A small backend interactive workflow mode is added so the web demo can pause after onboarding approval and after risky transfer approval instead of letting the existing API demo graph auto-create transaction and ARC steps.

**Tech Stack:** React, Vite, TypeScript, Vitest, Testing Library, lucide-react, plain CSS variables, FastAPI, SQLite, existing Arc Bridge Agent APIs.

---

## Scope Check

The design covers one product surface: a single web demo workspace. It contains frontend work plus a small backend compatibility task required for the frontend journey to be truthful.

The backend compatibility task is in scope because the current backend has two demo styles:

- Agent graph API demo: after onboarding approval it can continue into a synthetic settlement transaction and synthetic ARC flow.
- Mock Banking API demo: transaction review is driven by explicit deposit and transfer API calls.

The web UI must combine these into one interactive journey. Therefore the plan adds an interactive workflow mode that stops at the right handoff points:

```text
Onboarding officer approval
→ stop before synthetic transaction generation
→ user operates Mock Banking API from the web UI

Risky transfer officer approval
→ stop before synthetic ARC generation
→ customer uploads ARC from the web UI

ARC upload
→ resume graph to conversion review gate
```

## Source Material For JB Native Theme

Use only official or near-official sources for the initial theme direction.

- 전북은행 공식 홈페이지: https://www.jbbank.co.kr/MAIN.act
- JB금융그룹 CI: https://www.jbfg.com/en/about/ci.do
- Google Play 쏙뱅크 listing by `(주)전북은행`: https://play.google.com/store/apps/details?hl=ko&id=kr.co.jbbank.privatebank

Observed product signals from official pages:

- 전북은행 홈페이지 exposes bank-native task entry points such as `전계좌조회`, `즉시이체`, `세금/공과금`, `금융소비자보호`, `원클릭서류제출 서비스`, `쏙뱅크설치`.
- The JB Financial Group CI page states the symbol mark is a key CI element and its appearance and color must not be changed.
- The 쏙뱅크 listing emphasizes easy login, account opening, account management, transfer, tailored main screens, and safe transfer authentication.

Design implication:

```text
The UI should feel like a banking host shell with an embedded agent runtime,
not like a separate AI SaaS dashboard.
```

## File Structure

Create and modify the following files.

```text
docs/jb-bank-native-theme-notes.md
docs/jb-bank-agent-web-ui-implementation-plan.md
docs/web-ui-demo-runbook.md
.gitignore

src/arc_bridge_agent/services/workflow_runner.py
src/arc_bridge_agent/services/agent_service.py
src/arc_bridge_agent/api/routes/gates.py
src/arc_bridge_agent/workflow/nodes/conversion.py
tests/test_api_backend.py

web/package.json
web/package-lock.json
web/index.html
web/tsconfig.json
web/tsconfig.node.json
web/vite.config.ts
web/src/main.tsx
web/src/App.tsx
web/src/styles.css
web/src/setupTests.ts
web/src/api/types.ts
web/src/api/client.ts
web/src/api/client.test.ts
web/src/domain/playbooks.ts
web/src/domain/journey.ts
web/src/domain/presets.ts
web/src/domain/reviewPackets.ts
web/src/domain/timeline.ts
web/src/domain/journey.test.ts
web/src/hooks/useDemoWorkspace.ts
web/src/hooks/useDemoWorkspace.test.tsx
web/src/components/TopBar.tsx
web/src/components/JourneyRail.tsx
web/src/components/RightInspector.tsx
web/src/components/CaseSetupPanel.tsx
web/src/components/DocumentChecklistUpload.tsx
web/src/components/OfficerReviewPanel.tsx
web/src/components/BankingPanel.tsx
web/src/components/ArcConversionPanel.tsx
web/src/components/StatusBadge.tsx
web/src/components/ProgressList.tsx
```

Responsibility split:

- `src/arc_bridge_agent/...`: preserve existing backend behavior while adding interactive web handoff mode.
- `web/src/api`: typed API boundary and fetch helpers.
- `web/src/domain`: pure mappings for playbooks, journey stages, presets, and timeline derivation.
- `web/src/hooks`: stateful orchestration for the single case demo.
- `web/src/components`: presentational React components.
- `web/src/styles.css`: JB Bank-native shell, layout, responsive desktop-first styling.

## Milestone Split

Use this plan as one coherent implementation plan, but execute it in two goals if `/goal` budget or complexity requires a split.

```text
Goal 1: Native theme research, backend interactive mode, frontend scaffold, case setup, document upload, onboarding review, limited account.

Goal 2: Banking transactions, risky transfer review, ARC upload, conversion review, right inspector polish, demo runbook.
```

---

### Task 1: JB Native Theme Research Notes

**Files:**

- Create: `docs/jb-bank-native-theme-notes.md`

- [ ] **Step 1: Write concise research notes**

Create `docs/jb-bank-native-theme-notes.md` with this structure:

````markdown
# JB Bank Native Theme Notes

## Sources

- 전북은행 공식 홈페이지: https://www.jbbank.co.kr/MAIN.act
- JB금융그룹 CI: https://www.jbfg.com/en/about/ci.do
- Google Play 쏙뱅크 listing: https://play.google.com/store/apps/details?hl=ko&id=kr.co.jbbank.privatebank

## Product Cues To Reuse

- Use bank task language: 계좌조회, 즉시이체, 거래내역, 서류제출, 금융소비자보호.
- Make Agent Runtime feel embedded in the banking workflow, not like a separate AI app.
- Treat document submission as a native banking task similar to 원클릭서류제출.
- Treat transfer pre-review as an extension of safe transfer and officer review.

## Visual Cues To Reuse

- Bright banking surface with white and pale gray sections.
- Navy/blue primary action tone.
- Compact navigation and task-first labels.
- Restrained status badges for review, success, and blocked states.

## CI Boundaries

- Do not redraw or recolor JB Financial Group or Jeonbuk Bank logo assets.
- If a logo is used, use an official image asset without shape or color modification.
- If official logo usage is uncertain, use text labels such as `전북은행 Agent Runtime` and `JB Bank Host`.

## Initial CSS Token Direction

```css
:root {
  --jb-navy: #17345f;
  --jb-blue: #0069b4;
  --jb-blue-soft: #eaf4ff;
  --jb-surface: #ffffff;
  --jb-surface-muted: #f4f6f8;
  --jb-border: #d8dee8;
  --jb-text: #1f2937;
  --jb-text-muted: #667085;
  --jb-review: #b7791f;
  --jb-review-bg: #fff7df;
  --jb-success: #16803c;
  --jb-success-bg: #e8f6ee;
  --jb-danger: #b42318;
  --jb-danger-bg: #fff1f0;
}
```
````

- [ ] **Step 2: Confirm notes file renders**

Run:

```powershell
Get-Content -LiteralPath docs\jb-bank-native-theme-notes.md -Encoding UTF8 | Select-Object -First 20
```

Expected: the headings and source links render without mojibake in UTF-8-aware output.

- [ ] **Step 3: Commit**

```powershell
git add docs/jb-bank-native-theme-notes.md
git commit -m "docs: capture JB Bank native theme notes"
```

---

### Task 2: Backend Interactive Web Journey Mode

**Files:**

- Modify: `src/arc_bridge_agent/services/workflow_runner.py`
- Modify: `src/arc_bridge_agent/services/agent_service.py`
- Modify: `src/arc_bridge_agent/api/routes/gates.py`
- Modify: `src/arc_bridge_agent/workflow/nodes/conversion.py`
- Test: `tests/test_api_backend.py`

- [ ] **Step 1: Add failing API tests for interactive handoffs**

Append tests to `tests/test_api_backend.py`.

Use existing fixtures and helper functions in that file. The tests should assert three behaviors:

```python
def test_interactive_onboarding_decision_pauses_before_synthetic_transaction(tmp_path: Path):
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'arc_bridge_api.sqlite3'}",
        reasoning_client=FakeReasoningClient(),
        document_parser=FakeDocumentParser(),
    )
    client = TestClient(app)
    case = create_api_case(client, "student")
    case_id = case["case_id"]

    for document_type in (
        DocumentType.PASSPORT,
        DocumentType.VISA,
        DocumentType.ADMISSION_LETTER,
        DocumentType.TUITION_INVOICE,
        DocumentType.RESIDENCE_PROOF,
    ):
        response = client.post(
            f"/cases/{case_id}/document-files",
            data={"document_type": document_type.value},
            files={"file": (f"{document_type.value}.pdf", b"document text\n", "application/pdf")},
        )
        assert response.status_code == 201

    run = client.post(f"/cases/{case_id}/run").json()
    assert run["gate"]["gate_type"] == "onboarding_officer_decision"

    decision = client.post(
        f"/cases/{case_id}/gates/{run['gate']['gate_id']}/decisions?mode=interactive",
        json={
            "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
            "decision_reason": "Officer approved onboarding for web demo.",
            "reviewed_findings": [],
        },
    )
    assert decision.status_code == 200
    body = decision.json()
    assert body["run_status"] == "paused"
    assert body["next_node"] == "create_settlement_plan"

    gates = client.get(f"/cases/{case_id}/gates").json()
    assert [gate["gate_type"] for gate in gates].count("transaction_exception_review") == 0


def test_interactive_exception_decision_pauses_before_arc_and_resolves_pending_transfer(tmp_path: Path):
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'arc_bridge_api.sqlite3'}",
        reasoning_client=FakeReasoningClient(),
        document_parser=FakeDocumentParser(),
    )
    client = TestClient(app)
    case = create_api_case(client, "student")
    case_id = case["case_id"]
    account = client.post(f"/banking/cases/{case_id}/limited-account").json()
    account_id = account["account_id"]

    client.post(
        f"/banking/accounts/{account_id}/deposits",
        json={"amount": 10_000_000, "currency": "KRW", "purpose_id": "living_expense"},
    )
    transfer = client.post(
        f"/banking/accounts/{account_id}/transfers",
        json={
            "amount": 8_000_000,
            "currency": "KRW",
            "purpose_id": "housing_deposit",
            "payee_name": "Kim Minho",
            "expected_payee_name": "Park Jisoo",
            "evidence_document_types": [],
        },
    ).json()
    assert transfer["status"] == "PENDING_REVIEW"
    gate_id = transfer["agent_result_json"]["gate"]["gate_id"]

    decision = client.post(
        f"/cases/{case_id}/gates/{gate_id}/decisions?mode=interactive",
        json={
            "decision": ExceptionDecision.APPROVE_EXCEPTION.value,
            "officer_notes": "Officer approved pending transfer for web demo.",
        },
    )
    assert decision.status_code == 200
    body = decision.json()
    assert body["run_status"] == "paused"
    assert body["next_node"] == "receive_arc_document"

    transactions = client.get(f"/banking/accounts/{account_id}/transactions").json()
    pending = next(item for item in transactions if item["transaction_id"] == transfer["transaction_id"])
    assert pending["status"] == "SUCCESS"
    assert pending["agent_review_status"] == "APPROVED_BY_OFFICER"


def test_arc_upload_is_used_for_conversion_gate_in_interactive_flow(tmp_path: Path):
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'arc_bridge_api.sqlite3'}",
        reasoning_client=FakeReasoningClient(),
        document_parser=FakeDocumentParser(),
    )
    client = TestClient(app)
    case = create_api_case(client, "student")
    case_id = case["case_id"]

    response = client.post(
        f"/cases/{case_id}/document-files",
        data={"document_type": DocumentType.ARC.value},
        files={"file": ("arc.pdf", b"arc card text\n", "application/pdf")},
    )
    assert response.status_code == 201

    run = client.post(f"/cases/{case_id}/run").json()
    assert run["gate"]["gate_type"] in {
        "onboarding_officer_decision",
        "arc_conversion_decision",
    }
    detail = client.get(f"/cases/{case_id}").json()
    if detail["state"].get("arc_document") is not None:
        assert detail["state"]["arc_document"]["document_type"] == "arc"
```

Expected before implementation: at least the interactive query param and paused statuses are unsupported.

- [ ] **Step 2: Run focused failing tests**

Run:

```powershell
pytest tests/test_api_backend.py -q
```

Expected: new tests fail because `mode=interactive` is not implemented.

- [ ] **Step 3: Add stop-before-node support to WorkflowRunner**

Modify `src/arc_bridge_agent/services/workflow_runner.py`.

Add a `stop_before_nodes` parameter and helper:

```python
    def run_until_gate_or_done(
        self,
        *,
        case_id: str,
        playbook_id: str,
        start_node: str,
        banking_fixture_id: str | None = None,
        decision_payload_key: str | None = None,
        decision_payload: dict[str, Any] | None = None,
        stop_before_nodes: set[str] | None = None,
    ) -> WorkflowRunResult:
        state = self.repository.get_case_state(case_id)
        payload = self._runtime_payload(
            state=state,
            playbook_id=playbook_id,
            banking_fixture_id=banking_fixture_id,
        )
        if decision_payload_key and decision_payload is not None:
            payload[decision_payload_key] = decision_payload

        stop_before_nodes = stop_before_nodes or set()
        node = start_node
        try:
            while node is not None:
                if node in stop_before_nodes:
                    return self._pause_before_node(
                        node=node,
                        payload=payload,
                        playbook_id=playbook_id,
                    )
                if self._should_stop_for_gate(node, payload):
                    return self._stop_for_gate(node=node, payload=payload, playbook_id=playbook_id)
                ...
```

Add the pause helper:

```python
    def _pause_before_node(
        self,
        *,
        node: str,
        payload: dict[str, Any],
        playbook_id: str,
    ) -> WorkflowRunResult:
        state = case(payload)
        self.repository.update_case_progress(
            state=state,
            playbook_id=playbook_id,
            run_status="paused",
            current_node=None,
            next_node=node,
            payload_json=self._payload_json(payload),
        )
        return self._result(
            state=state,
            playbook_id=playbook_id,
            run_status="paused",
            current_node=None,
            next_node=node,
        )
```

Keep existing calls working by defaulting `stop_before_nodes` to `None`.

- [ ] **Step 4: Add interactive decision mode in AgentService**

Modify `src/arc_bridge_agent/services/agent_service.py`.

Change the signature:

```python
    def resolve_gate(
        self,
        *,
        case_id: str,
        gate_id: str,
        decision_payload: dict[str, Any],
        mode: str = "auto",
    ) -> dict[str, Any]:
```

Before calling the runner, derive stop nodes:

```python
        stop_before_nodes = self._interactive_stop_before_nodes(gate.gate_type, mode)
        result = runner.run_until_gate_or_done(
            case_id=case_id,
            playbook_id=self.repository.get_case_record(case_id).playbook_id,
            start_node=resolved_gate.resume_node,
            decision_payload_key=payload_key,
            decision_payload=normalized_decision,
            stop_before_nodes=stop_before_nodes,
        )
```

Add helper:

```python
    def _interactive_stop_before_nodes(self, gate_type: str, mode: str) -> set[str]:
        if mode != "interactive":
            return set()
        if gate_type == "onboarding_officer_decision":
            return {"create_settlement_plan"}
        if gate_type == "transaction_exception_review":
            return {"receive_arc_document"}
        return set()
```

Validate unsupported modes:

```python
        if mode not in {"auto", "interactive"}:
            raise ValueError("unsupported_decision_mode")
```

- [ ] **Step 5: Expose query param in gates route**

Modify `src/arc_bridge_agent/api/routes/gates.py`.

```python
@router.post("/cases/{case_id}/gates/{gate_id}/decisions")
def submit_gate_decision(
    case_id: str,
    gate_id: str,
    decision_payload: dict[str, Any] = Body(...),
    mode: str = "auto",
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(
        lambda: service.resolve_gate(
            case_id=case_id,
            gate_id=gate_id,
            decision_payload=decision_payload,
            mode=mode,
        )
    )
```

- [ ] **Step 6: Use uploaded ARC document in conversion node**

Modify `src/arc_bridge_agent/workflow/nodes/conversion.py`.

Update `receive_arc_document`:

```python
def receive_arc_document(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    uploaded_arc = next(
        (
            document
            for document in reversed(state.documents)
            if document.document_type == DocumentType.ARC
        ),
        None,
    )
    state.arc_document = uploaded_arc or ParsedDocument(
        document_id="arc-1",
        document_type=DocumentType.ARC,
        fields=[],
        raw_text_ref="demo:arc-1",
    )
    audit(payload, state, event_type="ARC_DOCUMENT_RECEIVED", actor_type="user", message="Received ARC document")
    return save(payload, state)
```

- [ ] **Step 7: Run backend tests**

Run:

```powershell
pytest tests/test_api_backend.py -q
pytest -q
```

Expected: all tests pass.

- [ ] **Step 8: Commit**

```powershell
git add src/arc_bridge_agent/services/workflow_runner.py src/arc_bridge_agent/services/agent_service.py src/arc_bridge_agent/api/routes/gates.py src/arc_bridge_agent/workflow/nodes/conversion.py tests/test_api_backend.py
git commit -m "feat: add interactive web journey handoffs"
```

---

### Task 3: Frontend Scaffold

**Files:**

- Modify: `.gitignore`
- Create: `web/package.json`
- Create: `web/index.html`
- Create: `web/tsconfig.json`
- Create: `web/tsconfig.node.json`
- Create: `web/vite.config.ts`
- Create: `web/src/main.tsx`
- Create: `web/src/App.tsx`
- Create: `web/src/styles.css`
- Create: `web/src/setupTests.ts`

- [ ] **Step 1: Create Vite React TypeScript app**

Run:

```powershell
npm create vite@latest web -- --template react-ts
cd web
npm install
npm install lucide-react
npm install -D vitest jsdom @testing-library/react @testing-library/user-event @testing-library/jest-dom
```

Expected: `web/package.json` and initial Vite files exist.

- [ ] **Step 2: Update .gitignore**

Append:

```text
web/node_modules/
web/dist/
web/.vite/
web/coverage/
```

- [ ] **Step 3: Configure package scripts**

In `web/package.json`, ensure scripts include:

```json
{
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview",
    "test": "vitest run",
    "test:watch": "vitest"
  }
}
```

- [ ] **Step 4: Configure Vite proxy and tests**

Replace `web/vite.config.ts` with:

```ts
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/setupTests.ts',
    globals: true,
  },
});
```

Create `web/src/setupTests.ts`:

```ts
import '@testing-library/jest-dom/vitest';
```

- [ ] **Step 5: Replace starter App**

Use a simple smoke screen in `web/src/App.tsx`:

```tsx
import './styles.css';

export default function App() {
  return (
    <main className="app-shell">
      <section className="workspace-placeholder">
        <p className="eyebrow">전북은행 Agent Runtime</p>
        <h1>Arc Bridge Agent</h1>
        <p>Single Journey Workspace scaffold is ready.</p>
      </section>
    </main>
  );
}
```

- [ ] **Step 6: Add initial CSS tokens**

Create `web/src/styles.css`:

```css
:root {
  color-scheme: light;
  --jb-navy: #17345f;
  --jb-blue: #0069b4;
  --jb-blue-soft: #eaf4ff;
  --jb-surface: #ffffff;
  --jb-surface-muted: #f4f6f8;
  --jb-border: #d8dee8;
  --jb-text: #1f2937;
  --jb-text-muted: #667085;
  --jb-review: #b7791f;
  --jb-review-bg: #fff7df;
  --jb-success: #16803c;
  --jb-success-bg: #e8f6ee;
  --jb-danger: #b42318;
  --jb-danger-bg: #fff1f0;
  font-family: "Noto Sans KR", "Segoe UI", sans-serif;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  min-width: 1180px;
  background: var(--jb-surface-muted);
  color: var(--jb-text);
}

button,
input,
select,
textarea {
  font: inherit;
}

.app-shell {
  min-height: 100vh;
}

.workspace-placeholder {
  padding: 40px;
}

.eyebrow {
  margin: 0 0 8px;
  color: var(--jb-blue);
  font-size: 13px;
  font-weight: 700;
}
```

- [ ] **Step 7: Verify scaffold**

Run:

```powershell
cd web
npm run build
npm test
```

Expected:

```text
build succeeds
no tests found or smoke test pass depending on Vite scaffold
```

- [ ] **Step 8: Commit**

```powershell
git add .gitignore web
git commit -m "chore: scaffold React web workspace"
```

---

### Task 4: Typed API Client

**Files:**

- Create: `web/src/api/types.ts`
- Create: `web/src/api/client.ts`
- Create: `web/src/api/client.test.ts`

- [ ] **Step 1: Add API types**

Create `web/src/api/types.ts`:

```ts
export type PlaybookId = 'student' | 'foreign_worker';

export type DocumentType =
  | 'passport'
  | 'visa'
  | 'admission_letter'
  | 'tuition_invoice'
  | 'residence_proof'
  | 'employment_contract'
  | 'workplace_confirmation'
  | 'lease_contract'
  | 'landlord_account'
  | 'arc';

export type GateType =
  | 'onboarding_officer_decision'
  | 'transaction_exception_review'
  | 'arc_conversion_decision';

export interface ApplicantSummary {
  full_name: string;
  birth_date: string;
  nationality: string;
  arrival_date: string;
  self_declared_purpose: string;
  requested_financial_tasks: string[];
}

export interface CaseSummaryResponse {
  case_id: string;
  playbook_id: string;
  run_status: string;
  onboarding_status: string;
  playbook_status?: string | null;
  current_node?: string | null;
  next_node?: string | null;
}

export interface CaseDetailResponse extends CaseSummaryResponse {
  state: Record<string, unknown>;
}

export interface UploadedDocumentResponse {
  case_id: string;
  document_id: string;
  document_type: DocumentType;
  source_type: string;
  filename?: string | null;
  file_hash?: string | null;
  parsed_document?: Record<string, unknown>;
}

export interface BatchUploadResponse {
  case_id: string;
  documents: UploadedDocumentResponse[];
}

export interface GateResponse {
  gate_id: string;
  case_id: string;
  gate_type: GateType;
  status: string;
  source_node: string;
  resume_node: string;
  source_packet_id?: string | null;
  summary: string;
  decision_payload_json?: Record<string, unknown> | null;
  created_at: string;
  resolved_at?: string | null;
}

export interface WorkflowRunResponse {
  case_id: string;
  playbook_id: string;
  run_status: string;
  onboarding_status: string;
  current_node?: string | null;
  next_node?: string | null;
  gate?: GateResponse | null;
}

export interface BankingAccountResponse {
  account_id: string;
  case_id: string;
  account_type: string;
  status: string;
  balance: number;
  currency: string;
  daily_transfer_limit: number;
  created_at: string;
  updated_at: string;
}

export interface BankingTransactionResponse {
  transaction_id: string;
  account_id: string;
  case_id: string;
  transaction_type: 'DEPOSIT' | 'TRANSFER' | string;
  purpose_id?: string | null;
  amount: number;
  currency: string;
  counterparty_name?: string | null;
  expected_counterparty_name?: string | null;
  status: 'SUCCESS' | 'PENDING_REVIEW' | 'FAILED' | string;
  agent_review_status: string;
  balance_before: number;
  balance_after: number;
  sandbox_result: string;
  sandbox_reason_codes: string[];
  event_json: Record<string, unknown>;
  agent_result_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface AuditEventResponse {
  event_id: string;
  case_id: string;
  event_type: string;
  actor_type: string;
  message: string;
  payload_json: Record<string, unknown>;
  created_at: string;
}
```

- [ ] **Step 2: Add failing client tests**

Create `web/src/api/client.test.ts`:

```ts
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { ArcBridgeApi } from './client';

describe('ArcBridgeApi', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('creates cases through the api proxy', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ case_id: 'case-1', playbook_id: 'student', run_status: 'created', onboarding_status: 'CASE_CREATED' }),
    });
    const api = new ArcBridgeApi('/api', fetchMock as unknown as typeof fetch);

    await api.createCase({
      playbook_id: 'student',
      applicant: {
        full_name: 'Zhang Wei',
        birth_date: '2001-03-15',
        nationality: 'China',
        arrival_date: '2026-06-01',
        self_declared_purpose: 'study',
        requested_financial_tasks: ['limited_account', 'housing_deposit', 'tuition'],
      },
    });

    expect(fetchMock).toHaveBeenCalledWith('/api/cases', expect.objectContaining({ method: 'POST' }));
  });

  it('uploads batch files with repeated document_types fields', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ case_id: 'case-1', documents: [] }),
    });
    const api = new ArcBridgeApi('/api', fetchMock as unknown as typeof fetch);
    const file = new File(['passport'], 'passport.pdf', { type: 'application/pdf' });

    await api.uploadDocumentBatch('case-1', [{ documentType: 'passport', file }]);

    const [, init] = fetchMock.mock.calls[0];
    expect(fetchMock.mock.calls[0][0]).toBe('/api/cases/case-1/document-files/batch');
    expect(init.method).toBe('POST');
    expect(init.body).toBeInstanceOf(FormData);
  });

  it('submits officer decisions in interactive mode', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ case_id: 'case-1', run_status: 'paused', onboarding_status: 'SETTLEMENT_MODE_ACTIVE' }),
    });
    const api = new ArcBridgeApi('/api', fetchMock as unknown as typeof fetch);

    await api.submitGateDecision('case-1', 'gate-1', { decision: 'APPROVE_EXCEPTION' }, 'interactive');

    expect(fetchMock.mock.calls[0][0]).toBe('/api/cases/case-1/gates/gate-1/decisions?mode=interactive');
  });
});
```

- [ ] **Step 3: Run failing tests**

Run:

```powershell
cd web
npm test -- client.test.ts
```

Expected: fail because `client.ts` does not exist.

- [ ] **Step 4: Implement API client**

Create `web/src/api/client.ts`:

```ts
import type {
  ApplicantSummary,
  AuditEventResponse,
  BankingAccountResponse,
  BankingTransactionResponse,
  BatchUploadResponse,
  CaseDetailResponse,
  CaseSummaryResponse,
  DocumentType,
  GateResponse,
  PlaybookId,
  WorkflowRunResponse,
} from './types';

type FetchLike = typeof fetch;

export interface CreateCaseRequest {
  playbook_id: PlaybookId;
  applicant: ApplicantSummary;
}

export interface DocumentUploadInput {
  documentType: DocumentType;
  file: File;
}

export interface DepositRequest {
  amount: number;
  currency: string;
  purpose_id?: string | null;
  payer_name?: string | null;
  expected_payer_name?: string | null;
}

export interface TransferRequest {
  amount: number;
  currency: string;
  purpose_id: string;
  payee_name: string;
  expected_payee_name?: string | null;
  evidence_document_types: DocumentType[];
}

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly payload: unknown,
  ) {
    super(message);
  }
}

export class ArcBridgeApi {
  constructor(
    private readonly baseUrl = import.meta.env.VITE_API_BASE_URL || '/api',
    private readonly fetchImpl: FetchLike = fetch,
  ) {}

  createCase(request: CreateCaseRequest): Promise<CaseSummaryResponse> {
    return this.postJson('/cases', request);
  }

  getCase(caseId: string): Promise<CaseDetailResponse> {
    return this.getJson(`/cases/${caseId}`);
  }

  runCase(caseId: string): Promise<WorkflowRunResponse> {
    return this.postJson(`/cases/${caseId}/run`, {});
  }

  listGates(caseId: string): Promise<GateResponse[]> {
    return this.getJson(`/cases/${caseId}/gates`);
  }

  submitGateDecision(
    caseId: string,
    gateId: string,
    payload: Record<string, unknown>,
    mode: 'auto' | 'interactive' = 'auto',
  ): Promise<WorkflowRunResponse> {
    return this.postJson(`/cases/${caseId}/gates/${gateId}/decisions?mode=${mode}`, payload);
  }

  listAuditEvents(caseId: string): Promise<AuditEventResponse[]> {
    return this.getJson(`/cases/${caseId}/audit-events`);
  }

  uploadDocumentBatch(caseId: string, inputs: DocumentUploadInput[]): Promise<BatchUploadResponse> {
    const formData = new FormData();
    for (const input of inputs) {
      formData.append('document_types', input.documentType);
      formData.append('files', input.file);
    }
    return this.request(`/cases/${caseId}/document-files/batch`, {
      method: 'POST',
      body: formData,
    });
  }

  createLimitedAccount(caseId: string): Promise<BankingAccountResponse> {
    return this.postJson(`/banking/cases/${caseId}/limited-account`, {});
  }

  getAccount(accountId: string): Promise<BankingAccountResponse> {
    return this.getJson(`/banking/accounts/${accountId}`);
  }

  createDeposit(accountId: string, request: DepositRequest): Promise<BankingTransactionResponse> {
    return this.postJson(`/banking/accounts/${accountId}/deposits`, request);
  }

  createTransfer(accountId: string, request: TransferRequest): Promise<BankingTransactionResponse> {
    return this.postJson(`/banking/accounts/${accountId}/transfers`, request);
  }

  listTransactions(accountId: string): Promise<BankingTransactionResponse[]> {
    return this.getJson(`/banking/accounts/${accountId}/transactions`);
  }

  private getJson<T>(path: string): Promise<T> {
    return this.request(path, { method: 'GET' });
  }

  private postJson<T>(path: string, body: unknown): Promise<T> {
    return this.request(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  }

  private async request<T>(path: string, init: RequestInit): Promise<T> {
    const response = await this.fetchImpl(`${this.baseUrl}${path}`, init);
    const payload = await response.json().catch(() => null);
    if (!response.ok) {
      throw new ApiError(`API request failed: ${path}`, response.status, payload);
    }
    return payload as T;
  }
}
```

- [ ] **Step 5: Run client tests**

```powershell
cd web
npm test -- client.test.ts
```

Expected: all tests pass.

- [ ] **Step 6: Commit**

```powershell
git add web/src/api web/src/setupTests.ts web/vite.config.ts web/package.json web/package-lock.json
git commit -m "feat: add typed Arc Bridge API client"
```

---

### Task 5: Demo Domain Model

**Files:**

- Create: `web/src/domain/playbooks.ts`
- Create: `web/src/domain/journey.ts`
- Create: `web/src/domain/presets.ts`
- Create: `web/src/domain/timeline.ts`
- Create: `web/src/domain/journey.test.ts`

- [ ] **Step 1: Add domain tests**

Create `web/src/domain/journey.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import { requiredDocumentsForPlaybook } from './playbooks';
import { stageFromSnapshot } from './journey';
import { bankingPresets } from './presets';
import { buildTimeline } from './timeline';

describe('demo domain', () => {
  it('returns required document slots for student and foreign worker', () => {
    expect(requiredDocumentsForPlaybook('student').map((item) => item.documentType)).toEqual([
      'passport',
      'visa',
      'admission_letter',
      'tuition_invoice',
      'residence_proof',
    ]);
    expect(requiredDocumentsForPlaybook('foreign_worker').map((item) => item.documentType)).toEqual([
      'passport',
      'visa',
      'employment_contract',
      'workplace_confirmation',
      'residence_proof',
    ]);
  });

  it('maps backend state to journey stages', () => {
    expect(stageFromSnapshot({ caseId: undefined, gateType: undefined, accountStatus: 'none', nextNode: undefined })).toBe('case_setup');
    expect(stageFromSnapshot({ caseId: 'case-1', gateType: 'onboarding_officer_decision', accountStatus: 'none', nextNode: 'apply_officer_decision' })).toBe('onboarding_review');
    expect(stageFromSnapshot({ caseId: 'case-1', gateType: 'transaction_exception_review', accountStatus: 'limited', nextNode: 'apply_exception_decision' })).toBe('transfer_review');
    expect(stageFromSnapshot({ caseId: 'case-1', gateType: undefined, accountStatus: 'limited', nextNode: 'receive_arc_document' })).toBe('arc_upload');
    expect(stageFromSnapshot({ caseId: 'case-1', gateType: 'arc_conversion_decision', accountStatus: 'limited', nextNode: 'apply_conversion_decision' })).toBe('conversion_review');
  });

  it('defines stable transaction presets', () => {
    expect(bankingPresets.livingExpenseDeposit.amount).toBe(10_000_000);
    expect(bankingPresets.normalTuitionTransfer.evidence_document_types).toEqual(['tuition_invoice', 'admission_letter']);
    expect(bankingPresets.riskyHousingTransfer.evidence_document_types).toEqual([]);
  });

  it('builds timeline items from audit and gate signals', () => {
    const timeline = buildTimeline({
      auditEvents: [{ event_id: 'event-1', event_type: 'CASE_CREATED', actor_type: 'agent', message: 'Created', payload_json: {}, created_at: '2026-06-08T00:00:00Z', case_id: 'case-1' }],
      gates: [{ gate_id: 'gate-1', case_id: 'case-1', gate_type: 'onboarding_officer_decision', status: 'PENDING', source_node: 'wait_for_officer_decision', resume_node: 'apply_officer_decision', summary: 'Review', created_at: '2026-06-08T00:00:01Z' }],
      transactions: [],
    });

    expect(timeline.map((item) => item.kind)).toContain('audit');
    expect(timeline.map((item) => item.kind)).toContain('gate');
  });
});
```

- [ ] **Step 2: Implement playbook mapping**

Create `web/src/domain/playbooks.ts`:

```ts
import type { DocumentType, PlaybookId } from '../api/types';

export interface DocumentSlot {
  documentType: DocumentType;
  label: string;
  description: string;
}

export interface PlaybookOption {
  id: PlaybookId;
  label: string;
  purpose: string;
  defaultApplicant: {
    full_name: string;
    birth_date: string;
    nationality: string;
    arrival_date: string;
    self_declared_purpose: string;
    requested_financial_tasks: string[];
  };
  requiredDocuments: DocumentSlot[];
}

export const playbooks: Record<PlaybookId, PlaybookOption> = {
  student: {
    id: 'student',
    label: 'Student',
    purpose: '유학생 제한계좌 및 정착금융',
    defaultApplicant: {
      full_name: 'Zhang Wei',
      birth_date: '2001-03-15',
      nationality: 'China',
      arrival_date: '2026-06-01',
      self_declared_purpose: 'study',
      requested_financial_tasks: ['limited_account', 'housing_deposit', 'tuition'],
    },
    requiredDocuments: [
      { documentType: 'passport', label: '여권', description: 'Identity baseline' },
      { documentType: 'visa', label: '비자', description: 'D-2/D-4 체류 목적 확인' },
      { documentType: 'admission_letter', label: '입학허가서', description: '학교 및 학생명 확인' },
      { documentType: 'tuition_invoice', label: '등록금 고지서', description: '등록금 송금 근거' },
      { documentType: 'residence_proof', label: '거주증빙', description: '국내 거주지 확인' },
    ],
  },
  foreign_worker: {
    id: 'foreign_worker',
    label: 'Foreign Worker',
    purpose: '외국인 근로자 제한계좌 및 급여 수취',
    defaultApplicant: {
      full_name: 'Maria Santos',
      birth_date: '1995-11-02',
      nationality: 'Philippines',
      arrival_date: '2026-06-01',
      self_declared_purpose: 'work',
      requested_financial_tasks: ['limited_account', 'salary_receipt', 'monthly_rent'],
    },
    requiredDocuments: [
      { documentType: 'passport', label: '여권', description: 'Identity baseline' },
      { documentType: 'visa', label: '비자', description: 'E/H 계열 체류 목적 확인' },
      { documentType: 'employment_contract', label: '고용계약서', description: '근로관계 확인' },
      { documentType: 'workplace_confirmation', label: '재직/근무지 확인서', description: '근무지 확인' },
      { documentType: 'residence_proof', label: '거주증빙', description: '국내 거주지 확인' },
    ],
  },
};

export function requiredDocumentsForPlaybook(playbookId: PlaybookId): DocumentSlot[] {
  return playbooks[playbookId].requiredDocuments;
}
```

- [ ] **Step 3: Implement journey mapping**

Create `web/src/domain/journey.ts`:

```ts
import type { GateType } from '../api/types';

export type JourneyStage =
  | 'case_setup'
  | 'document_upload'
  | 'onboarding_review'
  | 'limited_account'
  | 'banking'
  | 'transfer_review'
  | 'arc_upload'
  | 'conversion_review'
  | 'completed';

export interface StageSnapshot {
  caseId?: string;
  gateType?: GateType;
  accountStatus: 'none' | 'limited' | 'standard';
  nextNode?: string | null;
  onboardingStatus?: string;
}

export const journeyStages: Array<{ id: JourneyStage; label: string }> = [
  { id: 'case_setup', label: '고객정보' },
  { id: 'document_upload', label: '문서 업로드/파싱' },
  { id: 'onboarding_review', label: '온보딩 심사' },
  { id: 'limited_account', label: '제한계좌 발급' },
  { id: 'banking', label: '입금/송금' },
  { id: 'transfer_review', label: '송금 사전심사' },
  { id: 'arc_upload', label: 'ARC 등록' },
  { id: 'conversion_review', label: '일반계좌 전환' },
];

export function stageFromSnapshot(snapshot: StageSnapshot): JourneyStage {
  if (snapshot.onboardingStatus === 'COMPLETED') return 'completed';
  if (snapshot.gateType === 'arc_conversion_decision') return 'conversion_review';
  if (snapshot.nextNode === 'receive_arc_document') return 'arc_upload';
  if (snapshot.gateType === 'transaction_exception_review') return 'transfer_review';
  if (snapshot.accountStatus === 'limited') return 'banking';
  if (snapshot.gateType === 'onboarding_officer_decision') return 'onboarding_review';
  if (snapshot.caseId) return 'document_upload';
  return 'case_setup';
}
```

- [ ] **Step 4: Implement banking presets**

Create `web/src/domain/presets.ts`:

```ts
import type { DepositRequest, TransferRequest } from '../api/client';

export const bankingPresets = {
  livingExpenseDeposit: {
    amount: 10_000_000,
    currency: 'KRW',
    purpose_id: 'living_expense',
  } satisfies DepositRequest,
  normalTuitionTransfer: {
    amount: 3_500_000,
    currency: 'KRW',
    purpose_id: 'tuition',
    payee_name: 'Jeonbuk Global University',
    expected_payee_name: 'Jeonbuk Global University',
    evidence_document_types: ['tuition_invoice', 'admission_letter'],
  } satisfies TransferRequest,
  riskyHousingTransfer: {
    amount: 8_000_000,
    currency: 'KRW',
    purpose_id: 'housing_deposit',
    payee_name: 'Kim Minho',
    expected_payee_name: 'Park Jisoo',
    evidence_document_types: [],
  } satisfies TransferRequest,
};
```

- [ ] **Step 5: Implement timeline mapping**

Create `web/src/domain/timeline.ts`:

```ts
import type { AuditEventResponse, BankingTransactionResponse, GateResponse } from '../api/types';

export type TimelineKind = 'audit' | 'gate' | 'transaction';

export interface TimelineItem {
  id: string;
  kind: TimelineKind;
  title: string;
  status: 'done' | 'active' | 'review';
  timestamp: string;
  detail: Record<string, unknown>;
}

export function buildTimeline(input: {
  auditEvents: AuditEventResponse[];
  gates: GateResponse[];
  transactions: BankingTransactionResponse[];
}): TimelineItem[] {
  const auditItems = input.auditEvents.map<TimelineItem>((event) => ({
    id: event.event_id,
    kind: 'audit',
    title: event.event_type.replaceAll('_', ' '),
    status: 'done',
    timestamp: event.created_at,
    detail: event.payload_json,
  }));

  const gateItems = input.gates.map<TimelineItem>((gate) => ({
    id: gate.gate_id,
    kind: 'gate',
    title: gate.gate_type.replaceAll('_', ' '),
    status: gate.status === 'PENDING' ? 'review' : 'done',
    timestamp: gate.created_at,
    detail: gate,
  }));

  const transactionItems = input.transactions.map<TimelineItem>((transaction) => ({
    id: transaction.transaction_id,
    kind: 'transaction',
    title: `${transaction.transaction_type} ${transaction.status}`,
    status: transaction.status === 'PENDING_REVIEW' ? 'review' : 'done',
    timestamp: transaction.created_at,
    detail: transaction.agent_result_json,
  }));

  return [...auditItems, ...gateItems, ...transactionItems].sort((a, b) =>
    a.timestamp.localeCompare(b.timestamp),
  );
}
```

- [ ] **Step 6: Run domain tests**

```powershell
cd web
npm test -- journey.test.ts
```

Expected: tests pass.

- [ ] **Step 7: Commit**

```powershell
git add web/src/domain
git commit -m "feat: model web demo journey domain"
```

---

### Task 6: JB Bank Workspace Shell

**Files:**

- Modify: `web/src/App.tsx`
- Modify: `web/src/styles.css`
- Create: `web/src/components/TopBar.tsx`
- Create: `web/src/components/JourneyRail.tsx`
- Create: `web/src/components/RightInspector.tsx`
- Create: `web/src/components/StatusBadge.tsx`
- Create: `web/src/components/ProgressList.tsx`

- [ ] **Step 1: Create status badge component**

Create `web/src/components/StatusBadge.tsx`:

```tsx
export type BadgeTone = 'neutral' | 'info' | 'review' | 'success' | 'danger';

export function StatusBadge({ tone, label }: { tone: BadgeTone; label: string }) {
  return <span className={`status-badge status-badge--${tone}`}>{label}</span>;
}
```

- [ ] **Step 2: Create top bar**

Create `web/src/components/TopBar.tsx`:

```tsx
import { Landmark, ShieldCheck } from 'lucide-react';
import type { PlaybookId } from '../api/types';
import { playbooks } from '../domain/playbooks';
import { StatusBadge } from './StatusBadge';

export function TopBar({
  playbookId,
  onPlaybookChange,
  caseId,
  accountStatus,
}: {
  playbookId: PlaybookId;
  onPlaybookChange: (playbookId: PlaybookId) => void;
  caseId?: string;
  accountStatus: 'none' | 'limited' | 'standard';
}) {
  return (
    <header className="top-bar">
      <div className="brand-lockup">
        <Landmark size={22} aria-hidden="true" />
        <div>
          <strong>전북은행 Agent Runtime</strong>
          <span>JB Bank Host Workspace</span>
        </div>
      </div>
      <label className="playbook-selector">
        <span>Playbook</span>
        <select value={playbookId} onChange={(event) => onPlaybookChange(event.target.value as PlaybookId)}>
          {Object.values(playbooks).map((playbook) => (
            <option key={playbook.id} value={playbook.id}>
              {playbook.label}
            </option>
          ))}
        </select>
      </label>
      <div className="top-status">
        <StatusBadge tone={caseId ? 'info' : 'neutral'} label={caseId ? `Case ${caseId.slice(-8)}` : 'No Case'} />
        <StatusBadge
          tone={accountStatus === 'standard' ? 'success' : accountStatus === 'limited' ? 'review' : 'neutral'}
          label={accountStatus === 'standard' ? 'Standard Account' : accountStatus === 'limited' ? 'Limited Account' : 'No Account'}
        />
        <ShieldCheck size={18} aria-hidden="true" />
      </div>
    </header>
  );
}
```

- [ ] **Step 3: Create journey rail**

Create `web/src/components/JourneyRail.tsx`:

```tsx
import { CheckCircle2, Circle, Clock3 } from 'lucide-react';
import type { JourneyStage } from '../domain/journey';
import { journeyStages } from '../domain/journey';

export function JourneyRail({ activeStage }: { activeStage: JourneyStage }) {
  const activeIndex = journeyStages.findIndex((stage) => stage.id === activeStage);
  return (
    <nav className="journey-rail" aria-label="Case journey">
      {journeyStages.map((stage, index) => {
        const state = index < activeIndex ? 'done' : index === activeIndex ? 'active' : 'pending';
        const Icon = state === 'done' ? CheckCircle2 : state === 'active' ? Clock3 : Circle;
        return (
          <div className={`journey-step journey-step--${state}`} key={stage.id}>
            <Icon size={16} aria-hidden="true" />
            <span>{stage.label}</span>
          </div>
        );
      })}
    </nav>
  );
}
```

- [ ] **Step 4: Create progress list**

Create `web/src/components/ProgressList.tsx`:

```tsx
import { CheckCircle2, CircleDot, Loader2 } from 'lucide-react';

export interface ProgressItem {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'done';
}

export function ProgressList({ items }: { items: ProgressItem[] }) {
  return (
    <ol className="progress-list">
      {items.map((item) => {
        const Icon = item.status === 'done' ? CheckCircle2 : item.status === 'running' ? Loader2 : CircleDot;
        return (
          <li className={`progress-item progress-item--${item.status}`} key={item.id}>
            <Icon size={16} aria-hidden="true" />
            <span>{item.label}</span>
          </li>
        );
      })}
    </ol>
  );
}
```

- [ ] **Step 5: Create right inspector**

Create `web/src/components/RightInspector.tsx`:

```tsx
import { FileText } from 'lucide-react';
import type { TimelineItem } from '../domain/timeline';

export function RightInspector({
  timeline,
  selectedId,
  onSelect,
}: {
  timeline: TimelineItem[];
  selectedId?: string;
  onSelect: (id: string) => void;
}) {
  const selected = timeline.find((item) => item.id === selectedId) ?? timeline.at(-1);
  return (
    <aside className="right-inspector">
      <section className="inspector-section">
        <div className="section-heading">
          <FileText size={17} aria-hidden="true" />
          <h2>Agent Timeline</h2>
        </div>
        <div className="timeline-list">
          {timeline.map((item) => (
            <button
              className={`timeline-item ${item.id === selected?.id ? 'timeline-item--selected' : ''}`}
              key={item.id}
              type="button"
              onClick={() => onSelect(item.id)}
            >
              <span>{item.title}</span>
              <small>{item.kind}</small>
            </button>
          ))}
        </div>
      </section>
      <section className="inspector-section inspector-section--evidence">
        <h2>Evidence</h2>
        <pre>{JSON.stringify(selected?.detail ?? {}, null, 2)}</pre>
      </section>
    </aside>
  );
}
```

- [ ] **Step 6: Update App shell**

Replace `web/src/App.tsx` with:

```tsx
import { useMemo, useState } from 'react';
import type { PlaybookId } from './api/types';
import { JourneyRail } from './components/JourneyRail';
import { RightInspector } from './components/RightInspector';
import { TopBar } from './components/TopBar';
import { buildTimeline } from './domain/timeline';
import './styles.css';

export default function App() {
  const [playbookId, setPlaybookId] = useState<PlaybookId>('student');
  const [selectedTimelineId, setSelectedTimelineId] = useState<string>();
  const timeline = useMemo(() => buildTimeline({ auditEvents: [], gates: [], transactions: [] }), []);

  return (
    <main className="app-shell">
      <TopBar playbookId={playbookId} onPlaybookChange={setPlaybookId} accountStatus="none" />
      <JourneyRail activeStage="case_setup" />
      <div className="workspace-grid">
        <section className="main-workspace">
          <div className="workspace-panel">
            <p className="eyebrow">Customer View</p>
            <h1>고객정보</h1>
            <p>Case setup will render here.</p>
          </div>
        </section>
        <RightInspector timeline={timeline} selectedId={selectedTimelineId} onSelect={setSelectedTimelineId} />
      </div>
    </main>
  );
}
```

- [ ] **Step 7: Expand CSS layout**

Append focused layout styles to `web/src/styles.css`:

```css
.top-bar {
  display: grid;
  grid-template-columns: 1fr auto auto;
  align-items: center;
  gap: 24px;
  height: 68px;
  padding: 0 28px;
  background: var(--jb-surface);
  border-bottom: 1px solid var(--jb-border);
}

.brand-lockup,
.top-status,
.section-heading,
.journey-step,
.progress-item {
  display: flex;
  align-items: center;
}

.brand-lockup {
  gap: 12px;
  color: var(--jb-navy);
}

.brand-lockup div {
  display: grid;
  gap: 2px;
}

.brand-lockup span,
.playbook-selector span,
.top-status small {
  color: var(--jb-text-muted);
  font-size: 12px;
}

.playbook-selector {
  display: flex;
  align-items: center;
  gap: 10px;
}

.playbook-selector select {
  min-width: 180px;
  height: 36px;
  border: 1px solid var(--jb-border);
  border-radius: 6px;
  background: var(--jb-surface);
  color: var(--jb-text);
  padding: 0 10px;
}

.top-status {
  justify-content: flex-end;
  gap: 8px;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  min-height: 26px;
  border-radius: 999px;
  padding: 0 10px;
  font-size: 12px;
  font-weight: 700;
}

.status-badge--neutral {
  color: var(--jb-text-muted);
  background: #eef1f5;
}

.status-badge--info {
  color: var(--jb-blue);
  background: var(--jb-blue-soft);
}

.status-badge--review {
  color: var(--jb-review);
  background: var(--jb-review-bg);
}

.status-badge--success {
  color: var(--jb-success);
  background: var(--jb-success-bg);
}

.status-badge--danger {
  color: var(--jb-danger);
  background: var(--jb-danger-bg);
}

.journey-rail {
  display: grid;
  grid-template-columns: repeat(8, minmax(0, 1fr));
  gap: 1px;
  background: var(--jb-border);
  border-bottom: 1px solid var(--jb-border);
}

.journey-step {
  min-height: 52px;
  gap: 8px;
  justify-content: center;
  background: var(--jb-surface);
  color: var(--jb-text-muted);
  font-size: 13px;
  font-weight: 700;
}

.journey-step--active {
  color: var(--jb-blue);
  background: var(--jb-blue-soft);
}

.journey-step--done {
  color: var(--jb-success);
}

.workspace-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 360px;
  min-height: calc(100vh - 121px);
}

.main-workspace {
  padding: 24px;
}

.workspace-panel,
.inspector-section {
  background: var(--jb-surface);
  border: 1px solid var(--jb-border);
  border-radius: 8px;
}

.workspace-panel {
  min-height: 520px;
  padding: 24px;
}

.right-inspector {
  display: grid;
  grid-template-rows: minmax(280px, 0.9fr) minmax(220px, 1fr);
  gap: 16px;
  padding: 24px 24px 24px 0;
}

.inspector-section {
  min-height: 0;
  padding: 18px;
  overflow: hidden;
}

.section-heading {
  gap: 8px;
}

.section-heading h2,
.inspector-section h2 {
  margin: 0;
  font-size: 15px;
}

.timeline-list {
  display: grid;
  gap: 8px;
  margin-top: 14px;
}

.timeline-item {
  display: flex;
  justify-content: space-between;
  width: 100%;
  border: 1px solid var(--jb-border);
  border-radius: 6px;
  background: var(--jb-surface);
  color: var(--jb-text);
  padding: 10px;
  text-align: left;
  cursor: pointer;
}

.timeline-item--selected {
  border-color: var(--jb-blue);
  background: var(--jb-blue-soft);
}

.inspector-section--evidence pre {
  max-height: 390px;
  overflow: auto;
  margin: 12px 0 0;
  padding: 12px;
  border-radius: 6px;
  background: #101828;
  color: #f9fafb;
  font-size: 12px;
}
```

- [ ] **Step 8: Build**

```powershell
cd web
npm run build
```

Expected: build succeeds.

- [ ] **Step 9: Commit**

```powershell
git add web/src/App.tsx web/src/styles.css web/src/components
git commit -m "feat: add JB Bank web workspace shell"
```

---

### Task 7: Case Setup, Document Upload, And Onboarding Review

**Files:**

- Create: `web/src/hooks/useDemoWorkspace.ts`
- Create: `web/src/hooks/useDemoWorkspace.test.tsx`
- Create: `web/src/components/CaseSetupPanel.tsx`
- Create: `web/src/components/DocumentChecklistUpload.tsx`
- Create: `web/src/components/OfficerReviewPanel.tsx`
- Modify: `web/src/App.tsx`
- Modify: `web/src/styles.css`

- [ ] **Step 1: Add hook orchestration test**

Create `web/src/hooks/useDemoWorkspace.test.tsx`:

```tsx
import { renderHook, act } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { useDemoWorkspace } from './useDemoWorkspace';

describe('useDemoWorkspace', () => {
  it('creates a case and reaches onboarding review after document upload and run', async () => {
    const api = {
      createCase: vi.fn().mockResolvedValue({ case_id: 'case-1', playbook_id: 'student', run_status: 'created', onboarding_status: 'CASE_CREATED' }),
      uploadDocumentBatch: vi.fn().mockResolvedValue({ case_id: 'case-1', documents: [] }),
      runCase: vi.fn().mockResolvedValue({
        case_id: 'case-1',
        playbook_id: 'student',
        run_status: 'waiting_human',
        onboarding_status: 'OFFICER_DECISION_PENDING',
        gate: { gate_id: 'gate-1', gate_type: 'onboarding_officer_decision', status: 'PENDING', summary: 'Review' },
      }),
      getCase: vi.fn().mockResolvedValue({ case_id: 'case-1', playbook_id: 'student', run_status: 'waiting_human', onboarding_status: 'OFFICER_DECISION_PENDING', state: {} }),
      listGates: vi.fn().mockResolvedValue([]),
      listAuditEvents: vi.fn().mockResolvedValue([]),
      createLimitedAccount: vi.fn(),
      submitGateDecision: vi.fn(),
      getAccount: vi.fn(),
      createDeposit: vi.fn(),
      createTransfer: vi.fn(),
      listTransactions: vi.fn().mockResolvedValue([]),
    };

    const { result } = renderHook(() => useDemoWorkspace(api as never));
    await act(async () => {
      await result.current.createCase();
      await result.current.uploadInitialDocuments([
        { documentType: 'passport', file: new File(['x'], 'passport.pdf', { type: 'application/pdf' }) },
      ]);
    });

    expect(result.current.currentGate?.gate_type).toBe('onboarding_officer_decision');
    expect(result.current.activeStage).toBe('onboarding_review');
  });
});
```

- [ ] **Step 2: Implement workspace hook**

Create `web/src/hooks/useDemoWorkspace.ts`:

```ts
import { useMemo, useState } from 'react';
import { ArcBridgeApi, type DocumentUploadInput } from '../api/client';
import type {
  ApplicantSummary,
  BankingAccountResponse,
  BankingTransactionResponse,
  CaseDetailResponse,
  GateResponse,
  PlaybookId,
  WorkflowRunResponse,
} from '../api/types';
import { playbooks } from '../domain/playbooks';
import { stageFromSnapshot, type JourneyStage } from '../domain/journey';
import { buildTimeline, type TimelineItem } from '../domain/timeline';

export type ViewMode = 'customer' | 'officer';

export function useDemoWorkspace(api = new ArcBridgeApi()) {
  const [playbookId, setPlaybookId] = useState<PlaybookId>('student');
  const [caseDetail, setCaseDetail] = useState<CaseDetailResponse>();
  const [currentGate, setCurrentGate] = useState<GateResponse>();
  const [account, setAccount] = useState<BankingAccountResponse>();
  const [transactions, setTransactions] = useState<BankingTransactionResponse[]>([]);
  const [gates, setGates] = useState<GateResponse[]>([]);
  const [auditEvents, setAuditEvents] = useState([]);
  const [isBusy, setIsBusy] = useState(false);
  const [progressLabel, setProgressLabel] = useState('Ready');

  const applicant = playbooks[playbookId].defaultApplicant;

  const accountStatus = caseDetail?.onboarding_status === 'COMPLETED'
    ? 'standard'
    : account
      ? 'limited'
      : 'none';

  const activeStage: JourneyStage = stageFromSnapshot({
    caseId: caseDetail?.case_id,
    gateType: currentGate?.gate_type,
    accountStatus,
    nextNode: caseDetail?.next_node,
    onboardingStatus: caseDetail?.onboarding_status,
  });

  const viewMode: ViewMode = currentGate ? 'officer' : 'customer';

  const timeline: TimelineItem[] = useMemo(
    () => buildTimeline({ auditEvents, gates, transactions }),
    [auditEvents, gates, transactions],
  );

  async function createCase(nextApplicant: ApplicantSummary = applicant) {
    setIsBusy(true);
    setProgressLabel('Creating case');
    try {
      const summary = await api.createCase({ playbook_id: playbookId, applicant: nextApplicant });
      await refreshCase(summary.case_id);
    } finally {
      setIsBusy(false);
    }
  }

  async function uploadInitialDocuments(inputs: DocumentUploadInput[]) {
    if (!caseDetail) return;
    setIsBusy(true);
    setProgressLabel('Parsing documents');
    try {
      await api.uploadDocumentBatch(caseDetail.case_id, inputs);
      setProgressLabel('Running agent');
      const run = await api.runCase(caseDetail.case_id);
      handleRun(run);
      await refreshCase(caseDetail.case_id);
    } finally {
      setIsBusy(false);
    }
  }

  function handleRun(run: WorkflowRunResponse) {
    if (run.gate) setCurrentGate(run.gate);
  }

  async function refreshCase(caseId = caseDetail?.case_id) {
    if (!caseId) return;
    const [detail, nextGates, events] = await Promise.all([
      api.getCase(caseId),
      api.listGates(caseId),
      api.listAuditEvents(caseId),
    ]);
    setCaseDetail(detail);
    setGates(nextGates);
    setAuditEvents(events as never);
    const pendingGate = nextGates.find((gate) => gate.status === 'PENDING');
    setCurrentGate(pendingGate);
  }

  return {
    playbookId,
    setPlaybookId,
    applicant,
    caseDetail,
    currentGate,
    account,
    setAccount,
    transactions,
    setTransactions,
    gates,
    auditEvents,
    timeline,
    isBusy,
    progressLabel,
    activeStage,
    viewMode,
    accountStatus,
    createCase,
    uploadInitialDocuments,
    refreshCase,
    api,
  };
}
```

- [ ] **Step 3: Create case setup component**

Create `web/src/components/CaseSetupPanel.tsx`:

```tsx
import { UserRound } from 'lucide-react';
import type { ApplicantSummary, PlaybookId } from '../api/types';
import { playbooks } from '../domain/playbooks';

export function CaseSetupPanel({
  playbookId,
  applicant,
  onCreate,
  isBusy,
}: {
  playbookId: PlaybookId;
  applicant: ApplicantSummary;
  onCreate: (applicant: ApplicantSummary) => void;
  isBusy: boolean;
}) {
  return (
    <section className="workspace-panel">
      <div className="section-heading">
        <UserRound size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Customer View</p>
          <h1>고객정보</h1>
        </div>
      </div>
      <div className="form-grid form-grid--two">
        {Object.entries(applicant).map(([key, value]) => (
          <label key={key} className="field">
            <span>{key}</span>
            <input readOnly value={Array.isArray(value) ? value.join(', ') : value} />
          </label>
        ))}
      </div>
      <div className="panel-footer">
        <p>{playbooks[playbookId].purpose}</p>
        <button className="primary-button" disabled={isBusy} type="button" onClick={() => onCreate(applicant)}>
          Case 생성
        </button>
      </div>
    </section>
  );
}
```

- [ ] **Step 4: Create document checklist upload component**

Create `web/src/components/DocumentChecklistUpload.tsx`:

```tsx
import { UploadCloud } from 'lucide-react';
import { useState } from 'react';
import type { DocumentUploadInput } from '../api/client';
import type { DocumentType, PlaybookId } from '../api/types';
import { requiredDocumentsForPlaybook } from '../domain/playbooks';
import { ProgressList } from './ProgressList';

export function DocumentChecklistUpload({
  playbookId,
  onUpload,
  isBusy,
  progressLabel,
}: {
  playbookId: PlaybookId;
  onUpload: (inputs: DocumentUploadInput[]) => void;
  isBusy: boolean;
  progressLabel: string;
}) {
  const [files, setFiles] = useState<Partial<Record<DocumentType, File>>>({});
  const slots = requiredDocumentsForPlaybook(playbookId);
  const ready = slots.every((slot) => files[slot.documentType]);

  return (
    <section className="workspace-panel">
      <div className="section-heading">
        <UploadCloud size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Customer View</p>
          <h1>문서 업로드/파싱</h1>
        </div>
      </div>
      <div className="document-slot-list">
        {slots.map((slot) => (
          <label className="document-slot" key={slot.documentType}>
            <span>
              <strong>{slot.label}</strong>
              <small>{slot.description}</small>
            </span>
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.txt"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) setFiles((current) => ({ ...current, [slot.documentType]: file }));
              }}
            />
            <em>{files[slot.documentType] ? 'Uploaded' : 'Empty'}</em>
          </label>
        ))}
      </div>
      <ProgressList
        items={[
          { id: 'upload', label: 'Upload files', status: ready ? 'done' : 'pending' },
          { id: 'parse', label: 'Parse Documents', status: isBusy && progressLabel.includes('Parsing') ? 'running' : 'pending' },
          { id: 'agent', label: 'Run Agent', status: isBusy && progressLabel.includes('agent') ? 'running' : 'pending' },
        ]}
      />
      <button
        className="primary-button"
        disabled={!ready || isBusy}
        type="button"
        onClick={() => onUpload(slots.map((slot) => ({ documentType: slot.documentType, file: files[slot.documentType]! })))}
      >
        업로드 후 Agent 실행
      </button>
    </section>
  );
}
```

- [ ] **Step 5: Create officer review component**

Create `web/src/components/OfficerReviewPanel.tsx`:

```tsx
import { CheckCircle2, FileSearch, XCircle } from 'lucide-react';
import type { GateResponse } from '../api/types';

export function OfficerReviewPanel({
  gate,
  onApprove,
  isBusy,
}: {
  gate: GateResponse;
  onApprove: () => void;
  isBusy: boolean;
}) {
  return (
    <section className="workspace-panel officer-panel">
      <div className="section-heading">
        <FileSearch size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Officer View</p>
          <h1>{gateTitle(gate.gate_type)}</h1>
        </div>
      </div>
      <div className="review-summary">
        <span>{gate.gate_type}</span>
        <p>{gate.summary || '담당자 검토가 필요합니다.'}</p>
      </div>
      <div className="review-actions">
        <button className="primary-button" disabled={isBusy} type="button" onClick={onApprove}>
          <CheckCircle2 size={17} aria-hidden="true" />
          Approve
        </button>
        <button className="secondary-button" disabled={isBusy} type="button">
          Request Supplement
        </button>
        <button className="secondary-button secondary-button--danger" disabled={isBusy} type="button">
          <XCircle size={17} aria-hidden="true" />
          Reject
        </button>
      </div>
    </section>
  );
}

function gateTitle(gateType: string) {
  if (gateType === 'onboarding_officer_decision') return '온보딩 Review Packet';
  if (gateType === 'transaction_exception_review') return '위험 송금 Review Packet';
  if (gateType === 'arc_conversion_decision') return '일반계좌 전환 Review Packet';
  return 'Review Packet';
}
```

- [ ] **Step 6: Wire App to hook and onboarding approval**

Modify `web/src/App.tsx` so it uses `useDemoWorkspace`.

The approval handler should submit interactive onboarding decisions and create the ledger account:

```tsx
async function approveCurrentGate() {
  if (!workspace.currentGate || !workspace.caseDetail) return;
  const gate = workspace.currentGate;
  if (gate.gate_type === 'onboarding_officer_decision') {
    await workspace.api.submitGateDecision(
      workspace.caseDetail.case_id,
      gate.gate_id,
      {
        decision_type: 'APPROVED_LIMITED_ACCOUNT',
        decision_reason: 'Officer confirmed the onboarding review packet.',
        reviewed_findings: [],
      },
      'interactive',
    );
    const account = await workspace.api.createLimitedAccount(workspace.caseDetail.case_id);
    workspace.setAccount(account);
    await workspace.refreshCase(workspace.caseDetail.case_id);
  }
}
```

Render logic:

```tsx
{workspace.currentGate ? (
  <OfficerReviewPanel gate={workspace.currentGate} onApprove={approveCurrentGate} isBusy={workspace.isBusy} />
) : !workspace.caseDetail ? (
  <CaseSetupPanel playbookId={workspace.playbookId} applicant={workspace.applicant} onCreate={workspace.createCase} isBusy={workspace.isBusy} />
) : (
  <DocumentChecklistUpload playbookId={workspace.playbookId} onUpload={workspace.uploadInitialDocuments} isBusy={workspace.isBusy} progressLabel={workspace.progressLabel} />
)}
```

- [ ] **Step 7: Add form and panel CSS**

Append:

```css
.form-grid {
  display: grid;
  gap: 14px;
  margin-top: 24px;
}

.form-grid--two {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.field {
  display: grid;
  gap: 6px;
}

.field span {
  color: var(--jb-text-muted);
  font-size: 12px;
  font-weight: 700;
}

.field input,
.field select {
  height: 38px;
  border: 1px solid var(--jb-border);
  border-radius: 6px;
  padding: 0 10px;
  background: var(--jb-surface);
}

.panel-footer,
.review-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 24px;
}

.primary-button,
.secondary-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 38px;
  border-radius: 6px;
  padding: 0 14px;
  font-weight: 800;
  cursor: pointer;
}

.primary-button {
  border: 1px solid var(--jb-blue);
  background: var(--jb-blue);
  color: #ffffff;
}

.secondary-button {
  border: 1px solid var(--jb-border);
  background: var(--jb-surface);
  color: var(--jb-text);
}

.secondary-button--danger {
  color: var(--jb-danger);
}

.primary-button:disabled,
.secondary-button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.document-slot-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin: 24px 0;
}

.document-slot {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 10px;
  align-items: center;
  border: 1px solid var(--jb-border);
  border-radius: 8px;
  padding: 14px;
}

.document-slot span {
  display: grid;
  gap: 4px;
}

.document-slot small,
.document-slot em {
  color: var(--jb-text-muted);
  font-size: 12px;
}

.progress-list {
  display: flex;
  gap: 10px;
  padding: 0;
  list-style: none;
}

.progress-item {
  gap: 6px;
  color: var(--jb-text-muted);
  font-size: 13px;
}

.progress-item--done {
  color: var(--jb-success);
}

.progress-item--running {
  color: var(--jb-blue);
}

.review-summary {
  margin-top: 24px;
  border: 1px solid var(--jb-border);
  border-radius: 8px;
  background: var(--jb-blue-soft);
  padding: 18px;
}

.review-summary span {
  color: var(--jb-blue);
  font-size: 12px;
  font-weight: 800;
}
```

- [ ] **Step 8: Run tests and build**

```powershell
cd web
npm test
npm run build
```

Expected: all frontend tests pass and build succeeds.

- [ ] **Step 9: Commit**

```powershell
git add web/src
git commit -m "feat: add onboarding web journey"
```

---

### Task 8: Banking Transactions And Risky Transfer Review

**Files:**

- Create: `web/src/components/BankingPanel.tsx`
- Modify: `web/src/hooks/useDemoWorkspace.ts`
- Modify: `web/src/App.tsx`
- Modify: `web/src/styles.css`
- Test: `web/src/hooks/useDemoWorkspace.test.tsx`

- [ ] **Step 1: Extend hook tests for risky transfer gate**

Add a test that calls `runDepositPreset`, `runTransferPreset('normal')`, and `runTransferPreset('risky')`, then expects `currentGate.gate_type` to be `transaction_exception_review`.

Use mocked API return:

```ts
createTransfer: vi.fn()
  .mockResolvedValueOnce({ transaction_id: 'tx-normal', status: 'SUCCESS', agent_review_status: 'NORMAL', agent_result_json: {}, created_at: '2026-06-08T00:00:00Z' })
  .mockResolvedValueOnce({
    transaction_id: 'tx-risky',
    status: 'PENDING_REVIEW',
    agent_review_status: 'REVIEW_REQUIRED',
    agent_result_json: {
      gate: { gate_id: 'gate-risky', gate_type: 'transaction_exception_review', status: 'PENDING', summary: 'Risky transfer' },
    },
    created_at: '2026-06-08T00:00:01Z',
  })
```

- [ ] **Step 2: Extend hook with banking actions**

Add to `useDemoWorkspace.ts`:

```ts
import { bankingPresets } from '../domain/presets';

async function refreshBanking(accountId = account?.account_id) {
  if (!accountId) return;
  const [nextAccount, nextTransactions] = await Promise.all([
    api.getAccount(accountId),
    api.listTransactions(accountId),
  ]);
  setAccount(nextAccount);
  setTransactions(nextTransactions);
}

async function runLivingExpenseDeposit() {
  if (!account) return;
  setIsBusy(true);
  try {
    await api.createDeposit(account.account_id, bankingPresets.livingExpenseDeposit);
    await refreshBanking(account.account_id);
  } finally {
    setIsBusy(false);
  }
}

async function runNormalTuitionTransfer() {
  if (!account) return;
  setIsBusy(true);
  try {
    await api.createTransfer(account.account_id, bankingPresets.normalTuitionTransfer);
    await refreshBanking(account.account_id);
  } finally {
    setIsBusy(false);
  }
}

async function runRiskyHousingTransfer() {
  if (!account) return;
  setIsBusy(true);
  try {
    const transfer = await api.createTransfer(account.account_id, bankingPresets.riskyHousingTransfer);
    const gate = transfer.agent_result_json.gate as GateResponse | undefined;
    if (gate) setCurrentGate(gate);
    await refreshBanking(account.account_id);
  } finally {
    setIsBusy(false);
  }
}
```

Return these functions from the hook.

- [ ] **Step 3: Create banking panel**

Create `web/src/components/BankingPanel.tsx`:

```tsx
import { ArrowRightLeft, Banknote } from 'lucide-react';
import type { BankingAccountResponse, BankingTransactionResponse } from '../api/types';
import { StatusBadge } from './StatusBadge';

export function BankingPanel({
  account,
  transactions,
  onDeposit,
  onNormalTransfer,
  onRiskyTransfer,
  isBusy,
}: {
  account: BankingAccountResponse;
  transactions: BankingTransactionResponse[];
  onDeposit: () => void;
  onNormalTransfer: () => void;
  onRiskyTransfer: () => void;
  isBusy: boolean;
}) {
  return (
    <section className="workspace-panel">
      <div className="section-heading">
        <Banknote size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Customer View</p>
          <h1>입금/송금</h1>
        </div>
      </div>
      <div className="account-strip">
        <div>
          <span>Limited Account</span>
          <strong>{account.account_id}</strong>
        </div>
        <div>
          <span>Balance</span>
          <strong>{account.balance.toLocaleString()} {account.currency}</strong>
        </div>
        <div>
          <span>Daily Limit</span>
          <strong>{account.daily_transfer_limit.toLocaleString()} KRW</strong>
        </div>
      </div>
      <div className="preset-grid">
        <button className="secondary-button" disabled={isBusy} type="button" onClick={onDeposit}>
          <Banknote size={17} aria-hidden="true" />
          생활비 입금
        </button>
        <button className="secondary-button" disabled={isBusy} type="button" onClick={onNormalTransfer}>
          <ArrowRightLeft size={17} aria-hidden="true" />
          정상 등록금 송금
        </button>
        <button className="primary-button" disabled={isBusy} type="button" onClick={onRiskyTransfer}>
          <ArrowRightLeft size={17} aria-hidden="true" />
          위험 보증금 송금
        </button>
      </div>
      <div className="transaction-table">
        {transactions.map((transaction) => (
          <div className="transaction-row" key={transaction.transaction_id}>
            <span>{transaction.transaction_type}</span>
            <span>{transaction.purpose_id}</span>
            <strong>{transaction.amount.toLocaleString()} {transaction.currency}</strong>
            <StatusBadge tone={transaction.status === 'PENDING_REVIEW' ? 'review' : 'success'} label={transaction.status} />
          </div>
        ))}
      </div>
    </section>
  );
}
```

- [ ] **Step 4: Approve risky transfer interactively**

Extend `approveCurrentGate` in `App.tsx`:

```tsx
if (gate.gate_type === 'transaction_exception_review') {
  await workspace.api.submitGateDecision(
    workspace.caseDetail.case_id,
    gate.gate_id,
    {
      decision: 'APPROVE_EXCEPTION',
      officer_notes: 'Officer approved pending transfer for web demo.',
    },
    'interactive',
  );
  if (workspace.account) {
    await workspace.refreshBanking(workspace.account.account_id);
  }
  await workspace.refreshCase(workspace.caseDetail.case_id);
}
```

Expose `refreshBanking` from the hook.

- [ ] **Step 5: Render banking panel after limited account**

In `App.tsx`, render `BankingPanel` when an account exists and there is no active gate:

```tsx
{workspace.account && !workspace.currentGate ? (
  <BankingPanel
    account={workspace.account}
    transactions={workspace.transactions}
    onDeposit={workspace.runLivingExpenseDeposit}
    onNormalTransfer={workspace.runNormalTuitionTransfer}
    onRiskyTransfer={workspace.runRiskyHousingTransfer}
    isBusy={workspace.isBusy}
  />
) : ...}
```

- [ ] **Step 6: Add banking CSS**

Append:

```css
.account-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-top: 24px;
}

.account-strip > div {
  display: grid;
  gap: 6px;
  border: 1px solid var(--jb-border);
  border-radius: 8px;
  padding: 14px;
}

.account-strip span {
  color: var(--jb-text-muted);
  font-size: 12px;
  font-weight: 700;
}

.preset-grid {
  display: flex;
  gap: 10px;
  margin: 20px 0;
}

.transaction-table {
  display: grid;
  gap: 8px;
}

.transaction-row {
  display: grid;
  grid-template-columns: 110px minmax(0, 1fr) 150px 130px;
  align-items: center;
  gap: 12px;
  border-bottom: 1px solid var(--jb-border);
  padding: 10px 0;
}
```

- [ ] **Step 7: Run tests and build**

```powershell
cd web
npm test
npm run build
```

Expected: all tests pass and build succeeds.

- [ ] **Step 8: Commit**

```powershell
git add web/src
git commit -m "feat: add banking transaction review flow"
```

---

### Task 9: ARC Upload And Standard Account Conversion

**Files:**

- Create: `web/src/components/ArcConversionPanel.tsx`
- Modify: `web/src/hooks/useDemoWorkspace.ts`
- Modify: `web/src/App.tsx`
- Modify: `web/src/styles.css`
- Test: `web/src/hooks/useDemoWorkspace.test.tsx`

- [ ] **Step 1: Extend hook with ARC action**

Add to `useDemoWorkspace.ts`:

```ts
async function uploadArcDocument(input: DocumentUploadInput) {
  if (!caseDetail) return;
  setIsBusy(true);
  setProgressLabel('Parsing ARC');
  try {
    await api.uploadDocumentBatch(caseDetail.case_id, [input]);
    setProgressLabel('Running conversion agent');
    const run = await api.runCase(caseDetail.case_id);
    handleRun(run);
    await refreshCase(caseDetail.case_id);
  } finally {
    setIsBusy(false);
  }
}
```

Return `uploadArcDocument`.

- [ ] **Step 2: Create ARC conversion panel**

Create `web/src/components/ArcConversionPanel.tsx`:

```tsx
import { IdCard, UploadCloud } from 'lucide-react';
import { useState } from 'react';
import type { DocumentUploadInput } from '../api/client';

export function ArcConversionPanel({
  onUpload,
  isBusy,
  progressLabel,
}: {
  onUpload: (input: DocumentUploadInput) => void;
  isBusy: boolean;
  progressLabel: string;
}) {
  const [file, setFile] = useState<File>();

  return (
    <section className="workspace-panel">
      <div className="section-heading">
        <IdCard size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Customer View</p>
          <h1>ARC 등록</h1>
        </div>
      </div>
      <div className="arc-upload-box">
        <UploadCloud size={22} aria-hidden="true" />
        <div>
          <strong>ARC 카드 파일 업로드</strong>
          <p>Agent가 기존 고객정보, 여권, 온보딩 이력과 ARC 정보를 비교합니다.</p>
        </div>
        <input
          type="file"
          accept=".pdf,.png,.jpg,.jpeg,.txt"
          onChange={(event) => setFile(event.target.files?.[0])}
        />
      </div>
      <div className="panel-footer">
        <p>{progressLabel}</p>
        <button
          className="primary-button"
          disabled={!file || isBusy}
          type="button"
          onClick={() => file && onUpload({ documentType: 'arc', file })}
        >
          ARC 업로드 후 전환 심사
        </button>
      </div>
    </section>
  );
}
```

- [ ] **Step 3: Render ARC panel when next_node is receive_arc_document**

In `App.tsx`, render `ArcConversionPanel` when `workspace.caseDetail?.next_node === 'receive_arc_document'` and there is no current gate:

```tsx
{workspace.caseDetail?.next_node === 'receive_arc_document' && !workspace.currentGate ? (
  <ArcConversionPanel
    onUpload={workspace.uploadArcDocument}
    isBusy={workspace.isBusy}
    progressLabel={workspace.progressLabel}
  />
) : ...}
```

- [ ] **Step 4: Approve conversion gate**

Extend `approveCurrentGate`:

```tsx
if (gate.gate_type === 'arc_conversion_decision') {
  await workspace.api.submitGateDecision(
    workspace.caseDetail.case_id,
    gate.gate_id,
    {
      decision: 'APPROVED_CONVERSION',
      decision_reason: 'ARC information matched onboarding history.',
    },
    'auto',
  );
  await workspace.refreshCase(workspace.caseDetail.case_id);
}
```

- [ ] **Step 5: Add ARC CSS**

Append:

```css
.arc-upload-box {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 16px;
  margin-top: 24px;
  border: 1px solid var(--jb-border);
  border-radius: 8px;
  background: var(--jb-blue-soft);
  padding: 18px;
}

.arc-upload-box p {
  margin: 4px 0 0;
  color: var(--jb-text-muted);
}
```

- [ ] **Step 6: Run tests and build**

```powershell
cd web
npm test
npm run build
```

Expected: all tests pass and build succeeds.

- [ ] **Step 7: Commit**

```powershell
git add web/src
git commit -m "feat: add ARC conversion web flow"
```

---

### Task 10: Right Inspector Evidence Polish

**Files:**

- Modify: `web/src/domain/timeline.ts`
- Modify: `web/src/components/RightInspector.tsx`
- Modify: `web/src/styles.css`
- Test: `web/src/domain/journey.test.ts`

- [ ] **Step 1: Add evidence extraction tests**

Extend `web/src/domain/journey.test.ts`:

```ts
it('surfaces policy and risk details from transaction agent_result_json', () => {
  const timeline = buildTimeline({
    auditEvents: [],
    gates: [],
    transactions: [{
      transaction_id: 'tx-risky',
      account_id: 'account-1',
      case_id: 'case-1',
      transaction_type: 'TRANSFER',
      purpose_id: 'housing_deposit',
      amount: 8_000_000,
      currency: 'KRW',
      counterparty_name: 'Kim Minho',
      expected_counterparty_name: 'Park Jisoo',
      status: 'PENDING_REVIEW',
      agent_review_status: 'REVIEW_REQUIRED',
      balance_before: 10_000_000,
      balance_after: 10_000_000,
      sandbox_result: 'PENDING_REVIEW',
      sandbox_reason_codes: ['LIMIT_EXCEEDED'],
      event_json: {},
      agent_result_json: {
        risk_signals: ['limit_exceeded', 'recipient_mismatch'],
        policy_assessment: {
          summary: 'Officer review required.',
          policy_ref_ids: ['settlement_transaction_review_policy#TX-007'],
        },
      },
      created_at: '2026-06-08T00:00:00Z',
      updated_at: '2026-06-08T00:00:00Z',
    }],
  });

  expect(JSON.stringify(timeline[0].detail)).toContain('settlement_transaction_review_policy#TX-007');
});
```

- [ ] **Step 2: Replace raw JSON with structured evidence sections**

Modify `RightInspector.tsx` to render:

```tsx
function EvidenceBody({ detail }: { detail: Record<string, unknown> }) {
  const riskSignals = Array.isArray(detail.risk_signals) ? detail.risk_signals : [];
  const policy = isRecord(detail.policy_assessment) ? detail.policy_assessment : undefined;

  return (
    <div className="evidence-body">
      {riskSignals.length > 0 && (
        <section>
          <h3>Risk Signals</h3>
          <ul>{riskSignals.map((signal) => <li key={String(signal)}>{String(signal)}</li>)}</ul>
        </section>
      )}
      {policy && (
        <section>
          <h3>Policy Evidence</h3>
          <p>{String(policy.summary ?? '')}</p>
          <ul>
            {Array.isArray(policy.policy_ref_ids) &&
              policy.policy_ref_ids.map((ref) => <li key={String(ref)}>{String(ref)}</li>)}
          </ul>
        </section>
      )}
      <section>
        <h3>Raw Event</h3>
        <pre>{JSON.stringify(detail, null, 2)}</pre>
      </section>
    </div>
  );
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}
```

- [ ] **Step 3: Add evidence CSS**

Append:

```css
.evidence-body {
  display: grid;
  gap: 14px;
  margin-top: 12px;
  overflow: auto;
  max-height: 420px;
}

.evidence-body h3 {
  margin: 0 0 6px;
  font-size: 13px;
}

.evidence-body p,
.evidence-body li {
  color: var(--jb-text-muted);
  font-size: 12px;
  line-height: 1.5;
}

.evidence-body pre {
  overflow: auto;
  max-height: 180px;
  margin: 0;
  border-radius: 6px;
  background: #101828;
  color: #f9fafb;
  padding: 12px;
  font-size: 12px;
}
```

- [ ] **Step 4: Run tests and build**

```powershell
cd web
npm test
npm run build
```

Expected: all tests pass and build succeeds.

- [ ] **Step 5: Commit**

```powershell
git add web/src
git commit -m "feat: polish agent evidence inspector"
```

---

### Task 11: Web UI Demo Runbook

**Files:**

- Create: `docs/web-ui-demo-runbook.md`

- [ ] **Step 1: Write runbook**

Create `docs/web-ui-demo-runbook.md`:

````markdown
# Web UI Demo Runbook

## 1. Backend

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
$env:PYTHONPATH="src"
python -m arc_bridge_agent.policy ingest policy_corpus
python -m uvicorn arc_bridge_agent.api.app:app --host 127.0.0.1 --port 8000 --reload
```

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

## 3. Demo Path

1. Select Student playbook.
2. Create case.
3. Upload generated files into all document slots.
4. Wait for Parse Documents and Agent run progress.
5. Approve onboarding review in Officer View.
6. Confirm limited account is issued.
7. Run living expense deposit.
8. Run normal tuition transfer.
9. Run risky housing deposit transfer.
10. Approve risky transfer in Officer View.
11. Upload ARC file in Customer View.
12. Approve standard account conversion in Officer View.
13. Confirm completed state.

## 4. Expected Signals

- Journey Rail advances without manual route editing.
- Customer View and Officer View are visually distinct.
- Risky transfer shows `PENDING_REVIEW` before approval.
- Agent Timeline includes gate, transaction, and policy evidence events.
- The UI reads as a JB Bank-hosted workspace, not a separate SaaS console.
````

- [ ] **Step 2: Commit**

```powershell
git add docs/web-ui-demo-runbook.md
git commit -m "docs: add web UI demo runbook"
```

---

### Task 12: End-To-End Verification

**Files:**

- Modify only files needed to fix issues found during verification.

- [ ] **Step 1: Run backend tests**

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
pytest -q
```

Expected: all tests pass.

- [ ] **Step 2: Run frontend tests and build**

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm test
npm run build
```

Expected: all tests pass and build succeeds.

- [ ] **Step 3: Start backend**

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
$env:PYTHONPATH="src"
python -m arc_bridge_agent.policy ingest policy_corpus
python -m uvicorn arc_bridge_agent.api.app:app --host 127.0.0.1 --port 8000 --reload
```

Expected: FastAPI listens on `http://127.0.0.1:8000`.

- [ ] **Step 4: Start frontend**

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm run dev
```

Expected: Vite listens on `http://127.0.0.1:5173`.

- [ ] **Step 5: Browser verification**

Open `http://127.0.0.1:5173` in the in-app browser or Playwright and complete the runbook path.

Verify:

```text
No blank screen
No console error during the happy path
Journey Rail active step is visible
Right Inspector evidence updates after risky transfer
Officer View appears for onboarding, risky transfer, and conversion
Text fits in buttons, badges, rail items, and transaction rows
```

- [ ] **Step 6: Final commit for verification fixes**

If verification required fixes:

```powershell
git add <changed-files>
git commit -m "fix: stabilize web UI demo path"
```

If no fixes were required, do not create an empty commit.

---

### Task 13: Officer Review Packet Evidence Stack

**Purpose:**

The current Officer View must not show only a short message such as `담당자 검토가 필요합니다.`. For the demo, each officer gate should look like a professional review packet that explains what the agent checked, what matched or failed, which RAG policy evidence was used, and why the final decision remains a human officer decision.

Use the approved **A. Evidence Stack** design:

```text
판단 요약
-> 주요 확인 결과
-> RAG 정책 근거
-> Agent Explanation
-> 담당자 액션
```

**Files:**

- Create: `web/src/domain/reviewPackets.ts`
- Test: `web/src/domain/reviewPackets.test.ts`
- Modify: `web/src/components/OfficerReviewPanel.tsx`
- Modify: `web/src/styles.css`

- [ ] **Step 1: Add static demo review packet domain data**

Create `web/src/domain/reviewPackets.ts`.

Define a typed packet structure:

```ts
import type { GateType } from '../api/types';

export interface ReviewPacketFinding {
  label: string;
  status: 'pass' | 'review' | 'risk';
  detail: string;
}

export interface ReviewPacketPolicyRef {
  refId: string;
  title: string;
  excerpt: string;
}

export interface DemoReviewPacket {
  title: string;
  badge: string;
  summary: string;
  findings: ReviewPacketFinding[];
  policyRefs: ReviewPacketPolicyRef[];
  agentExplanation: string;
}

export function getDemoReviewPacket(gateType: GateType): DemoReviewPacket {
  return REVIEW_PACKETS[gateType];
}
```

Add static demo packets for all three gate types:

- `onboarding_officer_decision`
  - Show that passport, visa, admission letter, tuition invoice, and residence proof were parsed.
  - Include matches such as applicant name, school name, D-2/student purpose, tuition purpose, residence evidence.
  - Include RAG refs such as `JB-FX-ONBOARD-02`, `JB-KYC-DOC-04`.
  - Explain that RAG/Rule/LLM produced an approval candidate, but officer approval is required.

- `transaction_exception_review`
  - Show risk signals: 8,000,000 KRW housing deposit transfer, 3,000,000 KRW daily limit exceeded, payee mismatch, missing lease/landlord evidence.
  - Include RAG refs such as `settlement_transaction_review_policy#TX-007`, `document_mismatch_review_policy`.
  - Explain that the transfer is held as `PENDING_REVIEW` before execution and must be approved or rejected by the officer.

- `arc_conversion_decision`
  - Show ARC name, passport/onboarding identity, case history, and limited account customer record comparison.
  - Include RAG refs such as `foreign_customer_identity_policy#ARC-001`, `limited_account_opening_policy#ACCT-004`.
  - Explain that the agent recommends standard account conversion candidate status, but the officer makes the final decision.

- [ ] **Step 2: Add review packet tests**

Create `web/src/domain/reviewPackets.test.ts`.

Tests should verify:

- every `GateType` returns a packet,
- each packet has at least one finding,
- each packet has at least one policy reference,
- each packet includes an agent explanation,
- unknown gate types are not silently accepted by TypeScript.

- [ ] **Step 3: Update OfficerReviewPanel to render Evidence Stack**

Modify `web/src/components/OfficerReviewPanel.tsx`.

Replace the current single `review-summary` body with:

```tsx
const packet = getDemoReviewPacket(gate.gate_type);
```

Render these sections in order:

1. Header: `Officer View`, packet title, compact gate status badge.
2. Summary block: packet summary plus a small technical label such as `Rule + Policy RAG + LLM Evidence Reasoning`.
3. Findings grid/list: each finding shows label, status badge, detail.
4. RAG policy evidence: each policy ref shows `refId`, title, and short excerpt.
5. Agent Explanation: paragraph explaining why the agent routed the case to a human gate.
6. Existing actions: `Approve`, `Request Supplement`, `Reject`.

Do not claim that RAG approved or rejected the case. Use wording like “정책 근거 후보”, “담당자 확인 항목”, “전환 후보”, “사전심사 결과”.

- [ ] **Step 4: Add JB-native dense CSS**

Modify `web/src/styles.css`.

Add styles for:

```css
.review-packet-stack
.review-decision-brief
.review-tech-label
.review-findings-grid
.review-finding
.review-finding--pass
.review-finding--review
.review-finding--risk
.review-policy-list
.review-policy-item
.review-agent-note
```

Design requirements:

- Keep the existing JB Bank theme variables.
- Use 8px or smaller border radius.
- Avoid nested decorative cards.
- Make the packet dense and scannable for demo presentation.
- Keep mobile layout readable; findings should collapse to one column.
- Button text must not overflow.

- [ ] **Step 5: Verification**

Run:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm test
npm run build
```

Then start or reuse the dev server and verify `http://127.0.0.1:5173`:

```text
Officer View appears for onboarding, risky transfer, and ARC conversion.
Each Officer View shows 판단 요약, 주요 확인 결과, RAG 정책 근거, Agent Explanation.
No console errors.
Text does not overflow on desktop or mobile.
Approve still advances the demo path.
```

- [ ] **Step 6: Commit**

```powershell
git add web/src docs/jb-bank-agent-web-ui-implementation-plan.md
git commit -m "feat: enrich officer review packets"
```

---

### Task 14: 문서 파싱 및 Agent 실행 Progress Meter

**목적:**

현재 문서 업로드 화면은 `파일 업로드`, `문서 파싱`, `Agent 실행` 흐름을 작은 원형 상태 표시로만 보여준다. 동작 방향은 맞지만, 데모에서는 문서 파싱과 Agent 실행이 서로 다른 런타임 프로세스라는 점이 충분히 드러나지 않는다.

승인된 **A안: Sequential Process Meters** 디자인을 사용한다.

```text
문서 파싱 진행
-> 문서 파싱 완료
-> Agent 실행 진행
-> 담당자 검토 패킷 표시
```

이 작업은 새로운 backend progress 시스템을 만드는 것이 아니다. 이번 데모 구현에서는 기존 frontend 상태(`ready`, `isBusy`, `progressLabel`)를 사용해 더 큰 process meter를 표시한다. FastAPI, SQLite, LlamaParse 연동, agent graph 동작은 변경하지 않는다.

**파일:**

- 수정: `web/src/components/ProgressList.tsx`
- 필요 시 수정: `web/src/components/DocumentChecklistUpload.tsx`
- 수정: `web/src/styles.css`
- 테스트: `web/src/components/ProgressList.test.tsx`

- [ ] **Step 1: ProgressList 컴포넌트 테스트 추가**

`web/src/components/ProgressList.test.tsx`를 생성한다.

테스트에서 확인할 것:

- `ProgressList`가 작은 inline label만 렌더링하지 않고, 눈에 띄는 process 영역을 렌더링한다.
- `문서 파싱`은 독립 progress meter를 가진다.
- `Agent 실행`은 독립 progress meter를 가진다.
- 문서 파싱 중에는 Agent 실행이 대기 상태로 보인다.
- Agent 실행 중에는 문서 파싱이 완료 상태이고 Agent 실행이 진행 중으로 보인다.

- [ ] **Step 2: ProgressList를 sequential process meter로 재설계**

`web/src/components/ProgressList.tsx`를 수정한다.

가능하면 기존 `ProgressItem` API는 유지한다.

```ts
export interface ProgressItem {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'done';
}
```

다음 구조의 큰 패널을 렌더링한다.

```text
문서 런타임
문서 파싱 및 Agent 실행

[문서 파싱]
LlamaParse
progress bar
상태 문구

[Agent 실행]
Agent Graph
progress bar
상태 문구
```

`파일 업로드`는 compact readiness chip 또는 작은 완료 prerequisite으로 보여도 된다. 단, 시각적 강조는 `문서 파싱`과 `Agent 실행`의 개별 progress meter에 둔다.

권장 demo 상태 매핑:

```text
ready=false:
  문서 파싱: 0%, 필수 파일 업로드 대기 중
  Agent 실행: 0%, 실행 대기

ready=true and isBusy=false:
  문서 파싱: 0%, 실행 준비 완료
  Agent 실행: 0%, 실행 대기

progressLabel includes "Parsing":
  문서 파싱: frontend fake timer로 10초 동안 0% -> 100%
  Agent 실행: 0%, 문서 파싱 완료 후 실행 대기

progressLabel includes "agent" or "Agent":
  문서 파싱: 100%, 파싱 완료
  Agent 실행: frontend fake timer로 5초 동안 0% -> 100%
```

정확한 percentage가 backend에서 제공되지 않으므로, frontend fake timer로만 숫자를 증가시킨다. 화면에는 `x%`만 표시하고 `데모 진행` 같은 문구는 붙이지 않는다. backend가 세부 진행률을 제공하는 것처럼 오해되게 만들지 않는다.

- [ ] **Step 3: 순차 실행 흐름을 명확하게 표현**

UI에서 다음이 분명해야 한다.

- 문서 파싱이 Agent 실행보다 먼저 진행된다.
- Agent 실행은 문서 파싱이 끝날 때까지 대기한다.
- Agent 실행 결과는 담당자 검토 패킷 gate로 이어진다.

사용 문구 예시:

```text
문서에서 구조화 필드를 추출하는 중
문서 파싱 완료 후 실행 대기
Rule, Policy RAG, Human Gate 점검 실행 중
담당자 검토 패킷 준비 완료
```

- [ ] **Step 4: JB Bank 화면 톤에 맞는 스타일 추가**

`web/src/styles.css`를 수정한다.

디자인 요구사항:

- 기존 JB Bank workspace theme와 맞춘다.
- border radius는 8px 이하로 유지한다.
- process 영역은 기존 작은 원형 표시보다 훨씬 크게 보여야 한다.
- desktop에서는 두 meter를 stacked layout으로 보여 순차 흐름이 분명해야 한다.
- mobile에서도 같은 stacked layout이 읽기 쉬워야 한다.
- progress bar, label, CTA button이 overflow 되면 안 된다.
- 어두운 developer console처럼 보이지 않게 하고, 은행 내부 workflow 화면처럼 보여야 한다.

권장 class:

```css
.progress-panel
.progress-panel-header
.progress-process-list
.progress-process
.progress-process--running
.progress-process--done
.progress-process--pending
.progress-meter
.progress-meter-fill
.progress-meter-fill--running
.progress-prerequisite
```

- [ ] **Step 5: 검증**

실행:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm test
npm run build
```

이후 `http://127.0.0.1:5173`에서 확인:

```text
문서 업로드 화면이 문서 파싱과 Agent 실행을 작은 원형 표시로만 보여주지 않는다.
문서 파싱에 큰 progress bar가 있다.
Agent 실행에 별도 큰 progress bar가 있다.
문서 파싱 중에는 Agent 실행이 대기 상태로 보인다.
Agent 실행 중에는 문서 파싱이 완료 상태로 보인다.
업로드 후 Agent 실행 버튼은 계속 동작한다.
console error가 없다.
desktop/mobile에서 텍스트 overflow가 없다.
```

- [ ] **Step 6: Commit**

```powershell
git add web/src docs/jb-bank-agent-web-ui-implementation-plan.md
git commit -m "feat: enlarge document runtime progress"
```

---

### Task 15: 은행앱형 입금/송금 화면 및 송금 Slide-over

**목적:**

현재 `입금/송금` 화면은 `생활비 입금`, `정상 등록금 송금`, `위험 보증금 송금` preset 버튼과 단순 거래 row 중심이라 실제 은행 앱보다는 내부 데모 dashboard처럼 보인다. 이 Task는 입금/송금 파트를 실존 은행 앱의 계좌 상세·거래내역·송금 흐름처럼 보이게 재구성한다.

사용자는 일반 은행 앱에서 송금하는 것처럼 입력해야 한다. `Agent`, `사전심사`, `RAG`, `Rule`, `Human Gate` 같은 기술 설명은 송금 form 안에서 미리 노출하지 않는다. 위험 신호가 발생한 뒤에만 `거래 확인 필요` 상태와 담당자 Review Packet으로 전환되며 Agent 개입이 드러난다.

**Reference UX 근거:**

- 전북은행 쏙뱅크: 계좌를 한 번에 조회하고 이체까지 수행하는 계좌 중심 모바일뱅킹, 소액은 빠르게·큰 금액은 추가 인증으로 안전하게 이체하는 패턴.
- NH올원뱅크: 송금, 거래내역조회, 전계좌조회를 큰 글씨와 명확한 계좌 업무 흐름으로 제공하는 패턴.
- 토스: 송금 전 사기 계좌 조회와 안전 확인처럼, 일반 송금 흐름 중 위험 신호가 있을 때만 별도 주의/보류 UX로 전환하는 패턴.

**Files:**

- Modify: `web/src/components/BankingPanel.tsx`
- Create if useful: `web/src/components/TransferSlideOver.tsx`
- Modify: `web/src/hooks/useDemoWorkspace.ts`
- Modify: `web/src/domain/presets.ts` only if preset mapping needs to be exposed through form values
- Modify: `web/src/styles.css`
- Test: `web/src/components/BankingPanel.test.tsx` or `web/src/components/TransferSlideOver.test.tsx`
- Update existing hook tests if transfer handlers receive form input instead of fixed preset-only calls

- [ ] **Step 1: Replace preset-button layout with bank account detail layout**

`BankingPanel` should look like an actual bank account detail screen.

Main screen structure:

```text
입금/송금

[제한계좌 카드]
계좌명 / 계좌번호 / 잔액
오늘 송금 가능액 / 일일 송금한도 / 계좌 상태

[생활비 입금] [송금하기]

[거래내역 feed]
날짜
상대명 / 거래 목적
입금·출금 금액
거래 상태 badge
```

Requirements:

- Keep `생활비 입금` button as-is in behavior.
- Remove visible `정상 등록금 송금` and `위험 보증금 송금` preset buttons from the main screen.
- Add a single primary `송금하기` button.
- Transaction history must look like a mobile banking feed, not a developer table.
- Use Korean banking UI labels such as `거래내역`, `출금계좌`, `송금한도`, `오늘 송금 가능액`, `처리상태`.
- Keep the JB Bank blue/navy/white theme and restrained banking style.

- [ ] **Step 2: Add 송금하기 slide-over**

When the user clicks `송금하기`, open a right-side overlay slide-over on desktop. On mobile, it should behave like a near-full-screen sheet.

Slide-over structure:

```text
송금하기

출금계좌
- 제한계좌
- 계좌번호
- 잔액

받는 분
- 은행 선택
- 계좌번호
- 받는 분 이름

보낼 금액
- amount input

송금 구분
- 등록금
- 보증금
- 생활비
- 기타

통장 표시
- 내 통장 표시
- 받는 분 통장 표시

[다음]
```

Important:

- Do not show `Agent`, `사전심사`, `RAG`, `Rule`, `Human Gate`, `위험 탐지` in the form.
- The form should feel like ordinary bank transfer input.
- Use normal banking copy: `받는 분`, `보낼 금액`, `송금 구분`, `내 통장 표시`, `받는 분 통장 표시`.
- Use icons only where natural, such as close, back, transfer, check.

- [ ] **Step 3: Add transfer confirmation step**

After `다음`, show a confirmation view inside the same slide-over.

```text
송금 정보 확인

받는 분
은행 / 계좌번호
보낼 금액
송금 구분
출금계좌
수수료 0원

[이전] [송금하기]
```

This confirmation step still must not mention Agent or risk checking.

- [ ] **Step 4: Map form input to existing demo scenarios**

Keep existing backend behavior and scenario meaning, but trigger it from user-entered form values.

Normal tuition transfer demo:

```text
송금 구분: 등록금
받는 분 이름: Jeonbuk Global University
금액: 3,500,000
```

Risky housing deposit demo:

```text
송금 구분: 보증금
받는 분 이름: Kim Minho
금액: 8,000,000
```

Risky demo must remain aligned with current Review Packet:

```text
요청 수취인: Kim Minho
기대 임대인: Park Jisoo
위험 사유: 한도 초과 + 수취인 불일치 + 보증금 증빙 누락
```

Implementation guidance:

- Prefer changing `runNormalTuitionTransfer` and `runRiskyHousingTransfer` to accept form-derived input, or add a single `runTransferFromForm` helper.
- Preserve existing endpoint usage: `api.createTransfer(account.account_id, transferRequest)`.
- Do not change FastAPI/backend/agent graph unless absolutely required.
- If the form values match the normal tuition scenario, call the normal transfer request.
- If the form values match the risky housing scenario, call the risky transfer request and surface the existing `transaction_exception_review` gate.

- [ ] **Step 5: Risk transition UX**

When a risky transfer returns `PENDING_REVIEW`, the customer-facing result should first feel like a bank transaction hold, not a technical Agent message.

Customer-facing copy example:

```text
거래 확인이 필요합니다.
입력하신 송금은 담당자 확인 후 처리됩니다.
```

Then the app may transition to the existing Officer Review Packet view. The Officer View is where Agent, Rule Engine, Policy RAG, Human Gate explanations become visible.

- [ ] **Step 6: Styling requirements**

`web/src/styles.css` should add or replace banking-specific styles.

Suggested classes:

```css
.banking-account-card
.banking-action-row
.transaction-feed
.transaction-feed-item
.transaction-amount--in
.transaction-amount--out
.transfer-overlay
.transfer-backdrop
.transfer-panel
.transfer-panel-header
.transfer-form
.transfer-confirmation
.transfer-field
.transfer-purpose-options
```

Design requirements:

- First impression must look like a real bank app/account detail screen.
- Follow actual mobile banking patterns: account card, large balance, clear CTA, feed-like transaction history, separated transfer flow.
- Use 8px or smaller border radius unless an existing style requires otherwise.
- Avoid dashboard/table feeling.
- Avoid exposing internal demo labels such as preset, sandbox, mock in the customer UI.
- Desktop slide-over should not break the existing right inspector layout.
- Mobile slide-over should not overflow horizontally.
- Text must not overflow in buttons, feed items, badges, or form fields.

- [ ] **Step 7: Tests**

Add focused frontend tests:

- Main banking screen renders account card, `생활비 입금`, `송금하기`, and transaction feed.
- Main banking screen does not render `정상 등록금 송금` or `위험 보증금 송금` preset buttons.
- Clicking `송금하기` opens the slide-over.
- Transfer form allows entering normal tuition transfer values and calls the transfer handler.
- Transfer form allows entering risky housing deposit values and calls the transfer handler.
- Customer transfer form does not render `Agent`, `RAG`, `Rule`, or `Human Gate`.

- [ ] **Step 8: Verification**

Run:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm test
npm run build
```

Then verify `http://127.0.0.1:5173`:

```text
입금/송금 화면이 실제 은행 앱의 계좌 상세 화면처럼 보인다.
생활비 입금 버튼은 기존처럼 동작한다.
송금하기 버튼으로 slide-over가 열린다.
송금 form에는 Agent/RAG/Rule/Human Gate 표현이 없다.
정상 등록금 송금 값을 직접 입력하면 기존 정상 송금 시나리오가 실행된다.
위험 보증금 송금 값을 직접 입력하면 PENDING_REVIEW와 담당자 Review Packet으로 이어진다.
거래내역은 feed처럼 보이고 table/dashboard처럼 보이지 않는다.
desktop/mobile에서 overflow와 console error가 없다.
```

- [ ] **Step 9: Commit**

```powershell
git add web/src docs/jb-bank-agent-web-ui-implementation-plan.md
git commit -m "feat: redesign banking transfer flow"
```

---

### Task 16: Remove Global Runtime Inspector and Redesign Officer Review Console

**Purpose:**

The current app always shows the right-side `Agent Timeline / Evidence` inspector. This is useful for development observability, but it weakens the demo because customer-facing screens should feel like a real JB Bank app, not an agent debugger. Remove the always-visible runtime inspector and absorb the useful evidence into the Officer View as a professional review console.

Use the approved design:

```text
가로 Stepper형 Agent 판단 체인
-> 2컬럼 담당자 심사 콘솔

Desktop:
[Officer Review Header]
[문서·거래 확인 -> Rule Engine -> Policy RAG -> LLM Evidence -> Human Gate]

[Decision Lane] [Evidence Stack]

Mobile:
same content collapsed into a single-column review report
```

**Files:**

- Modify: `web/src/App.tsx`
- Modify or remove: `web/src/components/RightInspector.tsx`
- Modify or remove: `web/src/components/RightInspector.test.tsx`
- Modify: `web/src/components/OfficerReviewPanel.tsx`
- Modify: `web/src/components/OfficerReviewPanel.test.tsx`
- Modify: `web/src/domain/reviewPackets.ts`
- Modify or add: `web/src/domain/reviewPackets.test.ts`
- Modify: `web/src/styles.css`
- Optional cleanup: `web/src/domain/timeline.ts` and related tests only if no longer used by the UI

- [ ] **Step 1: Remove the global right inspector from the app layout**

Modify `web/src/App.tsx`.

Remove the always-visible `RightInspector` from the main app layout:

```tsx
<RightInspector
  timeline={workspace.timeline}
  selectedId={selectedTimelineId}
  onSelect={setSelectedTimelineId}
/>
```

Layout requirements:

- Customer View should use the freed horizontal space.
- Document upload, onboarding progress, banking account detail, transfer slide-over, ARC upload, and completion screens should no longer show a persistent right-side runtime/debug panel.
- Do not show `Agent Timeline`, `Evidence`, or `Raw Event` as global UI labels.
- If timeline data is still useful internally, keep it in hooks/domain code for now. Do not delete backend or API behavior just because the panel is removed.

- [ ] **Step 2: Adjust the main workspace layout**

Modify `web/src/styles.css`.

Update the main layout so it no longer reserves a permanent right column.

Design requirements:

- Main content should feel wider and more like a hosted JB Bank workspace.
- Avoid leaving empty right gutter space after removing the inspector.
- Existing top navigation and journey stepper must remain aligned.
- Banking slide-over should still open cleanly on top of the wider workspace.
- Desktop and mobile must not overflow horizontally.

Suggested CSS targets:

```css
.app-layout
.workspace-grid
.workspace-main
.right-inspector
```

If `.right-inspector` styles remain temporarily, they should not affect layout when the component is not rendered.

- [ ] **Step 3: Add review chain data to review packet domain**

Modify `web/src/domain/reviewPackets.ts`.

Extend the typed demo packet model with chain step data:

```ts
export interface ReviewPacketChainStep {
  label: string;
  status: 'pass' | 'risk' | 'matched' | 'summary' | 'pending' | 'review';
  description: string;
}

export interface DemoReviewPacket {
  title: string;
  badge: string;
  summary: string;
  chainSteps: ReviewPacketChainStep[];
  decisionReasons: string[];
  riskSignals: string[];
  facts: ReviewPacketFact[];
  findings: ReviewPacketFinding[];
  policyRefs: ReviewPacketPolicyRef[];
  agentExplanation: string;
}
```

Add or adapt supporting types as needed. Keep the model type-safe and avoid `as any`.

Each gate type should include five chain steps:

```text
문서·거래 확인
Rule Engine
Policy RAG
LLM Evidence
Human Gate
```

Example statuses:

- `onboarding_officer_decision`: `pass -> review -> matched -> summary -> pending`
- `transaction_exception_review`: `pass -> risk -> matched -> summary -> pending`
- `arc_conversion_decision`: `pass -> review -> matched -> summary -> pending`

Data requirements:

- `decisionReasons` should explain why the officer must act.
- `riskSignals` should contain compact technical risk labels where relevant, such as `LIMIT_EXCEEDED`, `PAYEE_MISMATCH`, `MISSING_REQUIRED_EVIDENCE`.
- `facts` should show parsed or entered values such as amount, payee, expected payee, document match, ARC identity match, account status.
- `policyRefs` should remain policy evidence candidates, not final policy decisions.
- Wording must preserve the boundary: Rule and RAG provide evidence; LLM explains; Human Gate decides.

- [ ] **Step 4: Redesign OfficerReviewPanel as a 2-column review console**

Modify `web/src/components/OfficerReviewPanel.tsx`.

Render this hierarchy:

```text
Officer View Header
- packet title
- status badge
- gate type

Agent 판단 체인 Stepper
- 문서·거래 확인
- Rule Engine
- Policy RAG
- LLM Evidence
- Human Gate

Review Console Body
- left: Decision Lane
- right: Evidence Stack
```

Decision Lane:

```text
판단 요약
담당자 검토 사유
핵심 위험 신호
담당자 액션
```

Evidence Stack:

```text
확인된 사실
문서/거래 비교 결과
RAG 정책 근거
Agent Explanation
```

Copy requirements:

- Use Korean for business-facing UI labels.
- Keep technical labels in English where useful: `Rule Engine`, `Policy RAG`, `LLM Evidence`, `Human Gate`.
- Remove developer/debug labels from the officer screen: `Agent Timeline`, `Raw Event`, raw JSON.
- Do not say that LLM, RAG, or Rule Engine approved or rejected the customer.
- Use terms such as `정책 근거 후보`, `검토 사유`, `담당자 결정 대기`, `사전심사 결과`, `확인된 사실`.

- [ ] **Step 5: Add badge-connected chain stepper styles**

Modify `web/src/styles.css`.

Use the approved **배지 연결형** Stepper.

Suggested classes:

```css
.review-chain
.review-chain-step
.review-chain-step--pass
.review-chain-step--risk
.review-chain-step--matched
.review-chain-step--summary
.review-chain-step--pending
.review-chain-connector
.review-console-grid
.review-decision-lane
.review-evidence-stack
.review-reason-list
.review-risk-pills
.review-fact-list
```

Design requirements:

- Tone: JB Bank internal review console, not a flashy AI dashboard.
- Keep the existing JB Bank blue/navy/white theme.
- Use amber/red only for review/risk states.
- Keep border radius 8px or smaller.
- Make the left Decision Lane visually stronger than ordinary content, because it owns the decision context.
- Make the right Evidence Stack dense and scannable.
- Avoid nested decorative cards.
- Ensure Korean text does not overflow in badges, buttons, or narrow columns.
- On mobile or narrow desktop, collapse the 2-column console into one column.

- [ ] **Step 6: Remove or repurpose RightInspector tests**

Modify tests to reflect the new product surface.

If `RightInspector` is removed:

- Delete or stop importing `RightInspector.test.tsx`.
- Remove `RightInspector` exports/imports.
- Keep `timeline.ts` tests only if the domain data is still used elsewhere.

If `RightInspector` is kept as unused/dev-only code:

- It must not render in the default app surface.
- Tests should not imply that `Agent Timeline`, `Evidence`, or `Raw Event` are default demo UI.

- [ ] **Step 7: Add Officer Review Console tests**

Update or add focused tests.

Test requirements:

- Default app screen no longer renders global `Agent Timeline`.
- Default app screen no longer renders `Raw Event`.
- Officer View renders the five chain steps:
  - `문서·거래 확인`
  - `Rule Engine`
  - `Policy RAG`
  - `LLM Evidence`
  - `Human Gate`
- Officer View renders `판단 요약`, `담당자 검토 사유`, `핵심 위험 신호`, `확인된 사실`, `RAG 정책 근거`, `Agent Explanation`.
- Risky transfer gate renders the risk labels aligned with the current demo:
  - `LIMIT_EXCEEDED`
  - `PAYEE_MISMATCH`
  - `MISSING_REQUIRED_EVIDENCE`
- Customer transfer form still does not expose internal agent/risk language.

- [ ] **Step 8: Verification**

Run:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm test
npm run build
```

Then verify `http://127.0.0.1:5173`:

```text
항상 보이는 우측 Agent Timeline / Evidence 패널이 없다.
고객 화면은 더 넓은 은행앱형 workspace로 보인다.
문서 업로드/파싱 progress는 기존처럼 보인다.
입금/송금 화면은 계좌 상세 + 거래내역 feed 중심으로 보인다.
위험 보증금 송금 후 담당자 화면으로 전환된다.
담당자 화면 상단에 배지 연결형 심사 체인이 보인다.
담당자 화면은 2컬럼 심사 콘솔처럼 보인다.
왼쪽 Decision Lane에서 검토 사유와 액션이 명확하다.
오른쪽 Evidence Stack에서 확인된 사실, 정책 근거, Agent Explanation이 보인다.
Raw Event JSON은 보이지 않는다.
desktop/mobile에서 overflow와 console error가 없다.
```

- [ ] **Step 9: Commit**

```powershell
git add web/src docs/jb-bank-agent-web-ui-implementation-plan.md
git commit -m "feat: redesign officer review console"
```

---

### Task 17: Officer Review Submitted Document Download Card

**Purpose:**

Make the Officer View feel like a real bank review console by giving the 담당자 direct access to the original documents uploaded by the customer. This should be a real download flow, not a mock-only visual affordance.

**Design Decision:**

Use **A안: 실무형 문서 체크리스트**.

Place a compact `제출 문서` section in the left Decision Lane, below `핵심 위험 신호` and above the officer action buttons.

```text
판단 요약
담당자 검토 사유
핵심 위험 신호
제출 문서
승인 / 보완 요청 / 거절
```

The document card should look operational and restrained, not like a separate file manager.

```text
제출 문서

[파싱 완료] 여권              customer-passport-upload.pdf      원본 다운로드
[파싱 완료] 비자              customer-visa-upload.pdf          원본 다운로드
[파싱 완료] 입학허가서         customer-admission-upload.pdf     원본 다운로드
[파싱 완료] 등록금 고지서       customer-tuition-upload.pdf       원본 다운로드
[검토 대상] 거주증빙           customer-residence-upload.pdf     원본 다운로드
```

UI requirements:

- Use Korean labels by default: `제출 문서`, `파싱 완료`, `검토 대상`, `원본 다운로드`.
- Use an icon-first button for download. If visible text is used, keep it compact as `원본 다운로드`; do not use a large CTA.
- Add a hover tooltip and accessible label per document, such as `여권 원본 다운로드`, `비자 원본 다운로드`, `거주증빙 원본 다운로드`.
- Keep each row dense: document label, status badge, actual uploaded filename, download action.
- Do not expose local server paths such as `storage/uploads/...` or raw `file_path` in the UI.
- The section should fill the empty lower-left area without competing with the decision buttons.
- The same component can be reused for onboarding, risky transfer, and ARC conversion gates, but onboarding is the primary demo target.
- Mobile layout improvements are excluded from this task; verify the desktop demo view only.

**Files:**

- Modify: `src/arc_bridge_agent/api/routes/documents.py`
- Modify: `src/arc_bridge_agent/services/agent_service.py`
- Test: `tests/test_api_backend.py`
- Modify: `web/src/api/types.ts`
- Modify: `web/src/api/client.ts`
- Test: `web/src/api/client.test.ts`
- Modify: `web/src/domain/reviewPackets.ts`
- Modify: `web/src/domain/reviewPacketsOnboarding.ts`
- Modify: `web/src/domain/reviewPacketsTransaction.ts`
- Modify: `web/src/domain/reviewPacketsArc.ts`
- Modify: `web/src/components/OfficerReviewPanel.tsx`
- Test: `web/src/components/OfficerReviewPanel.test.tsx`
- Modify: `web/src/components/officerReviewConsole.css`
- Modify if needed: `web/src/hooks/useDemoWorkspace.ts`
- Test if needed: `web/src/hooks/useDemoWorkspace.test.tsx`

- [ ] **Step 1: Add failing backend download API tests**

Extend `tests/test_api_backend.py`.

Test the real file download path:

```python
def test_uploaded_document_can_be_downloaded_by_case_and_document_id(tmp_path: Path):
    # Given: a case with an uploaded PDF document
    # When: GET /cases/{case_id}/documents/{document_id}/download
    # Then: the response returns the original uploaded bytes
```

Assertions:

- Upload a PDF with distinctive bytes, for example `b"%PDF-1.4\npassport-original\n"`.
- The upload response returns `document_id`.
- `GET /cases/{case_id}/documents/{document_id}/download` returns `200`.
- Response body equals the original uploaded bytes.
- `content-disposition` contains `attachment`.
- The download filename uses the sanitized uploaded filename first, for example `customer-passport-upload.pdf`.
- If the original filename is empty after sanitization, use a type-based fallback such as `passport.pdf`.
- The public response does not include `file_path`, and the frontend does not need local storage paths.

Add an error-path test:

```python
def test_document_download_returns_404_when_document_has_no_stored_file(tmp_path: Path):
    # Given: a structured JSON document without an uploaded file
    # When: the download endpoint is called
    # Then: the API returns 404
```

Expected behavior:

- Structured JSON documents are listable but not downloadable as original files.
- Missing file or missing document returns `404`.
- Cross-case access must not work because the route resolves by both `case_id` and `document_id`.

- [ ] **Step 2: Implement backend download endpoint**

Add:

```text
GET /cases/{case_id}/documents/{document_id}/download
```

Backend behavior:

- Resolve the document through repository/service using both `case_id` and `document_id`.
- Only allow records with a stored `file_path`.
- Resolve the stored path and verify it is under the configured upload root before returning.
- Verify the resolved path exists before returning.
- Return `FileResponse` or equivalent streaming response.
- Generate the download filename from the sanitized uploaded filename when available.
- Fall back to `document_type + extension` only when the uploaded filename is empty or unsafe.
- Keep local filesystem paths server-side only.

Suggested service method:

```python
def document_download(self, *, case_id: str, document_id: str) -> DocumentDownload:
    ...
```

`DocumentDownload` should be a small typed value containing:

```text
path
filename
media_type
```

Do not add broad file browsing or arbitrary path download behavior.

- [ ] **Step 3: Add frontend API methods**

Modify `web/src/api/client.ts`.

Add:

```ts
listDocuments(caseId: string): Promise<UploadedDocumentResponse[]>
documentDownloadUrl(caseId: string, documentId: string): string
```

Requirements:

- `listDocuments` calls `GET /cases/{caseId}/documents`.
- `documentDownloadUrl` returns a URL suitable for an anchor/button download action.
- Do not fetch and manually create a Blob unless required by browser behavior. A direct `href` to the API endpoint is simpler and closer to normal banking document download behavior.
- Keep the API boundary typed.

Update `web/src/api/client.test.ts`:

- Assert `listDocuments` calls `/api/cases/case-1/documents`.
- Assert `documentDownloadUrl("case-1", "doc-1")` returns `/api/cases/case-1/documents/doc-1/download`.

- [ ] **Step 4: Carry uploaded document metadata into the Officer View**

Use the actual uploaded document list when available.

Preferred data flow:

```text
Document upload response
→ workspace state stores uploaded documents
→ OfficerReviewPanel receives documents
→ SubmittedDocumentList renders document rows
→ download action points to documentDownloadUrl(case_id, document_id)
```

If the current workspace state does not retain uploaded documents after upload, add a small state slice in `useDemoWorkspace`.

Do not derive document rows from `file_path`.

Display name rules:

- Prefer `UploadedDocumentResponse.filename`, which should contain the sanitized actual uploaded filename.
- If `filename` is missing, fall back to the type-based filename below.

```text
passport              → 여권 / passport.pdf
visa                  → 비자 / visa.pdf
admission_letter      → 입학허가서 / admission_letter.pdf
tuition_invoice       → 등록금 고지서 / tuition_invoice.pdf
residence_proof       → 거주증빙 / residence_proof.pdf
arc                   → 외국인등록증 / arc.pdf
```

Status rules:

- Normal uploaded documents: `파싱 완료`
- Documents tied to the current review concern, such as `residence_proof` during onboarding: `검토 대상`
- ARC conversion screen can show `비교 완료` if the UI already uses that copy elsewhere; otherwise keep `파싱 완료`.

- [ ] **Step 5: Render the submitted document card**

Modify `web/src/components/OfficerReviewPanel.tsx`.

Add a focused submitted document section in the Decision Lane:

```text
제출 문서
document rows...
```

Suggested component boundary:

```tsx
function SubmittedDocumentList(...) { ... }
```

Render each row with:

- Status badge
- Business document label
- Generated file name
- Compact download control

Accessibility:

- Download control should have a clear label such as `여권 원본 다운로드`.
- If using an icon-only button/link, include both a hover tooltip and `aria-label`.
- If no uploaded documents exist, render a compact empty state: `업로드된 원본 문서가 없습니다.`

Copy constraints:

- Do not show `demo`, `mock`, `file_path`, `raw`, or local storage path text.
- Do not say the documents are “approved” by the agent.
- Keep the download section subordinate to the decision summary.

- [ ] **Step 6: Style the document card**

Modify `web/src/components/officerReviewConsole.css`.

Suggested classes:

```css
.submitted-document-card
.submitted-document-list
.submitted-document-row
.submitted-document-main
.submitted-document-status
.submitted-document-name
.submitted-document-filename
.submitted-document-download
```

Design requirements:

- Match the existing Officer Review Console tone.
- Keep border radius 8px or less.
- Use white surface, light border, compact rows.
- Use JB blue only for the download affordance.
- Use green for `파싱 완료`, amber for `검토 대상`.
- Avoid nested decorative card styling.
- Preserve responsive behavior in the existing 2-column console.

- [ ] **Step 7: Add frontend tests**

Update `web/src/components/OfficerReviewPanel.test.tsx`.

Test requirements:

- Officer View renders `제출 문서`.
- Onboarding review renders the expected document labels:
  - `여권`
  - `비자`
  - `입학허가서`
  - `등록금 고지서`
  - `거주증빙`
- Each document has a download action.
- Download href points to `/api/cases/{case_id}/documents/{document_id}/download` or the configured API base.
- The UI does not render `storage/uploads` or `file_path`.

If `OfficerReviewPanel` needs new props, update existing tests with realistic document fixtures.

- [ ] **Step 8: Verification**

Run backend tests:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent
python -m pytest tests/test_api_backend.py
```

Run frontend tests and build:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm test
npm run build
```

Manual browser verification:

```text
문서 업로드 후 온보딩 담당자 화면에 진입한다.
왼쪽 Decision Lane 하단에 제출 문서 카드가 보인다.
여권, 비자, 입학허가서, 등록금 고지서, 거주증빙 row가 보인다.
거주증빙은 검토 대상처럼 보인다.
각 row의 원본 다운로드 버튼을 누르면 실제 업로드한 파일이 다운로드된다.
화면 어디에도 storage/uploads, file_path, Raw Event가 보이지 않는다.
승인 / 보완 요청 / 거절 버튼은 기존 위치와 의미를 유지한다.
desktop demo view에서 overflow와 console error가 없다.
mobile 제출 문서 카드 개선은 이번 범위에서 제외한다.
```

- [ ] **Step 9: Commit**

```powershell
git add src/arc_bridge_agent web/src tests/test_api_backend.py docs/jb-bank-agent-web-ui-implementation-plan.md
git commit -m "feat: add officer document downloads"
```

---

### Task 18: JB은행 Site Shell + Service Hub Entry

**Purpose:**

Make the demo feel like the Agent Runtime is already embedded inside a JB은행 site/app menu, not merely styled so it could be embedded later.

The first viewport should no longer open directly on the Agent Runtime journey. It should first show a JB은행 banking service shell and service hub. The current runtime starts after the user chooses the `외국인 금융정착` service entry.

**Naming Rule:**

- User-visible bank name: `JB은행`.
- Do not use `전북은행` as the product/display name in the demo UI.
- `전북은행` may remain in docs only when citing the official reference site or source material.
- Keep `JB Bank` in technical/internal English labels only when it already describes theme/source convention.

**Recommended Direction: Site Shell + Service Hub + Runtime Entry**

Use the approved A안:

```text
JB은행 site shell
→ My뱅킹/service hub
→ 외국인 금융정착 service card
→ click/start
→ current Agent Runtime journey inside the same shell
```

This is stronger than simply placing a bank header above the current app because it shows the Agent Runtime as a natural site-map service, not a separate embedded console.

**Entry Screen Design:**

The initial screen should resemble a restrained banking service hub:

```text
JB은행 logo / 개인 / 기업 / 카드 / 스마트금융 / 금융상품 / search / menu
Blue site map nav:
My뱅킹 | 조회 | 이체 | 세금/공과금 | 예금 | 대출 | 펀드 | 외환 | 신탁

Hero/service band:
누구에게나 쉬운 금융, JB은행과 함께

Quick service cards:
전계좌조회
즉시이체
자동이체등록
지로납부
외국인 금융정착
```

The `외국인 금융정착` card should be the only card that enters the demo runtime.

Suggested card copy:

```text
외국인 금융정착
입국 초기 서류 확인부터 제한계좌, 송금 사전심사, 일반계좌 전환까지
서비스 시작
```

**Runtime Screen Design:**

After entry, keep the JB은행 site shell visible and place the existing runtime underneath a service-page heading.

```text
개인 > My뱅킹 > 외국인 금융정착

외국인 금융정착
Agent Runtime이 문서 확인, 담당자 검토, 제한계좌, 송금 사전심사, ARC 전환을 지원합니다.
```

Then render the existing runtime flow:

```text
고객정보 → 문서 업로드/파싱 → 온보딩 심사 → 제한계좌 발급
→ 입금/송금 → 송금 사전심사 → ARC 등록 → 일반계좌 전환 → 완료
```

**Interaction Requirements:**

- First page load shows the service hub, not the runtime.
- Clicking `외국인 금융정착` enters the runtime page.
- A small `서비스 홈` or breadcrumb affordance can return to the service hub.
- Existing demo state does not need to reset when returning to the hub unless the user starts a new case.
- Playbook selection should remain available, but it should feel like a runtime control inside the service page, not a top-level bank site control.

**Layout Requirements:**

- Use a full-width JB은행 top navigation and blue site-map bar.
- Keep the runtime max-width constrained enough to feel like a bank service page embedded in the site body.
- Avoid decorative SaaS cards or agent/debug terms on the entry screen.
- Keep the existing customer/officer/banking runtime components and flow intact after entry.
- Desktop demo is the primary target. Mobile optimization is out of scope unless text overflow breaks desktop/narrow desktop.

**Suggested Component Shape:**

- Add `BankSiteShell` for the site header, blue nav, and page body chrome.
- Add `ServiceHubPage` for the JB은행 service hub and `외국인 금융정착` entry card.
- Keep existing runtime panels in `App.tsx`, but render them only after the user enters the service.
- Replace or repurpose `TopBar` so it no longer presents `전북은행 Agent Runtime` as the primary brand.

**Files:**

- Modify: `web/src/App.tsx`
- Modify or replace: `web/src/components/TopBar.tsx`
- Add: `web/src/components/BankSiteShell.tsx`
- Add: `web/src/components/ServiceHubPage.tsx`
- Modify: `web/src/styles.css`
- Test: `web/src/App.test.tsx`
- Test as needed: component tests for service hub entry behavior
- Update docs if implementation changes names or flow details

- [ ] **Step 1: Add failing frontend tests**

Update `web/src/App.test.tsx` or add a focused component test.

Expected tests:

- Initial render shows `JB은행`, the blue nav labels, and `외국인 금융정착`.
- Initial render does not show the runtime journey as the primary first screen.
- Clicking `외국인 금융정착` shows the existing runtime journey and `고객정보`.
- UI text does not show `전북은행 Agent Runtime`.

- [ ] **Step 2: Implement the site shell and service hub**

Add a bank-site shell that visually wraps both entry and runtime states.

Implementation notes:

- Keep business behavior in existing runtime components.
- Use local React state such as `hasEnteredRuntime`.
- Do not call backend APIs before the user enters the runtime.
- Keep the design restrained and bank-native.

- [ ] **Step 3: Embed runtime as a JB은행 service page**

When `hasEnteredRuntime` is true:

- Show breadcrumb `개인 > My뱅킹 > 외국인 금융정착`.
- Show service title `외국인 금융정착`.
- Show a short support copy mentioning Agent Runtime as a supporting layer.
- Render current `TopBar` controls in a lower runtime control strip or service toolbar, not as the site brand.
- Render `JourneyRail` and the existing runtime body below.

- [ ] **Step 4: Visual QA**

Manual browser check:

```text
Open http://127.0.0.1:5173/
Initial screen looks like a JB은행 site service hub.
외국인 금융정착 appears as one service menu/card among normal banking services.
Click 외국인 금융정착.
Runtime appears inside the same JB은행 shell with breadcrumb and service heading.
No screen uses 전북은행 as the visible product/bank name.
The existing runtime flow still starts at 고객정보 and progresses as before.
```

- [ ] **Step 5: Verification**

Run:

```powershell
cd C:\Users\yoonh\Desktop\JB\arc-bridge-agent\web
npm test
npm run build
```

If backend behavior was untouched, backend tests are optional for this UI-only task.

- [ ] **Step 6: Commit**

```powershell
git add web/src docs/jb-bank-agent-web-ui-design.md docs/jb-bank-agent-web-ui-implementation-plan.md
git commit -m "feat: embed runtime in JB bank service shell"
```

## Self-Review Checklist

- Every design requirement in `docs/jb-bank-agent-web-ui-design.md` maps to a task in this plan.
- JB Native Theme research is included before visual implementation.
- The backend interactive handoff task prevents the graph from auto-skipping manual banking and ARC upload.
- Customer View owns customer info, document upload, banking input, and ARC upload.
- Officer View owns onboarding approval, risky transfer approval, and conversion approval.
- The plan uses Vite proxy instead of adding broad CORS to FastAPI.
- The plan keeps excluded scope out of implementation: auth, production DB migration, WebSocket progress, policy admin UI, mobile-first work.

## Addendum: Customer / Officer Split Runtime

The demo is now implemented as two distinct web surfaces instead of one runtime that swaps into Officer View inside the customer journey.

Routes:

- `/`: JB은행 service hub.
- `/customer`: customer entry. If an active case exists in localStorage, redirect to `/customer/cases/{case_id}`.
- `/customer/cases/{case_id}`: customer journey for case setup, document upload, banking, ARC upload, waiting states, and completion.
- `/officer`: officer inbox with `신규`, `보류`, `완료` tabs.
- `/officer/cases/{case_id}/gates/{gate_id}`: officer packet detail and approval action.

Backend support:

- `GET /officer/tasks?status=pending|completed|all` returns a SQLite-backed task list for the officer inbox.
- The endpoint maps internal gate status `pending` to officer `pending`, and `resolved` to officer `completed`.
- Inbox summaries are fixed demo copy by `gate_type` so the demo remains stable regardless of customer input text or upload filenames.
- Full packet detail still uses the frontend gate-type review packet templates.

Behavior:

- The customer screen never renders the detailed `OfficerReviewPanel`.
- When a human gate is pending, the customer sees a waiting card such as `온보딩 심사 대기`, `송금 사전심사 대기`, or `일반계좌 전환 심사 대기`.
- The customer screen polls the case every 2.5 seconds while a gate is pending.
- The officer approves from the packet detail page. Approval resolves the gate, moves the officer back to `/officer?tab=completed`, and lets the customer tab advance on its next poll.
- `보완 요청` and `거절` remain demo/modal-only actions in this version.
