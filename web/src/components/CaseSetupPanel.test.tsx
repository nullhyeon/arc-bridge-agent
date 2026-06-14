import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { ApplicantSummary } from '../api/types';
import { playbooks } from '../domain/playbooks';
import { CaseSetupPanel } from './CaseSetupPanel';

describe('CaseSetupPanel', () => {
  it('renders a student application confirmation without raw task IDs', async () => {
    const user = userEvent.setup();
    const onCreate = vi.fn();
    renderCaseSetup({ onCreate });

    expect(screen.getByRole('heading', { name: '신청 정보 확인' })).toBeInTheDocument();
    expect(screen.getByText('기본 정보')).toBeInTheDocument();
    expect(screen.getByText('체류 정보')).toBeInTheDocument();
    expect(screen.getByText('필요한 서비스')).toBeInTheDocument();
    expect(screen.getByText('Zhang Wei')).toBeInTheDocument();
    expect(screen.getByText('2001.03.15')).toBeInTheDocument();
    expect(screen.getByText('중국')).toBeInTheDocument();
    expect(screen.getByText('유학')).toBeInTheDocument();
    expect(screen.getByText('D-2 유학')).toBeInTheDocument();
    expect(screen.getByText('전북대학교')).toBeInTheDocument();
    expect(screen.getByText('제한계좌 개설')).toBeInTheDocument();
    expect(screen.getByText('등록금 납부 준비')).toBeInTheDocument();
    expect(screen.getByText('주거 보증금 송금 준비')).toBeInTheDocument();
    expect(screen.queryByText(/limited_account|housing_deposit|tuition/)).not.toBeInTheDocument();
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: '신청 시작' }));

    expect(onCreate).toHaveBeenCalledWith(playbooks.student.defaultApplicant);
  });

  it('renders a foreign worker application confirmation with worker services', () => {
    renderCaseSetup({
      playbookId: 'foreign_worker',
      applicant: playbooks.foreign_worker.defaultApplicant,
    });

    expect(screen.getByText('Maria Santos')).toBeInTheDocument();
    expect(screen.getByText('필리핀')).toBeInTheDocument();
    expect(screen.getByText('근로')).toBeInTheDocument();
    expect(screen.getByText('E-9 근로')).toBeInTheDocument();
    expect(screen.getByText('고용 정보')).toBeInTheDocument();
    expect(screen.getByText('급여 수취 준비')).toBeInTheDocument();
    expect(screen.getByText('월세 송금 준비')).toBeInTheDocument();
    expect(screen.queryByText(/salary_receipt|monthly_rent/)).not.toBeInTheDocument();
  });
});

function renderCaseSetup({
  playbookId = 'student',
  applicant = playbooks.student.defaultApplicant,
  onCreate = vi.fn(),
}: {
  readonly playbookId?: 'student' | 'foreign_worker';
  readonly applicant?: ApplicantSummary;
  readonly onCreate?: (applicant: ApplicantSummary) => void;
} = {}) {
  return render(
    <CaseSetupPanel
      playbookId={playbookId}
      applicant={applicant}
      onCreate={onCreate}
      isBusy={false}
      language="ko"
    />,
  );
}
