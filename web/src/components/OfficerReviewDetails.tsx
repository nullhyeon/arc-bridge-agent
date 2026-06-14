import { ChevronDown, FileSearch, Grid2X2, NotebookText } from 'lucide-react';
import type { ReactNode } from 'react';
import { useState } from 'react';
import type { ReviewPacketPolicyRef } from '../domain/reviewPackets';
import type { ReviewEvidenceRow } from './officerReviewPresentation';
import { evidenceKindLabel, reviewStatusLabel } from './officerReviewPresentation';

type DetailSectionId = 'evidence' | 'memo' | 'policy';

export function OfficerReviewDetails({
  evidenceRows,
  policyRefs,
  supportMemo,
}: {
  evidenceRows: readonly ReviewEvidenceRow[];
  policyRefs: readonly ReviewPacketPolicyRef[];
  supportMemo: string;
}) {
  const [openSection, setOpenSection] = useState<DetailSectionId | null>(null);

  function toggleSection(sectionId: DetailSectionId) {
    setOpenSection((current) => (current === sectionId ? null : sectionId));
  }

  return (
    <div className="officer-detail-stack">
      <DetailAccordion
        icon="evidence"
        isOpen={openSection === 'evidence'}
        onToggle={() => toggleSection('evidence')}
        title="전체 근거 항목"
      >
        <EvidenceMatrix rows={evidenceRows} />
      </DetailAccordion>
      <DetailAccordion
        icon="policy"
        isOpen={openSection === 'policy'}
        onToggle={() => toggleSection('policy')}
        title={`정책 근거 후보 ${policyRefs.length}건`}
      >
        <PolicyList policyRefs={policyRefs} />
      </DetailAccordion>
      <DetailAccordion
        icon="memo"
        isOpen={openSection === 'memo'}
        onToggle={() => toggleSection('memo')}
        title="심사 보조 메모"
      >
        <p className="officer-support-memo">{supportMemo}</p>
      </DetailAccordion>
    </div>
  );
}

function DetailAccordion({
  children,
  icon,
  isOpen,
  onToggle,
  title,
}: {
  children: ReactNode;
  icon: DetailSectionId;
  isOpen: boolean;
  onToggle: () => void;
  title: string;
}) {
  return (
    <section className="officer-detail-section">
      <button aria-expanded={isOpen} className="officer-detail-trigger" type="button" onClick={onToggle}>
        <span>
          {detailIcon(icon)}
          {title}
        </span>
        <ChevronDown className={isOpen ? 'is-open' : undefined} size={20} aria-hidden="true" />
      </button>
      {isOpen && <div className="officer-detail-body">{children}</div>}
    </section>
  );
}

function EvidenceMatrix({ rows }: { rows: readonly ReviewEvidenceRow[] }) {
  const counts = countEvidenceRows(rows);

  return (
    <div className="review-evidence-stack">
      <div className="review-evidence-counts" aria-label="근거 상태 요약">
        <span>정상 {counts.pass}</span>
        <span>확인 필요 {counts.review}</span>
        <span>위험 {counts.risk}</span>
      </div>
      <div className="review-evidence-table" role="table" aria-label="전체 근거 항목">
        <div className="review-evidence-row review-evidence-row--header" role="row">
          <span role="columnheader">구분</span>
          <span role="columnheader">항목</span>
          <span role="columnheader">값</span>
          <span role="columnheader">상태</span>
          <span role="columnheader">근거 설명</span>
        </div>
        {rows.map((row) => (
          <div className={`review-evidence-row review-evidence-row--${row.status}`} key={row.label} role="row">
            <span role="cell">{evidenceKindLabel(row.kind)}</span>
            <span role="cell">{row.label}</span>
            <span role="cell">{row.kind === 'fact' ? row.value : '-'}</span>
            <span className={`review-evidence-status review-evidence-status--${row.status}`} role="cell">
              {reviewStatusLabel(row.status)}
            </span>
            <span role="cell">{row.detail}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function PolicyList({ policyRefs }: { policyRefs: readonly ReviewPacketPolicyRef[] }) {
  return (
    <div className="review-policy-card-list" aria-label="정책 근거 후보">
      {policyRefs.map((policyRef) => (
        <article className="review-policy-card" key={policyRef.refId}>
          <span>{policyRef.refId}</span>
          <h3>{policyRef.title}</h3>
          <p>{policyRef.excerpt}</p>
          <strong>담당자 체크포인트</strong>
          <ul>
            {policyRef.checkpoints.map((checkpoint) => (
              <li key={checkpoint}>{checkpoint}</li>
            ))}
          </ul>
        </article>
      ))}
    </div>
  );
}

function countEvidenceRows(rows: readonly ReviewEvidenceRow[]) {
  return rows.reduce(
    (counts, row) => ({ ...counts, [row.status]: counts[row.status] + 1 }),
    { pass: 0, review: 0, risk: 0 },
  );
}

function detailIcon(icon: DetailSectionId) {
  switch (icon) {
    case 'evidence':
      return <Grid2X2 size={18} aria-hidden="true" />;
    case 'memo':
      return <NotebookText size={18} aria-hidden="true" />;
    case 'policy':
      return <FileSearch size={18} aria-hidden="true" />;
    default:
      return assertNever(icon);
  }
}

function assertNever(value: never): never {
  throw new Error(`Unhandled detail section: ${value}`);
}
