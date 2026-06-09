import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { GateResponse, GateType, UploadedDocumentResponse } from '../api/types';
import { OfficerReviewPanel } from './OfficerReviewPanel';

const gateTypes: GateType[] = [
  'onboarding_officer_decision',
  'transaction_exception_review',
  'arc_conversion_decision',
];

describe('OfficerReviewPanel', () => {
  it('renders the review console sections for every officer gate', () => {
    for (const gateType of gateTypes) {
      const { unmount } = render(
        <OfficerReviewPanel
          gate={makeGate(gateType)}
          documents={sampleDocuments}
          documentDownloadUrl={(document) => `/api/cases/${document.case_id}/documents/${document.document_id}/download`}
          isBusy={false}
          onApprove={vi.fn()}
        />,
      );

      expect(screen.getByText('문서·거래 확인')).toBeInTheDocument();
      expect(screen.getByText('Rule Engine')).toBeInTheDocument();
      expect(screen.getByText('Policy RAG')).toBeInTheDocument();
      expect(screen.getByText('LLM Evidence')).toBeInTheDocument();
      expect(screen.getByText('Human Gate')).toBeInTheDocument();
      expect(screen.getByText('판단 요약')).toBeInTheDocument();
      expect(screen.getByText('담당자 검토 사유')).toBeInTheDocument();
      expect(screen.getByText('핵심 위험 신호')).toBeInTheDocument();
      expect(screen.getByText('확인된 사실')).toBeInTheDocument();
      expect(screen.getByText('문서/거래 비교 결과')).toBeInTheDocument();
      expect(screen.getByText('RAG 정책 근거')).toBeInTheDocument();
      expect(screen.getByText('Agent Explanation')).toBeInTheDocument();
      expect(screen.getByText(gateType)).toBeInTheDocument();
      expect(screen.queryByText('Raw Event')).not.toBeInTheDocument();

      unmount();
    }
  });

  it('shows the transfer gate as a pending pre-execution review packet', () => {
    render(
      <OfficerReviewPanel
        gate={makeGate('transaction_exception_review')}
        documents={sampleDocuments}
        documentDownloadUrl={(document) => `/api/cases/${document.case_id}/documents/${document.document_id}/download`}
        isBusy={false}
        onApprove={vi.fn()}
      />,
    );

    expect(screen.getByText('위험 송금 Review Packet')).toBeInTheDocument();
    expect(screen.getByText('PENDING_REVIEW Transfer')).toBeInTheDocument();
    expect(screen.getAllByText(/8,000,000 KRW/).length).toBeGreaterThan(0);
    expect(screen.getByText(/송금은 실행 전 PENDING_REVIEW/)).toBeInTheDocument();
    expect(screen.getByText('LIMIT_EXCEEDED')).toBeInTheDocument();
    expect(screen.getByText('PAYEE_MISMATCH')).toBeInTheDocument();
    expect(screen.getByText('MISSING_REQUIRED_EVIDENCE')).toBeInTheDocument();
  });

  it('renders submitted document download actions without exposing storage paths', () => {
    render(
      <OfficerReviewPanel
        gate={makeGate('onboarding_officer_decision')}
        documents={sampleDocuments}
        documentDownloadUrl={(document) => `/api/cases/${document.case_id}/documents/${document.document_id}/download`}
        isBusy={false}
        onApprove={vi.fn()}
      />,
    );

    expect(screen.getByText('제출 문서')).toBeInTheDocument();
    expect(screen.getByText('여권')).toBeInTheDocument();
    expect(screen.getByText('비자')).toBeInTheDocument();
    expect(screen.getByText('입학허가서')).toBeInTheDocument();
    expect(screen.getByText('등록금 고지서')).toBeInTheDocument();
    expect(screen.getByText('거주증빙')).toBeInTheDocument();
    expect(screen.getAllByText('파싱 완료')).toHaveLength(4);
    expect(screen.getByText('검토 대상')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: '여권 원본 다운로드' })).toHaveAttribute(
      'href',
      '/api/cases/case-1/documents/doc-passport/download',
    );
    expect(screen.getByText('customer-passport-upload.pdf')).toBeInTheDocument();
    expect(screen.queryByText('passport.pdf')).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: '여권 원본 다운로드' })).toHaveAttribute(
      'download',
      'customer-passport-upload.pdf',
    );
    expect(screen.getByRole('link', { name: '거주증빙 원본 다운로드' })).toHaveAttribute(
      'title',
      '거주증빙 원본 다운로드',
    );
    expect(screen.queryByText(/storage\/uploads/)).not.toBeInTheDocument();
    expect(screen.queryByText(/file_path/)).not.toBeInTheDocument();
  });

  it('uses a document type filename fallback when the uploaded filename is missing', () => {
    const documents: readonly UploadedDocumentResponse[] = [
      {
        case_id: 'case-1',
        document_id: 'doc-passport',
        document_type: 'passport',
        source_type: 'uploaded_file',
        filename: null,
      },
    ];

    render(
      <OfficerReviewPanel
        gate={makeGate('onboarding_officer_decision')}
        documents={documents}
        documentDownloadUrl={(document) => `/api/cases/${document.case_id}/documents/${document.document_id}/download`}
        isBusy={false}
        onApprove={vi.fn()}
      />,
    );

    expect(screen.getByText('passport.pdf')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: '여권 원본 다운로드' })).toHaveAttribute(
      'download',
      'passport.pdf',
    );
  });
});

function makeGate(gateType: GateType): GateResponse {
  return {
    gate_id: `gate-${gateType}`,
    case_id: 'case-1',
    gate_type: gateType,
    status: 'PENDING',
    source_node: 'wait_for_officer',
    resume_node: 'apply_officer_decision',
    summary: '담당자 검토가 필요합니다.',
    created_at: '2026-06-09T00:00:00Z',
  };
}

const sampleDocuments: readonly UploadedDocumentResponse[] = [
  {
    case_id: 'case-1',
    document_id: 'doc-passport',
    document_type: 'passport',
    source_type: 'uploaded_file',
    filename: 'customer-passport-upload.pdf',
  },
  {
    case_id: 'case-1',
    document_id: 'doc-visa',
    document_type: 'visa',
    source_type: 'uploaded_file',
    filename: 'customer-visa-upload.pdf',
  },
  {
    case_id: 'case-1',
    document_id: 'doc-admission',
    document_type: 'admission_letter',
    source_type: 'uploaded_file',
    filename: 'customer-admission-upload.pdf',
  },
  {
    case_id: 'case-1',
    document_id: 'doc-tuition',
    document_type: 'tuition_invoice',
    source_type: 'uploaded_file',
    filename: 'customer-tuition-upload.pdf',
  },
  {
    case_id: 'case-1',
    document_id: 'doc-residence',
    document_type: 'residence_proof',
    source_type: 'uploaded_file',
    filename: 'customer-residence-upload.pdf',
  },
];
