import { describe, expect, it } from 'vitest';
import type { ApplicantSummary } from '../api/types';
import { customerApplicationDisplayFor } from './customerApplicationDisplay';
import { playbooks } from './playbooks';

describe('customerApplicationDisplayFor', () => {
  it('maps the student playbook to customer-facing service labels', () => {
    const display = customerApplicationDisplayFor('student', playbooks.student.defaultApplicant);

    expect(display.title).toBe('신청 정보 확인');
    expect(display.basicInfo.map((field) => field.label)).toEqual(['영문 이름', '생년월일', '국적']);
    expect(display.stayInfo.map((field) => field.label)).toEqual(['체류 목적', '체류 자격', '입국일', '학교']);
    expect(display.services.map((service) => service.label)).toEqual([
      '제한계좌 개설',
      '등록금 납부 준비',
      '주거 보증금 송금 준비',
    ]);
    expect(display.services.map((service) => service.value)).not.toContain('limited_account');
    expect(display.stayInfo.find((field) => field.label === '체류 목적')?.value).toBe('유학');
  });

  it('maps the foreign worker playbook to customer-facing service labels', () => {
    const display = customerApplicationDisplayFor('foreign_worker', playbooks.foreign_worker.defaultApplicant);

    expect(display.stayInfo.map((field) => field.label)).toEqual(['체류 목적', '체류 자격', '입국일', '고용 정보']);
    expect(display.services.map((service) => service.label)).toEqual([
      '제한계좌 개설',
      '급여 수취 준비',
      '월세 송금 준비',
    ]);
    expect(display.services.map((service) => service.value)).not.toContain('salary_receipt');
    expect(display.stayInfo.find((field) => field.label === '체류 목적')?.value).toBe('근로');
  });

  it('keeps unmapped service values hidden behind a customer-safe fallback label', () => {
    const applicant: ApplicantSummary = {
      ...playbooks.student.defaultApplicant,
      requested_financial_tasks: ['unknown_task'],
    };

    const display = customerApplicationDisplayFor('student', applicant);

    expect(display.services).toEqual([{ label: '선택 서비스 확인', value: 'unknown_task' }]);
  });
});
