import {
  CheckCircle2,
  CircleDot,
  Clock3,
  ClipboardCheck,
  FileSearch,
  Loader2,
  type LucideIcon,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import type { CustomerLanguage } from '../domain/language';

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
  durationMs: number;
  Icon: LucideIcon;
}

const progressCopy = {
  ko: {
    aria: '서류 확인 진행',
    kicker: '제출 진행',
    title: '서류 확인 진행',
    ready: '서류 선택 완료',
    waiting: '서류 선택 대기',
    parseTitle: '서류 내용 확인',
    agentTitle: '누락 여부 확인',
    stepOne: '1단계',
    stepTwo: '2단계',
    parseDone: '서류 내용 확인 완료',
    parseRunning: '제출한 서류에서 이름, 체류 목적, 주소 정보를 확인하는 중',
    parseReady: '확인 준비 완료',
    parseWaiting: '필수 서류 선택 대기 중',
    agentDone: '제출 필요 항목 확인 완료',
    agentRunning: '필수 서류와 신청 목적이 빠짐없이 제출됐는지 확인하는 중',
    agentReady: '서류 내용 확인 후 진행 예정',
    agentWaiting: '확인 대기',
    progressSuffix: '진행률',
  },
  en: {
    aria: 'Document check progress',
    kicker: 'Submission progress',
    title: 'Document check progress',
    ready: 'Documents selected',
    waiting: 'Waiting for documents',
    parseTitle: 'Document content check',
    agentTitle: 'Missing item check',
    stepOne: 'Step 1',
    stepTwo: 'Step 2',
    parseDone: 'Document content checked',
    parseRunning: 'Checking names, stay purpose, and address details from your documents',
    parseReady: 'Ready to check',
    parseWaiting: 'Waiting for required documents',
    agentDone: 'Required item check complete',
    agentRunning: 'Checking whether your required documents and purpose are complete',
    agentReady: 'Will continue after document content check',
    agentWaiting: 'Waiting',
    progressSuffix: 'progress',
  },
  zh: {
    aria: '资料确认进度',
    kicker: '提交进度',
    title: '资料确认进度',
    ready: '资料已选择',
    waiting: '等待选择资料',
    parseTitle: '资料内容确认',
    agentTitle: '缺项确认',
    stepOne: '第 1 步',
    stepTwo: '第 2 步',
    parseDone: '资料内容确认完成',
    parseRunning: '正在确认资料中的姓名、停留目的和地址信息',
    parseReady: '准备确认',
    parseWaiting: '等待选择必需资料',
    agentDone: '所需项目确认完成',
    agentRunning: '正在确认必需资料和申请目的是否完整',
    agentReady: '资料内容确认后继续',
    agentWaiting: '等待确认',
    progressSuffix: '进度',
  },
} satisfies Record<CustomerLanguage, Record<string, string>>;

const PARSE_PROGRESS_DURATION_MS = 10_000;
const AGENT_PROGRESS_DURATION_MS = 5_000;

