import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { DocumentType, GateResponse, GateType, UploadedDocumentResponse } from '../api/types';
import { OfficerReviewPanel } from './OfficerReviewPanel';

const gateTypes: readonly GateType[] = [
  'onboarding_officer_decision',
  'transaction_exception_review',
  'arc_conversion_decision',
];

describe('OfficerReviewPanel', () => {
  it('renders the same internal officer console pattern for every gate', () => {
    for (const gateType of gateTypes) {
      const { unmount } = renderPanel(gateType, documentsForGate(gateType));

      expect(screen.getByText('심사 업무')).toBeInTheDocument();
      expect(screen.getByText('판단 요약')).toBeInTheDocument();
      expect(screen.getByText('담당자 검토 사유')).toBeInTheDocument();
      expect(screen.getByText('확인 태그')).toBeInTheDocument();
      expect(screen.getByText('핵심 검토 항목')).toBeInTheDocument();
      expect(screen.getByText('제출 문서')).toBeInTheDocument();
      expect(screen.getByText(/정상 \d/)).toBeInTheDocument();
      expect(screen.getByText(/확인 필요 \d/)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /전체 근거 항목/ })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /정책 근거 후보/ })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /심사 보조 메모/ })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: '승인' })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: '거절' })).toBeInTheDocument();
      // Supplement requests are only supported end-to-end for onboarding
      // gates, so the button must not pretend to exist elsewhere.
      if (gateType === 'onboarding_officer_decision') {
        expect(screen.getByRole('button', { name: '보완 요청' })).toBeInTheDocument();
      } else {
        expect(screen.queryByRole('button', { name: '보완 요청' })).not.toBeInTheDocument();
      }
      expect(screen.queryByText('담당자 화면')).not.toBeInTheDocument();
      expect(screen.queryByLabelText('처리 요약')).not.toBeInTheDocument();
      expect(screen.queryByText('Rule Engine')).not.toBeInTheDocument();
      expect(screen.queryByText('Policy RAG')).not.toBeInTheDocument();
      expect(screen.queryByText('LLM Evidence')).not.toBeInTheDocument();
      expect(screen.queryByText('Human Gate')).not.toBeInTheDocument();
      expect(screen.queryByText('Review Packet')).not.toBeInTheDocument();

      unmount();
    }
  });

  it('keeps onboarding evidence business-facing with actual uploaded filenames', () => {
    renderPanel('onboarding_officer_decision', onboardingDocuments);

    expect(screen.getByText('온보딩 심사 패킷')).toBeInTheDocument();
    expect(screen.getByText('담당자 확인 필요')).toBeInTheDocument();
    expect(screen.getAllByText(/거주증빙 원본 확인 필요/).length).toBeGreaterThan(0);
    expect(screen.getByText('RESIDENCE_PROOF_REVIEW')).toBeInTheDocument();
    expect(screen.getByText('customer-passport-upload.pdf')).toBeInTheDocument();
    expect(screen.getByText('customer-residence-upload.pdf')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: '여권 원본 다운로드' })).toHaveAttribute(
      'download',
      'customer-passport-upload.pdf',
    );
    expect(screen.queryByText('passport.pdf')).not.toBeInTheDocument();
  });

  it('shows the risky transfer as Park Jisoo plus missing lessor account evidence', () => {
    renderPanel('transaction_exception_review', onboardingDocuments);

    expect(screen.getByText('송금 사전심사 패킷')).toBeInTheDocument();
    expect(screen.getByText('송금 실행 전 보류')).toBeInTheDocument();
    expect(screen.getByText('8,000,000 KRW / 한도 3,000,000 KRW / 실행 전 보류')).toBeInTheDocument();
    expect(screen.getAllByText(/8,000,000 KRW/).length).toBeGreaterThan(0);
    expect(screen.getByText('Park Jisoo')).toBeInTheDocument();
    expect(screen.getByText('LESSOR_ACCOUNT_UNVERIFIED')).toBeInTheDocument();
    expect(screen.getByText('MISSING_REQUIRED_EVIDENCE')).toBeInTheDocument();
    expect(screen.getByText('임대인 계좌 증빙')).toBeInTheDocument();
    expect(screen.getAllByText('보완 필요').length).toBeGreaterThan(0);
    expect(screen.queryByText('PAYEE_MISMATCH')).not.toBeInTheDocument();
    expect(screen.queryByText('Kim Minho')).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: '임대차계약서 원본 다운로드' })).not.toBeInTheDocument();
  });

  it('keeps ARC conversion evidence in the same console pattern with the uploaded ARC file', () => {
    renderPanel('arc_conversion_decision', arcDocuments);

    expect(screen.getByText('일반계좌 전환 패킷')).toBeInTheDocument();
    expect(screen.getByText('전환 승인 검토')).toBeInTheDocument();
    expect(screen.getByText(/ARC 원본 확인 필요/)).toBeInTheDocument();
    expect(screen.getByText('IDENTITY_MATCH_REVIEW')).toBeInTheDocument();
    expect(screen.getByText('customer-arc-upload.pdf')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: '외국인등록증 원본 다운로드' })).toHaveAttribute(
      'download',
      'customer-arc-upload.pdf',
    );
  });

  it('expands one detail section at a time', async () => {
    const user = userEvent.setup();
    renderPanel('transaction_exception_review', onboardingDocuments);

    expect(screen.queryByText('settlement_transaction_review_policy#TX-007')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /정책 근거 후보/ }));
    expect(screen.getByText('settlement_transaction_review_policy#TX-007')).toBeInTheDocument();
    expect(screen.getAllByText('담당자 체크포인트').length).toBeGreaterThan(0);

    await user.click(screen.getByRole('button', { name: /심사 보조 메모/ }));
    expect(screen.queryByText('settlement_transaction_review_policy#TX-007')).not.toBeInTheDocument();
    expect(screen.getByText(/자동 검토는 송금 금액이 제한계좌 일일 한도를 초과/)).toBeInTheDocument();
    expect(screen.queryByText(/Rule Engine|Policy RAG|LLM Evidence|Human Gate|Agent는/)).not.toBeInTheDocument();
  });

  it('prefers live case data over the demo preset when available', () => {
    render(
      <OfficerReviewPanel
        gate={makeGate('onboarding_officer_decision')}
        task={{
          business_id: 'ONB-777',
          case_id: 'case-1',
          customer_name: 'Kim Hana',
          gate_id: 'gate-onboarding_officer_decision',
          gate_type: 'onboarding_officer_decision',
          priority: 'high',
          received_at: '2026-06-20T10:30:00Z',
          review_reasons: ['비자 유형 확인 필요'],
          risk_signals: ['VISA_TYPE_REVIEW'],
          status: 'pending',
          summary: '실제 케이스 요약입니다.',
          title: '온보딩 심사',
        }}
        caseState={{
          applicant: {
            full_name: 'Kim Hana',
            nationality: 'Vietnam',
            birth_date: '2002-01-05',
            self_declared_purpose: 'study',
          },
          review_packet: {
            packet_id: 'packet-1',
            summary: '실제 검토 패킷 요약입니다.',
            findings: [
              {
                finding_type: 'VISA_TYPE_MISMATCH',
                severity: 'high',
                message: '비자 유형이 플레이북 기준과 다릅니다.',
                recommended_action: '비자 원본 확인',
              },
            ],
            policy_assessment: {
              rationale: '정책 근거 기반 검토 메모입니다.',
              officer_checkpoints: ['비자 원본 확인'],
              retrieved_policy_refs: [
                {
                  policy_id: 'student_onboarding_policy',
                  section: 'VISA-01',
                  title: '유학생 비자 확인 기준',
                  quote: '유학생은 D-2 또는 D-4 비자를 보유해야 한다.',
                },
              ],
            },
          },
        }}
        documents={onboardingDocuments}
        documentDownloadUrl={(document) => `/api/${document.document_id}`}
        isBusy={false}
        onDecide={vi.fn()}
      />,
    );

    expect(screen.getAllByText(/Kim Hana/).length).toBeGreaterThan(0);
    expect(screen.getByText(/ONB-777/)).toBeInTheDocument();
    expect(screen.getAllByText('실제 검토 패킷 요약입니다.').length).toBeGreaterThan(0);
    expect(screen.getAllByText('비자 유형 확인 필요').length).toBeGreaterThan(0);
    expect(screen.getByText('VISA_TYPE_REVIEW')).toBeInTheDocument();
    expect(screen.getAllByText('VISA_TYPE_MISMATCH').length).toBeGreaterThan(0);
    expect(screen.queryByText(/WEI ZHANG/)).not.toBeInTheDocument();
    expect(screen.queryByText(/ONB-019/)).not.toBeInTheDocument();
    expect(screen.queryByText('RESIDENCE_PROOF_REVIEW')).not.toBeInTheDocument();
  });

  it('confirms approval in a modal and passes the officer notes to the handler', async () => {
    const user = userEvent.setup();
    const onDecide = vi.fn();
    renderPanel('onboarding_officer_decision', onboardingDocuments, onDecide);

    await user.click(screen.getByRole('button', { name: '승인' }));

    const dialog = screen.getByRole('dialog', { name: '승인 처리' });
    expect(within(dialog).getByText(/이 업무를 승인하시겠습니까/)).toBeInTheDocument();
    expect(within(dialog).getByText('결정 후 상태 변화')).toBeInTheDocument();
    expect(within(dialog).getByText('고객 안내 문구 미리보기')).toBeInTheDocument();
    expect(onDecide).not.toHaveBeenCalled();

    await user.type(within(dialog).getByRole('textbox'), '거주 증빙 원본 확인 완료');
    await user.click(within(dialog).getByRole('button', { name: '승인 확정' }));

    expect(onDecide).toHaveBeenCalledWith('approve', '거주 증빙 원본 확인 완료');
  });

  it('requires officer notes before a supplement request can be sent', async () => {
    const user = userEvent.setup();
    const onDecide = vi.fn();
    renderPanel('onboarding_officer_decision', onboardingDocuments, onDecide);

    await user.click(screen.getByRole('button', { name: '보완 요청' }));

    const dialog = screen.getByRole('dialog', { name: '보완 요청' });
    const confirm = within(dialog).getByRole('button', { name: '보완 요청 발송' });
    expect(confirm).toBeDisabled();

    await user.type(within(dialog).getByRole('textbox'), '거주 증빙 원본을 다시 제출해 주세요.');
    expect(confirm).toBeEnabled();
    await user.click(confirm);

    expect(onDecide).toHaveBeenCalledWith('supplement', '거주 증빙 원본을 다시 제출해 주세요.');
  });

  it('requires officer notes before a rejection is confirmed', async () => {
    const user = userEvent.setup();
    const onDecide = vi.fn();
    renderPanel('transaction_exception_review', onboardingDocuments, onDecide);

    await user.click(screen.getByRole('button', { name: '거절' }));

    const dialog = screen.getByRole('dialog', { name: '거절 처리' });
    const confirm = within(dialog).getByRole('button', { name: '거절 확정' });
    expect(confirm).toBeDisabled();

    await user.type(within(dialog).getByRole('textbox'), '임대인 계좌 증빙이 확인되지 않았습니다.');
    await user.click(confirm);

    expect(onDecide).toHaveBeenCalledWith('reject', '임대인 계좌 증빙이 확인되지 않았습니다.');
  });
});

