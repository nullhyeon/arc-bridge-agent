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
  const downloadableDocuments = documents
    .filter((document) => document.source_type === 'uploaded_file')
    .toSorted((left, right) => documentOrder(left.document_type) - documentOrder(right.document_type));

  return (
    <section className="review-decision-section submitted-document-card">
      <div className="review-section-title">
        <Download size={16} aria-hidden="true" />
        <h2>제출 문서</h2>
      </div>

      {downloadableDocuments.length > 0 ? (
        <ul className="submitted-document-list">
          {downloadableDocuments.map((document) => {
            const label = DOCUMENT_LABELS[document.document_type];
            const filename = document.filename || DOCUMENT_FILENAMES[document.document_type];
            const downloadLabel = `${label} 원본 다운로드`;
            const status = documentStatus(gateType, document.document_type);

            return (
              <li className="submitted-document-row" key={document.document_id}>
                <div className="submitted-document-main">
                  <span className={`submitted-document-status submitted-document-status--${status}`}>
                    {documentStatusLabel(status)}
                  </span>
                  <span className="submitted-document-name">{label}</span>
                  <span className="submitted-document-filename">{filename}</span>
                </div>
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
              </li>
            );
          })}
        </ul>
      ) : (
        <p className="submitted-document-empty">업로드된 원본 문서가 없습니다.</p>
      )}
    </section>
  );
}

type SubmittedDocumentStatus = 'parsed' | 'review';

const DOCUMENT_ORDER = [
  'passport',
  'visa',
  'admission_letter',
  'tuition_invoice',
  'residence_proof',
  'employment_contract',
  'workplace_confirmation',
  'lease_contract',
  'landlord_account',
  'arc',
] as const satisfies readonly DocumentType[];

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

function documentOrder(documentType: DocumentType): number {
  const index = DOCUMENT_ORDER.indexOf(documentType);
  return index === -1 ? DOCUMENT_ORDER.length : index;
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
    default:
      return assertNever(status);
  }
}

function assertNever(value: never): never {
  throw new Error(`Unhandled submitted document value: ${value}`);
}
