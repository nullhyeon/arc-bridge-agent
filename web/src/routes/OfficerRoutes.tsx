import { useCallback, useEffect, useMemo, useState } from 'react';
import { Navigate, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { ArcBridgeApi } from '../api/client';
import type { GateResponse, OfficerTaskItem } from '../api/types';
import { OfficerReviewPanel } from '../components/OfficerReviewPanel';
import { OfficerTaskQueue, type OfficerQueueTab, type OfficerTaskCounts } from '../components/OfficerTaskQueue';
import { ToastRegion } from '../components/ToastRegion';
import { useOfficerTasks } from '../hooks/useOfficerTasks';
import { useRealtimeEvents } from '../hooks/useRealtimeEvents';
import { useToastMessages } from '../hooks/useToastMessages';

type OfficerTab = OfficerQueueTab;

export function OfficerInboxRoute() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = normalizeOfficerTab(searchParams.get('tab'));
  const api = useMemo(() => new ArcBridgeApi(), []);
  const { messages, showToast } = useToastMessages();
  const { tasks, isLoading, errorMessage, refetch } = useOfficerTasks('all', api);
  const visibleTasks = useMemo(() => tasksForOfficerTab(tasks, activeTab), [activeTab, tasks]);
  const taskCounts = useMemo(() => countOfficerTasks(tasks), [tasks]);
  const handleOfficerRealtimeEvent = useCallback((event: { event_type: string }) => {
    void refetch();
    if (event.event_type === 'officer_task_created') {
      showToast('새 담당자 검토 업무가 도착했습니다.');
      return;
    }
    showToast('담당자 업무 상태가 업데이트되었습니다.');
  }, [refetch, showToast]);

  useRealtimeEvents({
    eventTypes: ['officer_task_created', 'officer_task_resolved'],
    onEvent: handleOfficerRealtimeEvent,
    url: api.eventStreamUrl('/events/officer'),
  });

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
      <OfficerTaskQueue
        activeTab={activeTab}
        errorMessage={errorMessage}
        isLoading={isLoading}
        onOpenTask={(task) => navigate(`/officer/cases/${task.case_id}/gates/${task.gate_id}`)}
        onRefresh={() => void refetch()}
        onSelectTab={selectTab}
        taskCounts={taskCounts}
        tasks={visibleTasks}
      />
      <ToastRegion messages={messages} />
    </main>
  );
}

export function OfficerPacketRoute() {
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

function normalizeOfficerTab(value: string | null): OfficerTab {
  if (value === 'completed' || value === 'hold') return value;
  return 'pending';
}

function tasksForOfficerTab(
  tasks: readonly OfficerTaskItem[],
  activeTab: OfficerTab,
): readonly OfficerTaskItem[] {
  switch (activeTab) {
    case 'completed':
      return tasks.filter((task) => task.status === 'completed');
    case 'hold':
      return [];
    case 'pending':
      return tasks.filter((task) => task.status === 'pending');
    default:
      return assertNever(activeTab);
  }
}

function countOfficerTasks(tasks: readonly OfficerTaskItem[]): OfficerTaskCounts {
  let completed = 0;
  let pending = 0;

  for (const task of tasks) {
    if (task.status === 'completed') {
      completed += 1;
    } else {
      pending += 1;
    }
  }

  return { completed, hold: 0, pending };
}

function assertNever(value: never): never {
  throw new Error(`Unhandled officer tab: ${value}`);
}
