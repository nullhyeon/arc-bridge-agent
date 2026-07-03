import { CheckCircle2, MessageSquareText, XCircle } from 'lucide-react';
import { useState } from 'react';

export type OfficerDecisionAction = 'approve' | 'reject' | 'supplement';

export function OfficerReviewActions({
  isBusy,
  canRequestSupplement,
  onDecide,
  reviewReasons,
  title,
}: {
  isBusy: boolean;
  canRequestSupplement: boolean;
  onDecide: (action: OfficerDecisionAction, notes: string) => void;
  reviewReasons: readonly string[];
  title: string;
}) {
  const [dialog, setDialog] = useState<OfficerDecisionAction | null>(null);

  return (
    <>
      <div className="officer-action-bar" aria-label="담당자 결정">
        <button className="primary-button" disabled={isBusy} type="button" onClick={() => setDialog('approve')}>
          <CheckCircle2 size={19} aria-hidden="true" />
          승인
        </button>
        {canRequestSupplement ? (
          <button className="secondary-button" disabled={isBusy} type="button" onClick={() => setDialog('supplement')}>
            <MessageSquareText size={18} aria-hidden="true" />
            보완 요청
          </button>
        ) : null}
        <button
          className="secondary-button secondary-button--danger"
          disabled={isBusy}
          type="button"
          onClick={() => setDialog('reject')}
        >
          <XCircle size={18} aria-hidden="true" />
          거절
        </button>
      </div>
      {dialog && (
        <ActionDialog
          dialog={dialog}
          onClose={() => setDialog(null)}
          onConfirm={(notes) => {
            onDecide(dialog, notes);
            setDialog(null);
          }}
          reviewReasons={reviewReasons}
          title={title}
        />
      )}
    </>
  );
}

function ActionDialog({
  dialog,
  onClose,
  onConfirm,
  reviewReasons,
  title,
}: {
  dialog: OfficerDecisionAction;
  onClose: () => void;
  onConfirm: (notes: string) => void;
  reviewReasons: readonly string[];
  title: string;
}) {
  const [notes, setNotes] = useState('');
  const copy = actionDialogCopy(dialog);
  const consequence = consequenceForTitle(title, dialog);
  // Approval may fall back to a neutral recorded reason; supplement and
  // rejection always require the officer's own words.
  const requiresNotes = dialog !== 'approve';
  const trimmedNotes = notes.trim();

  return (
    <div className="officer-modal-backdrop" role="presentation">
      <section aria-labelledby="officer-action-dialog-title" className="officer-modal" role="dialog" aria-modal="true">
        <div className="officer-modal-header">
          <span>{title}</span>
          <h2 id="officer-action-dialog-title">{copy.title}</h2>
          <p>{copy.description}</p>
        </div>
        <div className="officer-modal-body">
          <section className="officer-modal-consequence">
            <strong>결정 후 상태 변화</strong>
            <p>{consequence}</p>
          </section>
          <strong>{copy.reasonTitle}</strong>
          <ul>
            {reviewReasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
          <label className="officer-modal-notes">
            <strong>결정 사유{requiresNotes ? ' (필수)' : ' (선택)'}</strong>
            <textarea
              placeholder={copy.notesPlaceholder}
              rows={3}
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
            />
            <small>입력한 사유는 감사 기록에 그대로 남습니다.</small>
          </label>
          <section className="officer-modal-preview">
            <strong>고객 안내 문구 미리보기</strong>
            <p>{copy.customerMessage}</p>
          </section>
        </div>
        <div className="officer-modal-actions">
          <button className="secondary-button" type="button" onClick={onClose}>
            취소
          </button>
          <button
            className={dialog === 'reject' ? 'secondary-button secondary-button--danger' : 'primary-button'}
            disabled={requiresNotes && trimmedNotes === ''}
            type="button"
            onClick={() => onConfirm(trimmedNotes)}
          >
            {copy.confirmLabel}
          </button>
        </div>
      </section>
    </div>
  );
}

function actionDialogCopy(dialog: OfficerDecisionAction) {
  switch (dialog) {
    case 'approve':
      return {
        title: '승인 처리',
        description: '이 업무를 승인하시겠습니까? 결정 사유는 감사 기록에 남습니다.',
        reasonTitle: '승인 전 확인 항목',
        customerMessage: '담당자 확인이 완료되었습니다. 다음 단계가 자동으로 반영됩니다.',
        notesPlaceholder: '미입력 시 "담당자가 심사 패킷을 확인하고 승인했습니다."로 기록됩니다.',
        confirmLabel: '승인 확정',
      };
    case 'supplement':
      return {
        title: '보완 요청',
        description: '고객에게 요청할 보완 내용을 입력해 주세요. 서류가 다시 제출되면 재심사가 진행됩니다.',
        reasonTitle: '검토 중 확인된 항목',
        customerMessage: '제출 서류 확인을 위해 추가 자료가 필요합니다. 안내된 항목을 확인해 주세요.',
        notesPlaceholder: '예: 거주 증빙 원본을 다시 제출해 주세요.',
        confirmLabel: '보완 요청 발송',
      };
    case 'reject':
      return {
        title: '거절 처리',
        description: '거절 사유를 입력해 주세요. 업무가 종료되고 고객에게 안내됩니다.',
        reasonTitle: '검토 중 확인된 항목',
        customerMessage: '요청하신 업무를 처리할 수 없습니다. 상세 사유는 담당자 안내를 확인해 주세요.',
        notesPlaceholder: '거절 사유를 입력해 주세요.',
        confirmLabel: '거절 확정',
      };
    default:
      return assertNever(dialog);
  }
}

function consequenceForTitle(title: string, dialog: OfficerDecisionAction) {
  if (dialog === 'supplement') {
    return '고객에게 보완 요청이 전달되고, 서류가 다시 제출되면 재심사가 진행됩니다.';
  }
  if (dialog === 'reject') {
    return '업무가 종료되고 고객에게 처리 불가 안내가 전달됩니다.';
  }

  if (title.includes('송금')) return '보류 중인 송금 요청이 처리 가능 상태로 전환됩니다.';
  if (title.includes('일반계좌')) return '기존 제한계좌가 일반계좌 전환 완료 상태로 반영됩니다.';
  return '제한계좌 발급 단계가 진행되고 고객 화면에 다음 단계가 표시됩니다.';
}

function assertNever(value: never): never {
  throw new Error(`Unhandled officer action dialog: ${value}`);
}
