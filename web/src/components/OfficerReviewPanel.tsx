import {
  BadgeDollarSign,
  Bell,
  Building2,
  CalendarDays,
  CheckCircle2,
  ClipboardList,
  FileText,
  Inbox,
  Landmark,
  Search,
  Settings,
  ShieldCheck,
  UserRound,
} from 'lucide-react';
import type { ReactNode } from 'react';
import type { GateResponse, OfficerTaskItem, UploadedDocumentResponse } from '../api/types';
import {
  type OfficerItemIcon,
  type OfficerKeyItem,
  type ReviewEvidenceRow,
  resolveOfficerReview,
  reviewStatusLabel,
} from './officerReviewPresentation';
import { OfficerReviewActions, type OfficerDecisionAction } from './OfficerReviewActions';
import { OfficerReviewDetails } from './OfficerReviewDetails';
import { StatusBadge } from './StatusBadge';
import { SubmittedDocumentList } from './SubmittedDocumentList';
import './officerReviewConsole.css';

export function OfficerReviewPanel({
  gate,
  task,
  caseState,
  documents,
  documentDownloadUrl,
  onDecide,
  isBusy,
}: {
  gate: GateResponse;
  task?: OfficerTaskItem | null;
  caseState?: Record<string, unknown> | null;
  documents: readonly UploadedDocumentResponse[];
  documentDownloadUrl: (document: UploadedDocumentResponse) => string;
  onDecide: (action: OfficerDecisionAction, notes: string) => void;
  isBusy: boolean;
}) {
  const review = resolveOfficerReview({ gate, task, caseState });
  const evidenceCounts = countEvidenceStatuses(review.evidenceRows);

  return (
    <section className="officer-console">
      <OfficerSidebar />
      <main className="officer-console-main">
        <header className="officer-console-header">
          <div>
            <h1>{review.title}</h1>
            <p>
              고객 {review.customerName} · 업무 ID {review.workId} · 접수 {review.receivedAtLabel}
            </p>
          </div>
          <StatusBadge tone={review.tone === 'risk' ? 'danger' : 'review'} label={review.badge} />
        </header>

        <section className={`officer-summary-card officer-summary-card--${review.tone}`}>
          <div className="officer-highlight-strip">
            <strong>{review.highlightTitle}</strong>
            <p>{review.highlightDescription}</p>
          </div>
          <div className="officer-summary-block">
            <h2>판단 요약</h2>
            <p>{review.summary}</p>
          </div>
          <div className="officer-summary-block officer-summary-block--reasons">
            <h2>담당자 검토 사유</h2>
            <ul>
              {review.decisionReasons.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>
          </div>
          <div className="officer-risk-tags">
            <strong>확인 태그</strong>
            <div>
              <span>정상 {evidenceCounts.pass}</span>
              <span>확인 필요 {evidenceCounts.review}</span>
              <span>위험 {evidenceCounts.risk}</span>
              {review.riskSignals.map((signal) => (
                <span key={signal}>{signal}</span>
              ))}
            </div>
          </div>
        </section>

        <div className="officer-work-grid">
          <section className="officer-work-card">
            <div className="review-section-title">
              <ClipboardList size={18} aria-hidden="true" />
              <h2>핵심 검토 항목</h2>
            </div>
            <div className="officer-key-list">
              {review.keyItems.map((item) => (
                <KeyReviewItem item={item} key={item.label} />
              ))}
            </div>
          </section>

          <SubmittedDocumentList
            gateType={gate.gate_type}
            documents={documents}
            documentDownloadUrl={documentDownloadUrl}
          />
        </div>

        <OfficerReviewDetails
          evidenceRows={review.evidenceRows}
          policyRefs={review.policyRefs}
          supportMemo={review.agentExplanation}
        />
      </main>
      <OfficerReviewActions
        isBusy={isBusy}
        canRequestSupplement={gate.gate_type === 'onboarding_officer_decision'}
        onDecide={onDecide}
        reviewReasons={review.decisionReasons}
        title={review.title}
      />
    </section>
  );
}

function countEvidenceStatuses(rows: readonly ReviewEvidenceRow[]) {
  return rows.reduce(
    (counts, row) => ({ ...counts, [row.status]: counts[row.status] + 1 }),
    { pass: 0, review: 0, risk: 0 },
  );
}

function OfficerSidebar() {
  return (
    <aside className="officer-sidebar" aria-label="담당자 업무 메뉴">
      <Landmark className="officer-sidebar-logo" size={31} aria-hidden="true" />
      <nav>
        <SidebarItem active icon={<ClipboardList size={19} aria-hidden="true" />} label="심사 업무" />
        <SidebarItem icon={<FileText size={19} aria-hidden="true" />} label="업무 목록" />
        <SidebarItem icon={<Inbox size={19} aria-hidden="true" />} label="보류함" />
        <SidebarItem icon={<CheckCircle2 size={19} aria-hidden="true" />} label="완료함" />
        <SidebarItem icon={<ShieldCheck size={19} aria-hidden="true" />} label="정책 관리" />
        <SidebarItem icon={<Search size={19} aria-hidden="true" />} label="자료 조회" />
        <SidebarItem icon={<UserRound size={19} aria-hidden="true" />} label="고객 검색" />
        <SidebarItem icon={<Bell size={19} aria-hidden="true" />} label="알림" />
        <SidebarItem icon={<Settings size={19} aria-hidden="true" />} label="설정" />
      </nav>
    </aside>
  );
}

function SidebarItem({ active = false, icon, label }: { active?: boolean; icon: ReactNode; label: string }) {
  return (
    <button className={active ? 'is-active' : undefined} type="button">
      {icon}
      <span>{label}</span>
    </button>
  );
}

function KeyReviewItem({ item }: { item: OfficerKeyItem }) {
  return (
    <article className={`officer-key-item officer-key-item--${item.status}`}>
      <span className="officer-key-icon">
        {keyItemIcon(item.icon)}
      </span>
      <div>
        <strong>{item.label}</strong>
        <span>{item.value}</span>
        <small>{item.detail}</small>
      </div>
      <em>{reviewStatusLabel(item.status)}</em>
    </article>
  );
}

function keyItemIcon(icon: OfficerItemIcon) {
  switch (icon) {
    case 'amount':
      return <BadgeDollarSign size={20} aria-hidden="true" />;
    case 'bank':
      return <Building2 size={20} aria-hidden="true" />;
    case 'calendar':
      return <CalendarDays size={20} aria-hidden="true" />;
    case 'document':
      return <FileText size={20} aria-hidden="true" />;
    case 'person':
      return <UserRound size={20} aria-hidden="true" />;
    case 'shield':
      return <ShieldCheck size={20} aria-hidden="true" />;
    case 'school':
      return <Landmark size={20} aria-hidden="true" />;
    default:
      return assertNever(icon);
  }
}

function assertNever(value: never): never {
  throw new Error(`Unhandled officer console icon: ${value}`);
}
