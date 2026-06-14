import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { ApplicantSummary } from '../api/types';
import { playbooks } from '../domain/playbooks';
import { ApplicationInputPanel } from './ApplicationInputPanel';

describe('ApplicationInputPanel', () => {
  it('collects student applicant fields and checked services before confirmation', async () => {
    const user = userEvent.setup();
    const onContinue = vi.fn();

    renderInput({ onContinue });

    expect(screen.getByRole('heading', { name: '신청 정보 입력' })).toBeInTheDocument();
    expect(screen.getByLabelText('영문 이름')).toHaveValue('Zhang Wei');
    expect(screen.getByLabelText('제한계좌 개설')).toBeChecked();
    expect(screen.getByLabelText('제한계좌 개설')).toBeDisabled();
    expect(screen.getByLabelText('등록금 납부 준비')).toBeChecked();
    expect(screen.getByLabelText('주거 보증금 송금 준비')).toBeChecked();

    await user.clear(screen.getByLabelText('영문 이름'));
    await user.type(screen.getByLabelText('영문 이름'), 'Li Mei');
    await user.click(screen.getByLabelText('주거 보증금 송금 준비'));
    await user.click(screen.getByRole('button', { name: '입력 내용 확인' }));

    expect(onContinue).toHaveBeenCalledWith({
      ...playbooks.student.defaultApplicant,
      full_name: 'Li Mei',
      requested_financial_tasks: ['limited_account', 'tuition'],
    });
  });

  it('renders worker service options for the foreign worker playbook', () => {
    renderInput({
      playbookId: 'foreign_worker',
      applicant: playbooks.foreign_worker.defaultApplicant,
    });

    expect(screen.getByLabelText('급여 수취 준비')).toBeChecked();
    expect(screen.getByLabelText('월세 송금 준비')).toBeChecked();
    expect(screen.queryByLabelText('등록금 납부 준비')).not.toBeInTheDocument();
  });
});

function renderInput({
  playbookId = 'student',
  applicant = playbooks.student.defaultApplicant,
  onContinue = vi.fn(),
}: {
  readonly playbookId?: 'student' | 'foreign_worker';
  readonly applicant?: ApplicantSummary;
  readonly onContinue?: (applicant: ApplicantSummary) => void;
} = {}) {
  return render(
    <ApplicationInputPanel
      playbookId={playbookId}
      applicant={applicant}
      onContinue={onContinue}
      language="ko"
    />,
  );
}
