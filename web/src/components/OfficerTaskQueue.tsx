import type { OfficerTaskItem } from '../api/types';

export type OfficerQueueTab = 'pending' | 'hold' | 'completed';

export interface OfficerTaskCounts {
  readonly completed: number;
  readonly hold: number;
  readonly pending: number;
}

export function OfficerTaskQueue({
  activeTab,
  errorMessage,
  isLoading,
  onOpenTask,
  onRefresh,
  onSelectTab,
  taskCounts,
  tasks,
}: {
  activeTab: OfficerQueueTab;
  errorMessage?: string;
  isLoading: boolean;
  onOpenTask: (task: OfficerTaskItem) => void;
  onRefresh: () => void;
  onSelectTab: (tab: OfficerQueueTab) => void;
  taskCounts: OfficerTaskCounts;
  tasks: readonly OfficerTaskItem[];
}) {
  const visibleTasks = activeTab === 'hold' ? [] : tasks;

  return (
    <section className="officer-inbox">
      <header className="officer-inbox__header">
        <div>
          <span>심사 업무 콘솔</span>
          <h1>담당자 업무함</h1>
          <p>고객 신청과 송금 확인 업무를 큐에서 확인하고 처리합니다.</p>
        </div>
        <button type="button" onClick={onRefresh} disabled={isLoading}>
          동기화
        </button>
      </header>

      <div className="officer-tabs" role="tablist" aria-label="담당자 업무 상태">
        <TabButton count={taskCounts.pending} label="신규" active={activeTab === 'pending'} onClick={() => onSelectTab('pending')} />
        <TabButton label="보류" active={activeTab === 'hold'} onClick={() => onSelectTab('hold')} />
        <TabButton count={taskCounts.completed} label="완료" active={activeTab === 'completed'} onClick={() => onSelectTab('completed')} />
      </div>

      <div className="officer-queue-metrics" aria-label="업무 요약">
        <Metric label="신규 업무" value={taskCounts.pending} />
        <Metric label="보류 업무" value={taskCounts.hold} />
        <Metric label="완료 업무" value={taskCounts.completed} />
      </div>

      {errorMessage ? <p className="officer-empty-state">{errorMessage}</p> : null}
      {isLoading ? <p className="officer-empty-state">업무 목록을 불러오는 중입니다.</p> : null}
      {!isLoading && visibleTasks.length === 0 ? <EmptyState activeTab={activeTab} /> : null}

      {visibleTasks.length > 0 ? (
        <div className="officer-queue" aria-label="담당자 업무 목록">
          <div className="officer-queue__header" role="row">
            <span>업무 유형</span>
            <span>확인 단계</span>
            <span>고객</span>
            <span>업무 ID</span>
            <span>접수 시각</span>
            <span>SLA</span>
            <span>필요 조치</span>
            <span>상태</span>
          </div>
          {visibleTasks.map((task) => (
            <button
              className="officer-queue-row"
              type="button"
              key={task.gate_id}
              onClick={() => onOpenTask(task)}
            >
              <span>
                <strong>{task.title}</strong>
                <small>{task.summary}</small>
              </span>
              <span>{task.priority === 'high' ? '우선 확인' : '일반 확인'}</span>
              <span>{task.customer_name}</span>
              <span>{task.business_id}</span>
              <span>{formatReceivedAt(task.received_at)}</span>
              <span>{task.status === 'pending' ? '당일 처리' : '처리 완료'}</span>
              <span>{task.review_reasons[0] ?? '담당자 확인'}</span>
              <span>{task.status === 'completed' ? '완료' : '대기'}</span>
            </button>
          ))}
        </div>
      ) : null}
    </section>
  );
}

function EmptyState({ activeTab }: { activeTab: OfficerQueueTab }) {
  const copy = emptyStateCopy(activeTab);

  return (
    <section className="officer-empty-state officer-empty-state--rich">
      <strong>{copy.title}</strong>
      <p>{copy.description}</p>
    </section>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function TabButton({
  active,
  count,
  label,
  onClick,
}: {
  active: boolean;
  count?: number;
  label: string;
  onClick: () => void;
}) {
  return (
    <button type="button" role="tab" aria-selected={active} className={active ? 'is-active' : undefined} onClick={onClick}>
      {label}
      {count === undefined ? null : <span>{count}</span>}
    </button>
  );
}

function emptyStateCopy(activeTab: OfficerQueueTab) {
  switch (activeTab) {
    case 'completed':
      return {
        title: '완료된 업무가 없습니다.',
        description: '승인, 보완 요청, 거절 처리 후 완료 로그가 이곳에 쌓입니다.',
      };
    case 'hold':
      return {
        title: '보류 0건',
        description: '현재 보류 필터에 표시할 업무가 없습니다. 신규 업무는 실시간 알림으로 도착합니다.',
      };
    case 'pending':
      return {
        title: '표시할 업무가 없습니다.',
        description: '새 검토 업무가 도착하면 이 큐에 자동으로 표시됩니다.',
      };
    default:
      return assertNever(activeTab);
  }
}

function formatReceivedAt(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString('ko-KR', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function assertNever(value: never): never {
  throw new Error(`Unhandled officer queue tab: ${value}`);
}
