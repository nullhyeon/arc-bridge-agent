import { CheckCircle2, MessageSquareText, XCircle } from 'lucide-react';
import { useState } from 'react';

type OfficerActionDialog = 'approve' | 'reject' | 'supplement';

export function OfficerReviewActions({
  isBusy,
  onApprove,
  reviewReasons,
  title,
}: {
  isBusy: boolean;
  onApprove: () => void;
  reviewReasons: readonly string[];
  title: string;
}) {
  const [dialog, setDialog] = useOfficerActionDialog();

  return (
    <>
      <div className="officer-action-bar" aria-label="담당자 결정">
        <button className="primary-button" disabled={isBusy} type="button" onClick={() => setDialog('approve')}>
          <CheckCircle2 size={19} aria-hidden="true" />
          승인
        </button>
        <button className="secondary-button" disabled={isBusy} type="button" onClick={() => setDialog('supplement')}>
          <MessageSquareText size={18} aria-hidden="true" />
          보완 요청
        </button>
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
          onApprove={onApprove}
          onClose={() => setDialog(null)}
          reviewReasons={reviewReasons}
          title={title}
        />
      )}
    </>
  );
}

function ActionDialog({
  dialog,
  onApprove,
  onClose,
  reviewReasons,
  title,
}: {
  dialog: OfficerActionDialog;
  onApprove: () => void;
  onClose: () => void;
  reviewReasons: readonly string[];
  title: string;
}) {
  const copy = actionDialogCopy(dialog);

  function confirmApprove() {
    onApprove();
    onClose();
  }

  return (
    <div className="officer-modal-backdrop" role="presentation">
      <section aria-labelledby="officer-action-dialog-title" className="officer-modal" role="dialog" aria-modal="true">
        <div className="officer-modal-header">
          <span>{title}</span>
          <h2 id="officer-action-dialog-title">{copy.title}</h2>
          <p>{copy.description}</p>
        </div>
        <div className="officer-modal-body">
          <strong>{copy.reasonTitle}</strong>
          <ul>
            {reviewReasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
          {dialog !== 'approve' && <p className="officer-modal-note">{copy.note}</p>}
        </div>
        <div className="officer-modal-actions">
          <button className="secondary-button" type="button" onClick={onClose}>
            취소
          </button>
          {dialog === 'approve' ? (
            <button className="primary-button" type="button" onClick={confirmApprove}>
              승인 확정
            </button>
          ) : (
            <button className="secondary-button" type="button" onClick={onClose}>
              확인
            </button>
          )}
        </div>
      </section>
    </div>
  );
}

function actionDialogCopy(dialog: OfficerActionDialog) {
  switch (dialog) {
    case 'approve':
      return {
        title: '승인 처리',
        description: '이 업무를 승인하시겠습니까? 확인되지 않은 항목은 담당자 판단 근거로 기록됩니다.',
        reasonTitle: '승인 전 확인 항목',
        note: '',
      };
    case 'supplement':
      return {
        title: '보완 요청',
        description: '고객에게 요청할 보완 항목을 확인합니다.',
        reasonTitle: '보완 요청 후보',
        note: '보완 요청 발송은 별도 담당자 업무 처리 단계에서 진행됩니다.',
      };
    case 'reject':
      return {
        title: '거절 처리',
        description: '거절 전 주요 사유를 다시 확인합니다.',
        reasonTitle: '거절 검토 후보',
        note: '거절 확정은 별도 담당자 업무 처리 단계에서 진행됩니다.',
      };
    default:
      return assertNever(dialog);
  }
}

function useOfficerActionDialog() {
  const state = useState<OfficerActionDialog | null>(null);
  return state;
}

function assertNever(value: never): never {
  throw new Error(`Unhandled officer action dialog: ${value}`);
}
