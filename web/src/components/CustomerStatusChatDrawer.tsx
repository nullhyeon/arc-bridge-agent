import { MessageCircle, SendHorizontal, X } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import type { FormEvent } from 'react';
import type { ArcBridgeApi } from '../api/client';
import type { CustomerChatResponse } from '../api/types';
import type { JourneyStage } from '../domain/journey';

type CustomerChatApi = Pick<ArcBridgeApi, 'createCustomerChatMessage' | 'listCustomerChatMessages'>;

const stagePrompts: Record<JourneyStage, readonly string[]> = {
  case_setup: ['어떤 정보가 필요한가요?'],
  document_upload: ['어떤 서류를 올려야 하나요?', '문서 업로드 후 무엇이 진행되나요?'],
  onboarding_review: ['왜 심사 대기인가요?', '제가 준비할 수 있는 서류가 있나요?'],
  limited_account: ['제한계좌는 어떤 상태인가요?'],
  banking: ['송금 전에 어떤 점을 확인하나요?'],
  transfer_review: ['왜 송금이 보류되었나요?', '보증금 송금에 필요한 서류가 있나요?'],
  arc_upload: ['ARC 등록 후 무엇이 바뀌나요?'],
  conversion_review: ['일반계좌 전환은 왜 검토 중인가요?'],
  completed: ['현재 처리가 완료된 건가요?'],
};

export function CustomerStatusChatDrawer({
  api,
  caseId,
  activeStage,
}: {
  api: CustomerChatApi;
  caseId?: string;
  activeStage: JourneyStage;
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<CustomerChatResponse[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const prompts = useMemo(() => stagePrompts[activeStage], [activeStage]);

  useEffect(() => {
    if (!isOpen || !caseId) return;
    let isCurrent = true;
    void api.listCustomerChatMessages(caseId)
      .then((history) => {
        if (isCurrent) {
          setMessages(history.messages);
        }
      })
      .catch((error: unknown) => {
        if (isCurrent) {
          setErrorMessage(error instanceof Error ? error.message : '대화 내역을 불러오지 못했습니다.');
        }
      });
    return () => {
      isCurrent = false;
    };
  }, [api, caseId, isOpen]);

  if (!caseId) return null;

  async function sendQuestion(question: string) {
    const trimmed = question.trim();
    if (!trimmed || !caseId) return;
    setIsSending(true);
    setErrorMessage('');
    try {
      const response = await api.createCustomerChatMessage(caseId, trimmed);
      setMessages((currentMessages) => [...currentMessages, response]);
      setInputValue('');
    } catch (error: unknown) {
      setErrorMessage(error instanceof Error ? error.message : '답변을 생성하지 못했습니다.');
    } finally {
      setIsSending(false);
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void sendQuestion(inputValue);
  }

  return (
    <div className="customer-chat">
      <button
        className="customer-chat__launcher"
        type="button"
        onClick={() => setIsOpen(true)}
        aria-label="궁금한 점"
      >
        <MessageCircle size={18} aria-hidden="true" />
        궁금한 점
      </button>
      {isOpen ? (
        <section className="customer-chat__drawer" aria-label="고객 상태 챗봇">
          <header>
            <div>
              <span>현재 상태 기준</span>
              <h2>궁금한 점</h2>
            </div>
            <button type="button" onClick={() => setIsOpen(false)} aria-label="닫기">
              <X size={18} aria-hidden="true" />
            </button>
          </header>
          <div className="customer-chat__prompts" aria-label="추천 질문">
            {prompts.map((prompt) => (
              <button
                type="button"
                key={prompt}
                onClick={() => void sendQuestion(prompt)}
                disabled={isSending}
              >
                {prompt}
              </button>
            ))}
          </div>
          <div className="customer-chat__messages" aria-live="polite">
            {messages.length === 0 ? (
              <p>현재 진행 상태에 대해 물어보세요.</p>
            ) : null}
            {messages.map((message) => (
              <article key={message.message_id}>
                <strong>{message.question}</strong>
                <p>{message.answer}</p>
                {message.suggested_actions.length > 0 ? (
                  <ul>
                    {message.suggested_actions.map((action) => (
                      <li key={action}>{action}</li>
                    ))}
                  </ul>
                ) : null}
              </article>
            ))}
          </div>
          {errorMessage ? <p className="customer-chat__error">{errorMessage}</p> : null}
          <form onSubmit={handleSubmit}>
            <label htmlFor="customer-chat-input">질문 입력</label>
            <div>
              <input
                id="customer-chat-input"
                value={inputValue}
                onChange={(event) => setInputValue(event.target.value)}
                placeholder="현재 상태가 궁금해요"
              />
              <button type="submit" disabled={isSending || !inputValue.trim()}>
                <SendHorizontal size={16} aria-hidden="true" />
                보내기
              </button>
            </div>
          </form>
        </section>
      ) : null}
    </div>
  );
}
