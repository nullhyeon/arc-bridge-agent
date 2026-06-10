import { Download } from 'lucide-react';
import type { DocumentType, GateType, UploadedDocumentResponse } from '../api/types';

export function SubmittedDocumentList({
  gateType,
  documents,
  documentDownloadUrl,
}: {
  gateType: GateType;
  documents: readonly UploadedDocumentResponse[];
  documentDownloadUrl: (document: UploadedDocumentResponse) => string;
}) {
  const requiredDocuments = REQUIRED_DOCUMENTS[gateType];
  const uploadedByType = new Map<DocumentType, UploadedDocumentResponse>();

  for (const document of documents) {
    if (document.source_type === 'uploaded_file') {
      uploadedByType.set(document.document_type, document);
    }
  }

  return (
    <section className="review-decision-section submitted-document-card">
      <div className="review-section-title">
        <Download size={16} aria-hidden="true" />
        <h2>제출 문서</h2>
      </div>

      <ul className="submitted-document-list">
        {requiredDocuments.map((slot) => {
          const document = uploadedByType.get(slot.documentType);
          const filename = document?.filename ?? DOCUMENT_FILENAMES[slot.documentType];
          const status = document ? documentStatus(gateType, slot.documentType) : 'missing';

          return (
            <li className="submitted-document-row" key={slot.documentType}>
              <div className="submitted-document-main">
                <span className={`submitted-document-status submitted-document-status--${status}`}>
                  {documentStatusLabel(status)}
                </span>
                <span className="submitted-document-name">{slot.label}</span>
                <span className="submitted-document-filename">{document ? filename : slot.missingText}</span>
              </div>
              {document ? (
                <SubmittedDocumentDownload
                  document={document}
                  documentDownloadUrl={documentDownloadUrl}
                  filename={filename}
                  label={slot.label}
                />
              ) : (
                <span className="submitted-document-missing">원본 대기</span>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function SubmittedDocumentDownload({
  document,
  documentDownloadUrl,
  filename,
  label,
}: {
  document: UploadedDocumentResponse;
  documentDownloadUrl: (document: UploadedDocumentResponse) => string;
  filename: string;
  label: string;
}) {
  const downloadLabel = `${label} 원본 다운로드`;

  return (
    <a
      aria-label={downloadLabel}
      className="submitted-document-download"
      download={filename}
      href={documentDownloadUrl(document)}
      title={downloadLabel}
    >
      <Download size={15} aria-hidden="true" />
      <span>원본 다운로드</span>
    </a>
  );
}

type SubmittedDocumentStatus = 'missing' | 'parsed' | 'review';

interface RequiredDocumentSlot {
  readonly documentType: DocumentType;
  readonly label: string;
  readonly missingText: string;
}

const DOCUMENT_LABELS = {
  passport: '여권',
  visa: '비자',
  admission_letter: '입학허가서',
  tuition_invoice: '등록금 고지서',
  residence_proof: '거주증빙',
  employment_contract: '고용계약서',
  workplace_confirmation: '근무처 확인서',
  lease_contract: '임대차계약서',
  landlord_account: '임대인 계좌확인서',
  arc: '외국인등록증',
} satisfies Record<DocumentType, string>;

const DOCUMENT_FILENAMES = {
  passport: 'passport.pdf',
  visa: 'visa.pdf',
  admission_letter: 'admission_letter.pdf',
  tuition_invoice: 'tuition_invoice.pdf',
  residence_proof: 'residence_proof.pdf',
  employment_contract: 'employment_contract.pdf',
  workplace_confirmation: 'workplace_confirmation.pdf',
  lease_contract: 'lease_contract.pdf',
  landlord_account: 'landlord_account.pdf',
  arc: 'arc.pdf',
} satisfies Record<DocumentType, string>;

const REQUIRED_DOCUMENTS = {
  onboarding_officer_decision: [
    requiredDocument('passport', '제출 필요'),
    requiredDocument('visa', '제출 필요'),
    requiredDocument('admission_letter', '제출 필요'),
    requiredDocument('tuition_invoice', '제출 필요'),
    requiredDocument('residence_proof', '원본 확인 필요'),
  ],
  transaction_exception_review: [
    requiredDocument('lease_contract', '보증금 송금 목적 확인 필요'),
    requiredDocument('landlord_account', '계좌 소유 확인 문서 필요'),
  ],
  arc_conversion_decision: [
    requiredDocument('arc', 'ARC 원본 확인 필요'),
  ],
} satisfies Record<GateType, readonly RequiredDocumentSlot[]>;

function requiredDocument(documentType: DocumentType, missingText: string): RequiredDocumentSlot {
  return {
    documentType,
    label: DOCUMENT_LABELS[documentType],
    missingText,
  };
}

function documentStatus(gateType: GateType, documentType: DocumentType): SubmittedDocumentStatus {
  switch (gateType) {
    case 'onboarding_officer_decision':
      return documentType === 'residence_proof' ? 'review' : 'parsed';
    case 'transaction_exception_review':
      return documentType === 'lease_contract' || documentType === 'landlord_account' ? 'review' : 'parsed';
    case 'arc_conversion_decision':
      return documentType === 'arc' ? 'review' : 'parsed';
    default:
      return assertNever(gateType);
  }
}

function documentStatusLabel(status: SubmittedDocumentStatus): string {
  switch (status) {
    case 'parsed':
      return '파싱 완료';
    case 'review':
      return '검토 대상';
    case 'missing':
      return '보완 필요';
    default:
      return assertNever(status);
  }
}

function assertNever(value: never): never {
  throw new Error(`Unhandled submitted document value: ${value}`);
}
