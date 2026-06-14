import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { DocumentUploadInput } from '../api/client';
import type { CustomerLanguage } from '../domain/language';
import { DocumentChecklistUpload } from './DocumentChecklistUpload';

describe('DocumentChecklistUpload', () => {
  it('renders required documents as customer-facing checklist rows', () => {
    renderUpload();

    expect(screen.getByRole('heading', { name: '서류 제출' })).toBeInTheDocument();
    expect(screen.getByText('필수 서류와 선택한 서비스에 필요한 서류를 준비해 주세요.')).toBeInTheDocument();
    expect(screen.getByText('기본 필수 서류')).toBeInTheDocument();
    expect(screen.getByText('선택한 서비스에 필요한 추가 서류')).toBeInTheDocument();
    expect(screen.getByText('본인 확인을 위해 필요합니다.')).toBeInTheDocument();
    expect(screen.getAllByText('제출 전').length).toBeGreaterThan(0);
    expect(screen.getAllByText('PDF, JPG, PNG · 최대 10MB').length).toBeGreaterThan(0);
    expect(screen.queryByLabelText('서류 확인 진행')).not.toBeInTheDocument();
    expect(screen.queryByText('0%')).not.toBeInTheDocument();
    expect(screen.queryByText(/Customer View|Agent|Uploaded|Empty/)).not.toBeInTheDocument();
    expect(screen.queryByText('문서 업로드/파싱')).not.toBeInTheDocument();
  });

  it('keeps progress hidden for the initial ready label', () => {
    renderUpload({ progressLabel: 'Ready' });

    expect(screen.queryByLabelText('?쒕쪟 ?뺤씤 吏꾪뻾')).not.toBeInTheDocument();
    expect(screen.queryByText('0%')).not.toBeInTheDocument();
  });

  it('places the document submit action in the panel footer', () => {
    renderUpload();

    expect(screen.getByRole('button', { name: '서류 제출' }).closest('.document-submit-footer')).not.toBeNull();
  });

  it('shows uploaded file actions and keeps progress hidden before submission', async () => {
    const user = userEvent.setup();
    renderUpload();

    const passportRow = screen.getByRole('group', { name: '여권' });
    await user.upload(within(passportRow).getByLabelText('여권 파일 업로드'), file('passport.pdf'));

    expect(within(passportRow).getByText('passport.pdf')).toBeInTheDocument();
    expect(within(passportRow).getByText('제출 준비 완료')).toBeInTheDocument();
    expect(within(passportRow).getByText('파일 교체')).toBeInTheDocument();
    expect(within(passportRow).getByRole('button', { name: '여권 삭제' })).toBeInTheDocument();
    expect(screen.queryByLabelText('서류 확인 진행')).not.toBeInTheDocument();
  });

  it('clears an uploaded file and disables submit until all required files are selected', async () => {
    const user = userEvent.setup();
    renderUpload();

    const passportRow = screen.getByRole('group', { name: '여권' });
    await user.upload(within(passportRow).getByLabelText('여권 파일 업로드'), file('passport.pdf'));
    await user.click(within(passportRow).getByRole('button', { name: '여권 삭제' }));

    expect(within(passportRow).queryByText('passport.pdf')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: '서류 제출' })).toBeDisabled();
  });

  it('shows customer-safe progress labels after submission starts', async () => {
    const user = userEvent.setup();
    const onUpload = vi.fn();
    renderUpload({ onUpload });

    await uploadRequiredStudentFiles(user);
    await user.click(screen.getByRole('button', { name: '서류 제출' }));

    expect(onUpload).toHaveBeenCalledTimes(1);
    expect(screen.getByText('서류 내용 확인')).toBeInTheDocument();
    expect(screen.getByText('누락 여부 확인')).toBeInTheDocument();
    expect(screen.queryByText(/LlamaParse|Agent Graph|Rule|Policy RAG|Human Gate/)).not.toBeInTheDocument();
  });

  it('renders English document checklist and document names', () => {
    renderUpload({ language: 'en' });

    expect(screen.getByRole('heading', { name: 'Submit documents' })).toBeInTheDocument();
    expect(screen.getByText('Required documents')).toBeInTheDocument();
    expect(screen.getByRole('group', { name: 'Passport' })).toBeInTheDocument();
    expect(screen.getByRole('group', { name: 'Residence proof' })).toBeInTheDocument();
    expect(screen.getAllByText('Not submitted').length).toBeGreaterThan(0);
    expect(screen.getAllByText('PDF, JPG, PNG · max 10MB').length).toBeGreaterThan(0);
  });

  it('renders Chinese document checklist and document names', () => {
    renderUpload({ language: 'zh' });

    expect(screen.getByRole('heading', { name: '提交资料' })).toBeInTheDocument();
    expect(screen.getByText('必需资料')).toBeInTheDocument();
    expect(screen.getByRole('group', { name: '护照' })).toBeInTheDocument();
    expect(screen.getByRole('group', { name: '居住证明' })).toBeInTheDocument();
    expect(screen.getAllByText('未提交').length).toBeGreaterThan(0);
    expect(screen.getAllByText('PDF、JPG、PNG · 最大 10MB').length).toBeGreaterThan(0);
  });
});

function renderUpload({
  progressLabel = '',
  language = 'ko',
  onUpload = vi.fn(),
}: {
  readonly progressLabel?: string;
  readonly language?: CustomerLanguage;
  readonly onUpload?: (inputs: DocumentUploadInput[]) => void;
} = {}) {
  return render(
    <DocumentChecklistUpload
      playbookId="student"
      onUpload={onUpload}
      isBusy={progressLabel.length > 0}
      progressLabel={progressLabel}
      language={language}
    />,
  );
}

function file(name: string) {
  return new File(['demo'], name, { type: 'application/pdf' });
}

async function uploadRequiredStudentFiles(user: ReturnType<typeof userEvent.setup>) {
  await user.upload(screen.getByLabelText('여권 파일 업로드'), file('passport.pdf'));
  await user.upload(screen.getByLabelText('비자 파일 업로드'), file('visa.pdf'));
  await user.upload(screen.getByLabelText('입학허가서 파일 업로드'), file('admission.pdf'));
  await user.upload(screen.getByLabelText('등록금 고지서 파일 업로드'), file('tuition.pdf'));
  await user.upload(screen.getByLabelText('거주증빙 파일 업로드'), file('residence.pdf'));
}
