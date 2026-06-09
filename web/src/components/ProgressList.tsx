import {
  CheckCircle2,
  CircleDot,
  Clock3,
  FileJson2,
  GitBranch,
  Loader2,
  type LucideIcon,
} from 'lucide-react';

export interface ProgressItem {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'done';
}

interface ProcessMeter {
  id: 'parse' | 'agent';
  title: string;
  layer: string;
  description: string;
  status: ProgressItem['status'];
  value: number;
  Icon: LucideIcon;
}

export function ProgressList({ items }: { items: ProgressItem[] }) {
  const uploadStatus = itemStatus(items, 'upload');
  const parseStatus = itemStatus(items, 'parse');
  const agentStatus = itemStatus(items, 'agent');
  const filesReady = uploadStatus === 'done';
  const parseMeter = buildParseMeter({ filesReady, parseStatus, agentStatus });
  const agentMeter = buildAgentMeter({ filesReady, parseStatus, agentStatus });

  return (
    <section className="progress-panel" aria-label="문서 런타임">
      <div className="progress-panel-header">
        <div>
          <span>문서 런타임</span>
          <h2>문서 파싱 및 Agent 실행</h2>
        </div>
        <span className={`progress-prerequisite progress-prerequisite--${filesReady ? 'done' : 'pending'}`}>
          {filesReady ? <CheckCircle2 size={15} aria-hidden="true" /> : <CircleDot size={15} aria-hidden="true" />}
          {filesReady ? '파일 준비 완료' : '파일 업로드 대기'}
        </span>
      </div>

      <div className="progress-process-list">
        {[parseMeter, agentMeter].map((meter) => (
          <article className={`progress-process progress-process--${meter.status}`} key={meter.id}>
            <div className="progress-process-heading">
              <div className="progress-process-icon">
                <meter.Icon size={20} aria-hidden="true" />
              </div>
              <div>
                <span>{meter.layer}</span>
                <h3>{meter.title}</h3>
              </div>
              <strong className="progress-process-status">
                {meter.status === 'running' ? <Loader2 size={15} aria-hidden="true" /> : statusIcon(meter.status)}
                {statusLabel(meter.status, meter.value)}
              </strong>
            </div>
            <div
              className="progress-meter"
              role="progressbar"
              aria-label={`${meter.title} 진행률`}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={meter.value}
            >
              <span
                className={`progress-meter-fill ${meter.status === 'running' ? 'progress-meter-fill--running' : ''}`}
                style={{ width: `${meter.value}%` }}
              />
            </div>
            <p>{meter.description}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

function itemStatus(items: ProgressItem[], id: string): ProgressItem['status'] {
  return items.find((item) => item.id === id)?.status ?? 'pending';
}

function buildParseMeter({
  filesReady,
  parseStatus,
  agentStatus,
}: {
  filesReady: boolean;
  parseStatus: ProgressItem['status'];
  agentStatus: ProgressItem['status'];
}): ProcessMeter {
  if (agentStatus === 'running' || agentStatus === 'done') {
    return {
      id: 'parse',
      title: '문서 파싱',
      layer: 'LlamaParse',
      description: '파싱 완료',
      status: 'done',
      value: 100,
      Icon: FileJson2,
    };
  }

  if (parseStatus === 'running') {
    return {
      id: 'parse',
      title: '문서 파싱',
      layer: 'LlamaParse',
      description: '문서에서 구조화 필드를 추출하는 중',
      status: 'running',
      value: 65,
      Icon: FileJson2,
    };
  }

  return {
    id: 'parse',
    title: '문서 파싱',
    layer: 'LlamaParse',
    description: filesReady ? '실행 준비 완료' : '필수 파일 업로드 대기 중',
    status: 'pending',
    value: 0,
    Icon: FileJson2,
  };
}

function buildAgentMeter({
  filesReady,
  parseStatus,
  agentStatus,
}: {
  filesReady: boolean;
  parseStatus: ProgressItem['status'];
  agentStatus: ProgressItem['status'];
}): ProcessMeter {
  if (agentStatus === 'done') {
    return {
      id: 'agent',
      title: 'Agent 실행',
      layer: 'Agent Graph',
      description: '담당자 검토 패킷 준비 완료',
      status: 'done',
      value: 100,
      Icon: GitBranch,
    };
  }

  if (agentStatus === 'running') {
    return {
      id: 'agent',
      title: 'Agent 실행',
      layer: 'Agent Graph',
      description: 'Rule, Policy RAG, Human Gate 점검 실행 중',
      status: 'running',
      value: 70,
      Icon: GitBranch,
    };
  }

  return {
    id: 'agent',
    title: 'Agent 실행',
    layer: 'Agent Graph',
    description: filesReady || parseStatus === 'running' ? '문서 파싱 완료 후 실행 대기' : '실행 대기',
    status: 'pending',
    value: 0,
    Icon: GitBranch,
  };
}

function statusIcon(status: ProgressItem['status']) {
  if (status === 'done') return <CheckCircle2 size={15} aria-hidden="true" />;
  return <Clock3 size={15} aria-hidden="true" />;
}

function statusLabel(status: ProgressItem['status'], value: number) {
  if (status === 'done') return '완료';
  if (status === 'running') return `${value}% 데모 진행`;
  return '대기';
}