export function ProgressList({
  items,
  language = 'ko',
}: {
  items: ProgressItem[];
  language?: CustomerLanguage;
}) {
  const copy = progressCopy[language];
  const uploadStatus = itemStatus(items, 'upload');
  const parseStatus = itemStatus(items, 'parse');
  const agentStatus = itemStatus(items, 'agent');
  const filesReady = uploadStatus === 'done';
  const parseMeter = buildParseMeter({ copy, filesReady, parseStatus, agentStatus });
  const agentMeter = buildAgentMeter({ copy, filesReady, parseStatus, agentStatus });
  const parseValue = useTimedProgress(parseMeter.status, parseMeter.durationMs);
  const agentValue = useTimedProgress(agentMeter.status, agentMeter.durationMs);

  return (
    <section className="progress-panel" aria-label={copy.aria}>
      <div className="progress-panel-header">
        <div>
          <span>{copy.kicker}</span>
          <h2>{copy.title}</h2>
        </div>
        <span className={`progress-prerequisite progress-prerequisite--${filesReady ? 'done' : 'pending'}`}>
          {filesReady ? <CheckCircle2 size={15} aria-hidden="true" /> : <CircleDot size={15} aria-hidden="true" />}
          {filesReady ? copy.ready : copy.waiting}
        </span>
      </div>

      <div className="progress-process-list">
        {[
          { ...parseMeter, value: parseValue },
          { ...agentMeter, value: agentValue },
        ].map((meter) => (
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
                {statusLabel(meter.value)}
              </strong>
            </div>
            <div
              className="progress-meter"
              role="progressbar"
              aria-label={`${meter.title} ${copy.progressSuffix}`}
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
  copy,
  filesReady,
  parseStatus,
  agentStatus,
}: {
  copy: Record<string, string>;
  filesReady: boolean;
  parseStatus: ProgressItem['status'];
  agentStatus: ProgressItem['status'];
}): ProcessMeter {
  if (agentStatus === 'running' || agentStatus === 'done') {
    return {
      id: 'parse',
      title: copy.parseTitle,
      layer: copy.stepOne,
      description: copy.parseDone,
      status: 'done',
      durationMs: PARSE_PROGRESS_DURATION_MS,
      Icon: FileSearch,
    };
  }

  if (parseStatus === 'running') {
    return {
      id: 'parse',
      title: copy.parseTitle,
      layer: copy.stepOne,
      description: copy.parseRunning,
      status: 'running',
      durationMs: PARSE_PROGRESS_DURATION_MS,
      Icon: FileSearch,
    };
  }

  return {
    id: 'parse',
    title: copy.parseTitle,
    layer: copy.stepOne,
    description: filesReady ? copy.parseReady : copy.parseWaiting,
    status: 'pending',
    durationMs: PARSE_PROGRESS_DURATION_MS,
    Icon: FileSearch,
  };
}

function buildAgentMeter({
  copy,
  filesReady,
  parseStatus,
  agentStatus,
}: {
  copy: Record<string, string>;
  filesReady: boolean;
  parseStatus: ProgressItem['status'];
  agentStatus: ProgressItem['status'];
}): ProcessMeter {
  if (agentStatus === 'done') {
    return {
      id: 'agent',
      title: copy.agentTitle,
      layer: copy.stepTwo,
      description: copy.agentDone,
      status: 'done',
      durationMs: AGENT_PROGRESS_DURATION_MS,
      Icon: ClipboardCheck,
    };
  }

  if (agentStatus === 'running') {
    return {
      id: 'agent',
      title: copy.agentTitle,
      layer: copy.stepTwo,
      description: copy.agentRunning,
      status: 'running',
      durationMs: AGENT_PROGRESS_DURATION_MS,
      Icon: ClipboardCheck,
    };
  }

  return {
    id: 'agent',
    title: copy.agentTitle,
    layer: copy.stepTwo,
    description: filesReady || parseStatus === 'running' ? copy.agentReady : copy.agentWaiting,
    status: 'pending',
    durationMs: AGENT_PROGRESS_DURATION_MS,
    Icon: ClipboardCheck,
  };
}

function useTimedProgress(status: ProgressItem['status'], durationMs: number) {
  const [runningProgress, setRunningProgress] = useState({
    durationMs,
    status,
    value: progressValueForStatus(status),
  });

  useEffect(() => {
    if (status !== 'running') {
      return;
    }

    const startedAt = Date.now();
    const resetTimer = window.setTimeout(() => {
      setRunningProgress({ durationMs, status, value: 0 });
    }, 0);

    const timer = window.setInterval(() => {
      const nextNow = Date.now();
      const elapsed = Math.max(0, nextNow - startedAt);
      const nextValue = Math.min(100, Math.round((elapsed / durationMs) * 100));
      setRunningProgress({ durationMs, status, value: nextValue });

      if (elapsed >= durationMs) {
        window.clearInterval(timer);
      }
    }, 100);

    return () => {
      window.clearTimeout(resetTimer);
      window.clearInterval(timer);
    };
  }, [durationMs, status]);

  if (status !== 'running') {
    return progressValueForStatus(status);
  }

  if (runningProgress.status !== status || runningProgress.durationMs !== durationMs) {
    return 0;
  }

  return runningProgress.value;
}

function progressValueForStatus(status: ProgressItem['status']) {
  return status === 'done' ? 100 : 0;
}

function statusIcon(status: ProgressItem['status']) {
  if (status === 'done') return <CheckCircle2 size={15} aria-hidden="true" />;
  return <Clock3 size={15} aria-hidden="true" />;
}

function statusLabel(value: number) {
  return `${value}%`;
}
