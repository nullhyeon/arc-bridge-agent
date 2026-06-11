import { useEffect, useMemo, useRef, useState } from 'react';
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useNavigate,
  useParams,
  useSearchParams,
} from 'react-router-dom';
import { ArcBridgeApi } from './api/client';
import type { GateResponse, OfficerTaskStatus } from './api/types';
import { ArcConversionPanel } from './components/ArcConversionPanel';
import { BankSiteShell } from './components/BankSiteShell';
import { BankingPanel } from './components/BankingPanel';
import { CaseSetupPanel } from './components/CaseSetupPanel';
import { CustomerWaitingCard } from './components/CustomerWaitingCard';
import { DocumentChecklistUpload } from './components/DocumentChecklistUpload';
import { JourneyRail } from './components/JourneyRail';
import { OfficerReviewPanel } from './components/OfficerReviewPanel';
import { ServiceHubPage } from './components/ServiceHubPage';
import { TopBar } from './components/TopBar';
import { activeCaseIdFromStorage, useDemoWorkspace } from './hooks/useDemoWorkspace';
import { useOfficerTasks } from './hooks/useOfficerTasks';
import './styles.css';

type OfficerTab = 'pending' | 'hold' | 'completed';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomeRoute />} />
        <Route path="/customer" element={<CustomerWorkspaceRoute />} />
        <Route path="/customer/cases/:caseId" element={<CustomerWorkspaceRoute />} />
        <Route path="/officer" element={<OfficerInboxRoute />} />
        <Route path="/officer/cases/:caseId/gates/:gateId" element={<OfficerPacketRoute />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

function HomeRoute() {
  const navigate = useNavigate();
  return (
    <BankSiteShell>
      <ServiceHubPage onStartRuntime={() => navigate('/customer')} />
    </BankSiteShell>
  );
}

function CustomerWorkspaceRoute() {
  const navigate = useNavigate();
  const { caseId } = useParams<{ caseId?: string }>();
  const workspace = useDemoWorkspace();
  const workspaceRef = useRef(workspace);
  const loadedCaseId = workspace.caseDetail?.case_id;
  const currentGateId = workspace.currentGate?.gate_id;
  const isBusy = workspace.isBusy;

  useEffect(() => {
    workspaceRef.current = workspace;
  });

  useEffect(() => {
    if (caseId) return;
    const activeCaseId = activeCaseIdFromStorage();
    if (activeCaseId) {
      navigate(`/customer/cases/${activeCaseId}`, { replace: true });
    }
  }, [caseId, navigate]);

  useEffect(() => {
    if (!caseId || loadedCaseId === caseId) return;
    let isCurrent = true;
    void Promise.resolve().then(async () => {
      if (!isCurrent) return;
      await workspaceRef.current.refreshCase(caseId).catch(() => undefined);
    });
    return () => {
      isCurrent = false;
    };
  }, [caseId, loadedCaseId]);

  useEffect(() => {
    if (!currentGateId || !loadedCaseId) return;
    const intervalId = window.setInterval(() => {
      void workspaceRef.current.refreshCase(workspaceRef.current.caseDetail?.case_id);
    }, 2500);
    return () => window.clearInterval(intervalId);
  }, [currentGateId, loadedCaseId]);

  async function createCaseAndNavigate(nextApplicant = workspace.applicant) {
    const summary = await workspace.createCase(nextApplicant);
    if (summary?.case_id) {
      navigate(`/customer/cases/${summary.case_id}`, { replace: true });
    }
  }

  return (
    <BankSiteShell onHome={() => navigate('/')}>
      <section className="runtime-service-page" id="service">
        <div className="runtime-service-header">
          <p className="service-breadcrumb">개인 &gt; My뱅킹 &gt; 외국인 금융정착</p>
          <div>
            <span className="service-kicker">Agent Runtime 내장 서비스</span>
            <h1>외국인 금융정착</h1>
            <p>고객 제출 문서와 계좌 이벤트를 기반으로 온보딩, 제한계좌, 송금 사전 확인, ARC 전환을 진행합니다.</p>
          </div>
        </div>
        <div className="app-shell">
          <TopBar
            playbookId={workspace.playbookId}
            onPlaybookChange={workspace.setPlaybookId}
            caseId={workspace.caseDetail?.case_id}
            accountStatus={workspace.accountStatus}
          />
          <JourneyRail activeStage={workspace.activeStage} />
          <div className="workspace-grid">
            <section className="main-workspace">
              {workspace.currentGate ? (
                <CustomerWaitingCard
                  gate={workspace.currentGate}
                  onRefresh={() => void workspace.refreshCase()}
                  isBusy={isBusy}
                />
              ) : !workspace.caseDetail ? (
                <CaseSetupPanel
                  key={`${workspace.playbookId}:${workspace.applicant.full_name}:${workspace.applicant.self_declared_purpose}`}
                  playbookId={workspace.playbookId}
                  applicant={workspace.applicant}
                  onCreate={createCaseAndNavigate}
                  isBusy={isBusy}
                />
              ) : workspace.caseDetail.next_node === 'receive_arc_document' ? (
                <ArcConversionPanel
                  onUpload={workspace.uploadArcDocument}
                  isBusy={isBusy}
                  progressLabel={workspace.progressLabel}
                />
              ) : workspace.account ? (
                <BankingPanel
                  account={workspace.account}
                  transactions={workspace.transactions}
                  onDeposit={workspace.runLivingExpenseDeposit}
                  onTransfer={workspace.runTransferFromForm}
                  onReviewRequired={workspace.openTransferReview}
                  isBusy={isBusy}
                  accountStatus={workspace.accountStatus === 'standard' ? 'standard' : 'limited'}
                />
              ) : (
                <DocumentChecklistUpload
                  playbookId={workspace.playbookId}
                  onUpload={workspace.uploadInitialDocuments}
                  isBusy={isBusy}
                  progressLabel={workspace.progressLabel}
                />
              )}
            </section>
          </div>
        </div>
      </section>
    </BankSiteShell>
  );
}

function OfficerInboxRoute() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = normalizeOfficerTab(searchParams.get('tab'));
  const status: OfficerTaskStatus = activeTab === 'completed' ? 'completed' : 'pending';
  const { tasks, isLoading, errorMessage, refetch } = useOfficerTasks(status);
  const visibleTasks = activeTab === 'hold' ? [] : tasks;

  function selectTab(tab: OfficerTab) {
    setSearchParams(tab === 'pending' ? {} : { tab });
  }

  return (
    <main className="officer-console-shell">
      <aside className="officer-console-nav" aria-label="담당자 업무 메뉴">
        <strong>JB</strong>
        <button className="is-active" type="button">심사 업무</button>
        <button type="button">업무 목록</button>
        <button type="button">보류함</button>
        <button type="button">완료함</button>
      </aside>
      <section className="officer-inbox">
        <header className="officer-inbox__header">
          <div>
            <span>Officer Workspace</span>
            <h1>담당자 업무함</h1>
            <p>고객 신청과 송금 사전심사에서 생성된 검토 패킷을 확인합니다.</p>
          </div>
          <button type="button" onClick={() => void refetch()} disabled={isLoading}>
            새로고침
          </button>
        </header>

        <div className="officer-tabs" role="tablist" aria-label="담당자 업무 상태">
          <TabButton label="신규" active={activeTab === 'pending'} onClick={() => selectTab('pending')} />
          <TabButton label="보류" active={activeTab === 'hold'} onClick={() => selectTab('hold')} />
          <TabButton label="완료" active={activeTab === 'completed'} onClick={() => selectTab('completed')} />
        </div>

        {errorMessage ? <p className="officer-empty-state">{errorMessage}</p> : null}
        {isLoading ? <p className="officer-empty-state">업무 목록을 불러오는 중입니다.</p> : null}
        {!isLoading && visibleTasks.length === 0 ? (
          <p className="officer-empty-state">
            {activeTab === 'hold' ? '보류함은 이번 데모에서 설명용으로만 표시합니다.' : '표시할 업무가 없습니다.'}
          </p>
        ) : null}

        <div className="officer-task-list" aria-label="담당자 업무 목록">
          {visibleTasks.map((task) => (
            <button
              className="officer-task-card"
              type="button"
              key={task.gate_id}
              onClick={() => navigate(`/officer/cases/${task.case_id}/gates/${task.gate_id}`)}
            >
              <div>
                <span>{task.status === 'completed' ? '완료' : '담당자 확인 필요'}</span>
                <h2>{task.title}</h2>
                <p>{task.summary}</p>
              </div>
              <dl>
                <div>
                  <dt>고객</dt>
                  <dd>{task.customer_name}</dd>
                </div>
                <div>
                  <dt>업무 ID</dt>
                  <dd>{task.business_id}</dd>
                </div>
              </dl>
              <ul>
                {task.review_reasons.slice(0, 3).map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
              <div className="officer-task-card__signals">
                {task.risk_signals.map((signal) => (
                  <span key={signal}>{signal}</span>
                ))}
              </div>
            </button>
          ))}
        </div>
      </section>
    </main>
  );
}

function OfficerPacketRoute() {
  const navigate = useNavigate();
  const { caseId, gateId } = useParams<{ caseId: string; gateId: string }>();
  const api = useMemo(() => new ArcBridgeApi(), []);
  const [gate, setGate] = useState<GateResponse>();
  const [documents, setDocuments] = useState<Awaited<ReturnType<ArcBridgeApi['listDocuments']>>>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isApproving, setIsApproving] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string>();

  useEffect(() => {
    if (!caseId || !gateId) return;
    let isCurrent = true;
    void Promise.resolve().then(async () => {
      if (!isCurrent) return;
      setIsLoading(true);
      try {
        const [gates, nextDocuments] = await Promise.all([
          api.listGates(caseId),
          api.listDocuments(caseId),
        ]);
        if (!isCurrent) return;
        setGate(gates.find((item) => item.gate_id === gateId));
        setDocuments(nextDocuments);
      } catch (error) {
        if (!isCurrent) return;
        setErrorMessage(error instanceof Error ? error.message : '패킷을 불러오지 못했습니다.');
      } finally {
        if (isCurrent) setIsLoading(false);
      }
    });
    return () => {
      isCurrent = false;
    };
  }, [api, caseId, gateId]);

  if (!caseId || !gateId) {
    return <Navigate to="/officer" replace />;
  }

  async function approveCurrentGate() {
    if (!caseId || !gate || gate.status.toLowerCase() !== 'pending') return;
    setIsApproving(true);
    try {
      if (gate.gate_type === 'onboarding_officer_decision') {
        await api.submitGateDecision(
          caseId,
          gate.gate_id,
          {
            decision_type: 'APPROVED_LIMITED_ACCOUNT',
            decision_reason: 'Officer confirmed the onboarding review packet.',
            reviewed_findings: [],
          },
          'interactive',
        );
        await api.createLimitedAccount(caseId);
      } else if (gate.gate_type === 'transaction_exception_review') {
        await api.submitGateDecision(
          caseId,
          gate.gate_id,
          {
            decision: 'APPROVE_EXCEPTION',
            officer_notes: 'Officer approved pending transfer for web demo.',
          },
          'interactive',
        );
      } else if (gate.gate_type === 'arc_conversion_decision') {
        await api.submitGateDecision(
          caseId,
          gate.gate_id,
          {
            decision: 'APPROVED_CONVERSION',
            decision_reason: 'ARC information matched onboarding history.',
          },
          'auto',
        );
      }
      navigate('/officer?tab=completed', { replace: true });
    } finally {
      setIsApproving(false);
    }
  }

  return (
    <main className="officer-detail-route">
      <button className="officer-back-button" type="button" onClick={() => navigate('/officer')}>
        업무함으로 돌아가기
      </button>
      {isLoading ? <p className="officer-empty-state">패킷을 불러오는 중입니다.</p> : null}
      {errorMessage ? <p className="officer-empty-state">{errorMessage}</p> : null}
      {!isLoading && !gate ? <p className="officer-empty-state">패킷을 찾을 수 없습니다.</p> : null}
      {gate ? (
        <OfficerReviewPanel
          gate={gate}
          documents={documents}
          documentDownloadUrl={(document) => api.documentDownloadUrl(document.case_id, document.document_id)}
          onApprove={approveCurrentGate}
          isBusy={isApproving || gate.status.toLowerCase() !== 'pending'}
        />
      ) : null}
    </main>
  );
}

function TabButton({
  label,
  active,
  onClick,
}: {
  label: string;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button type="button" role="tab" aria-selected={active} className={active ? 'is-active' : undefined} onClick={onClick}>
      {label}
    </button>
  );
}

function normalizeOfficerTab(value: string | null): OfficerTab {
  if (value === 'completed' || value === 'hold') return value;
  return 'pending';
}
