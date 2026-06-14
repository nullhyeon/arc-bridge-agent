import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { DocumentUploadInput } from '../api/client';
import type { CustomerLanguage } from '../domain/language';
import { ArcConversionPanel } from './ArcConversionPanel';

describe('ArcConversionPanel', () => {
  it('renders ARC registration as a customer-facing account conversion step', () => {
    renderPanel();

    expect(screen.getByRole('heading', { name: 'ARC 등록' })).toBeInTheDocument();
    expect(screen.getByText('개인정보 보호를 위해 제출 파일은 계좌 전환 확인 목적으로만 사용됩니다.')).toBeInTheDocument();
    expect(screen.getByText('한도 제한 해제')).toBeInTheDocument();
    expect(screen.getByText('기존 거래내역 유지')).toBeInTheDocument();
    expect(screen.getByText('일반계좌 상태 전환')).toBeInTheDocument();
    expect(screen.queryByText(/Customer View|Agent/)).not.toBeInTheDocument();
  });

  it('uploads the selected ARC file', async () => {
    const user = userEvent.setup();
    const onUpload = vi.fn();
    renderPanel({ onUpload });

    const uploadSection = screen.getByRole('group', { name: 'ARC 파일 제출' });
    await user.upload(within(uploadSection).getByLabelText('ARC 파일 선택'), new File(['arc'], 'arc.pdf', { type: 'application/pdf' }));
    await user.click(screen.getByRole('button', { name: 'ARC 제출' }));

    expect(onUpload).toHaveBeenCalledWith(expect.objectContaining({ documentType: 'arc' }));
  });

  it('renders English ARC conversion copy', () => {
    renderPanel({ language: 'en' });

    expect(screen.getByRole('heading', { name: 'Register ARC' })).toBeInTheDocument();
    expect(screen.getByText('Lift transfer limits')).toBeInTheDocument();
    expect(screen.getByRole('group', { name: 'Submit ARC file' })).toBeInTheDocument();
    expect(screen.getByLabelText('Choose ARC file')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Submit ARC' })).toBeInTheDocument();
  });

  it('renders Chinese ARC conversion copy', () => {
    renderPanel({ language: 'zh' });

    expect(screen.getByRole('heading', { name: '登记 ARC' })).toBeInTheDocument();
    expect(screen.getByText('解除额度限制')).toBeInTheDocument();
    expect(screen.getByRole('group', { name: '提交 ARC 文件' })).toBeInTheDocument();
    expect(screen.getByLabelText('选择 ARC 文件')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '提交 ARC' })).toBeInTheDocument();
  });
});

function renderPanel({
  onUpload = vi.fn<(input: DocumentUploadInput) => void>(),
  language = 'ko',
}: {
  readonly onUpload?: (input: DocumentUploadInput) => void | Promise<void>;
  readonly language?: CustomerLanguage;
} = {}) {
  return render(
    <ArcConversionPanel
      onUpload={onUpload}
      isBusy={false}
      progressLabel=""
      language={language}
    />,
  );
}
