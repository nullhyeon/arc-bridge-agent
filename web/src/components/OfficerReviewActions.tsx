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
  const consequence = consequenceForTitle(title, dialog);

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
          {dialog !== 'approve' && <SupplementChoices dialog={dialog} />}
          <section className="officer-modal-preview">
            <strong>고객 안내 문구 미리보기</strong>
            <p>{copy.customerMessage}</p>
          </section>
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
        customerMessage: '담당자 확인이 완료되었습니다. 다음 단계가 자동으로 반영됩니다.',
        note: '',
      };
    case 'supplement':
      return {
        title: '보완 요청',
        description: '고객에게 요청할 보완 항목을 확인합니다.',
        reasonTitle: '보완 요청 후보',
        customerMessage: '제출 서류 확인을 위해 추가 자료가 필요합니다. 안내된 항목을 확인해 주세요.',
        note: '보완 요청 발송은 별도 담당자 업무 처리 단계에서 진행됩니다.',
      };
    case 'reject':
      return {
        title: '거절 처리',
        description: '거절 전 주요 사유를 다시 확인합니다.',
        reasonTitle: '거절 검토 후보',
        customerMessage: '요청하신 업무를 처리할 수 없습니다. 상세 사유는 담당자 안내를 확인해 주세요.',
        note: '거절 확정은 별도 담당자 업무 처리 단계에서 진행됩니다.',
      };
    default:
      return assertNever(dialog);
  }
}

function SupplementChoices({ dialog }: { dialog: Exclude<OfficerActionDialog, 'approve'> }) {
  const choices = dialog === 'supplement'
    ? ['거주증빙 원본 재제출', '임대인 계좌 명의 확인 문서 제출', '수취인 정보 확인']
    : ['필수 증빙 부족', '수취인 확인 불가', '전환 조건 미충족'];

  return (
    <fieldset className="officer-modal-checklist">
      <legend>{dialog === 'supplement' ? '고객에게 요청할 항목' : '거절 사유 후보'}</legend>
      {choices.map((choice) => (
        <label key={choice}>
          <input type="checkbox" />
          <span>{choice}</span>
        </label>
      ))}
    </fieldset>
  );
}

function consequenceForTitle(title: string, dialog: OfficerActionDialog) {
  if (dialog !== 'approve') {
    return dialog === 'supplement' ? '고객에게 보완 요청 안내가 전달되고 업무는 보류 상태로 유지됩니다.' : '업무가 종료되고 고객에게 처리 불가 안내가 전달됩니다.';
  }

  if (title.includes('송금')) return '보류 중인 송금 요청이 처리 가능 상태로 전환됩니다.';
  if (title.includes('일반계좌')) return '기존 제한계좌가 일반계좌 전환 완료 상태로 반영됩니다.';
  return '제한계좌 발급 단계가 진행되고 고객 화면에 다음 단계가 표시됩니다.';
}

function useOfficerActionDialog() {
  const state = useState<OfficerActionDialog | null>(null);
  return state;
}

function assertNever(value: never): never {
  throw new Error(`Unhandled officer action dialog: ${value}`);
}
