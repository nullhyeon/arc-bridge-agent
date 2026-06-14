import { CheckCircle2, IdCard, ShieldCheck, UploadCloud } from 'lucide-react';
import { useState } from 'react';
import type { DocumentUploadInput } from '../api/client';
import type { CustomerLanguage } from '../domain/language';

export function ArcConversionPanel({
  onUpload,
  isBusy,
  progressLabel,
  language = 'ko',
}: {
  onUpload: (input: DocumentUploadInput) => void | Promise<void>;
  isBusy: boolean;
  progressLabel: string;
  language?: CustomerLanguage;
}) {
  const [file, setFile] = useState<File>();
  const copy = arcCopy[language];

  return (
    <section className="workspace-panel">
      <div className="section-heading">
        <IdCard size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">{copy.eyebrow}</p>
          <h1>{copy.title}</h1>
          <p>{copy.description}</p>
        </div>
      </div>
      <div className="arc-conversion-summary">
        {copy.benefits.map((item) => (
          <div key={item}>
            <CheckCircle2 size={16} aria-hidden="true" />
            <span>{item}</span>
          </div>
        ))}
      </div>
      <div className="arc-upload-box" role="group" aria-label={copy.uploadGroup}>
        <div className="arc-upload-box__icon">
          <UploadCloud size={22} aria-hidden="true" />
        </div>
        <div className="arc-upload-box__body">
          <strong>{copy.uploadTitle}</strong>
          <p>{copy.uploadDescription}</p>
          <small>{file ? file.name : copy.format}</small>
        </div>
        <label className="arc-upload-box__picker">
          {copy.picker}
          <input
            type="file"
            accept=".pdf,.png,.jpg,.jpeg"
            aria-label={copy.picker}
            onChange={(event) => setFile(event.target.files?.[0])}
          />
        </label>
      </div>
      <div className="panel-footer">
        <p>
          <ShieldCheck size={14} aria-hidden="true" />
          {progressLabel || copy.footer}
        </p>
        <button
          className="primary-button"
          disabled={!file || isBusy}
          type="button"
          onClick={() => file && onUpload({ documentType: 'arc', file })}
        >
          {copy.submit}
        </button>
      </div>
    </section>
  );
}

const arcCopy = {
  ko: {
    eyebrow: '계좌 전환',
    title: 'ARC 등록',
    description: '개인정보 보호를 위해 제출 파일은 계좌 전환 확인 목적으로만 사용됩니다.',
    benefits: ['한도 제한 해제', '기존 거래내역 유지', '일반계좌 상태 전환'],
    uploadGroup: 'ARC 파일 제출',
    uploadTitle: 'ARC 파일 제출',
    uploadDescription: '영문명, 생년월일, 체류자격을 기존 신청 정보와 함께 확인합니다.',
    format: 'PDF, PNG, JPG 파일을 제출할 수 있습니다.',
    picker: 'ARC 파일 선택',
    footer: '제출 후 담당자가 ARC 원본과 기존 고객정보를 확인합니다.',
    submit: 'ARC 제출',
  },
  en: {
    eyebrow: 'Account conversion',
    title: 'Register ARC',
    description: 'Your file is used only to confirm account conversion and protect your personal information.',
    benefits: ['Lift transfer limits', 'Keep existing history', 'Convert to standard account'],
    uploadGroup: 'Submit ARC file',
    uploadTitle: 'Submit ARC file',
    uploadDescription: 'We check your English name, birth date, and visa status against your existing application.',
    format: 'You can submit PDF, PNG, or JPG files.',
    picker: 'Choose ARC file',
    footer: 'After submission, a bank officer checks the ARC original and your existing customer information.',
    submit: 'Submit ARC',
  },
  zh: {
    eyebrow: '账户转换',
    title: '登记 ARC',
    description: '为保护个人信息，提交文件仅用于账户转换确认。',
    benefits: ['解除额度限制', '保留既有交易记录', '转换为普通账户'],
    uploadGroup: '提交 ARC 文件',
    uploadTitle: '提交 ARC 文件',
    uploadDescription: '将英文姓名、出生日期和停留资格与既有申请信息一并确认。',
    format: '可以提交 PDF、PNG、JPG 文件。',
    picker: '选择 ARC 文件',
    footer: '提交后，柜员将确认 ARC 原件和既有客户信息。',
    submit: '提交 ARC',
  },
} satisfies Record<CustomerLanguage, {
  eyebrow: string;
  title: string;
  description: string;
  benefits: readonly string[];
  uploadGroup: string;
  uploadTitle: string;
  uploadDescription: string;
  format: string;
  picker: string;
  footer: string;
  submit: string;
}>;