function renderPanel(
  gateType: GateType,
  documents: readonly UploadedDocumentResponse[],
  onDecide = vi.fn(),
) {
  return render(
    <OfficerReviewPanel
      gate={makeGate(gateType)}
      documents={documents}
      documentDownloadUrl={(document) => `/api/cases/${document.case_id}/documents/${document.document_id}/download`}
      isBusy={false}
      onDecide={onDecide}
    />,
  );
}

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

function uploadedDocument(documentType: DocumentType, filename: string): UploadedDocumentResponse {
  return {
    case_id: 'case-1',
    document_id: `doc-${documentType}`,
    document_type: documentType,
    source_type: 'uploaded_file',
    filename,
  };
}

function documentsForGate(gateType: GateType): readonly UploadedDocumentResponse[] {
  switch (gateType) {
    case 'onboarding_officer_decision':
    case 'transaction_exception_review':
      return onboardingDocuments;
    case 'arc_conversion_decision':
      return arcDocuments;
    default:
      return assertNever(gateType);
  }
}

const onboardingDocuments: readonly UploadedDocumentResponse[] = [
  uploadedDocument('passport', 'customer-passport-upload.pdf'),
  uploadedDocument('visa', 'customer-visa-upload.pdf'),
  uploadedDocument('admission_letter', 'customer-admission-upload.pdf'),
  uploadedDocument('tuition_invoice', 'customer-tuition-upload.pdf'),
  uploadedDocument('residence_proof', 'customer-residence-upload.pdf'),
];

const arcDocuments: readonly UploadedDocumentResponse[] = [
  uploadedDocument('arc', 'customer-arc-upload.pdf'),
];

function assertNever(value: never): never {
  throw new Error(`Unhandled test gate: ${value}`);
}
