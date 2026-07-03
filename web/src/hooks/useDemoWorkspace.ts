import { useMemo, useRef, useState } from 'react';
import { ApiError, ArcBridgeApi, type DocumentUploadInput } from '../api/client';
import type {
  ApplicantSummary,
  AuditEventResponse,
  BankingAccountResponse,
  BankingTransactionResponse,
  CaseDetailResponse,
  GateResponse,
  PlaybookId,
  UploadedDocumentResponse,
  WorkflowRunResponse,
} from '../api/types';
import { stageFromSnapshot, type JourneyStage } from '../domain/journey';
import { playbooks } from '../domain/playbooks';
import { bankingPresets } from '../domain/presets';
import { buildTimeline, type TimelineItem } from '../domain/timeline';
import { buildTransferRequest, type BankingTransferInput } from '../domain/transfers';
import { persistActiveCaseId } from './demoWorkspaceStorage';

type DemoApi = Pick<
  ArcBridgeApi,
  | 'createCase'
  | 'uploadDocumentBatch'
  | 'documentDownloadUrl'
  | 'runCase'
  | 'getCase'
  | 'listDocuments'
  | 'listGates'
  | 'listAuditEvents'
  | 'createLimitedAccount'
  | 'submitGateDecision'
  | 'getAccount'
  | 'createDeposit'
  | 'createTransfer'
  | 'listTransactions'
>;

export type ViewMode = 'customer' | 'officer';

export interface DemoProgressDurations {
  parseMs: number;
  agentMs: number;
}

const DEFAULT_PROGRESS_DURATIONS: DemoProgressDurations = {
  parseMs: 10_000,
  agentMs: 5_000,
};

export function useDemoWorkspace(
  api: DemoApi = new ArcBridgeApi(),
  progressDurations: DemoProgressDurations = DEFAULT_PROGRESS_DURATIONS,
) {
  const [playbookId, setPlaybookId] = useState<PlaybookId>('student');
  const [caseDetail, setCaseDetail] = useState<CaseDetailResponse>();
  const [currentGate, setCurrentGate] = useState<GateResponse>();
  const [account, setAccount] = useState<BankingAccountResponse>();
  const [transactions, setTransactions] = useState<BankingTransactionResponse[]>([]);
  const [documents, setDocuments] = useState<UploadedDocumentResponse[]>([]);
  const [gates, setGates] = useState<GateResponse[]>([]);
  const [auditEvents, setAuditEvents] = useState<AuditEventResponse[]>([]);
  const [isBusy, setIsBusy] = useState(false);
  const [progressLabel, setProgressLabel] = useState('Ready');
  const [errorMessage, setErrorMessage] = useState<string>();
  const caseRefreshSeq = useRef(0);
  const bankingRefreshSeq = useRef(0);

  const applicant = playbooks[playbookId].defaultApplicant;
  // The account tier comes from the banking record itself - conversion
  // upgrades account_type server-side - instead of being inferred from the
  // onboarding status.
  const accountStatus: 'none' | 'limited' | 'standard' = account
    ? account.account_type.toLowerCase() === 'standard'
      ? 'standard'
      : 'limited'
    : 'none';
  const activeStage: JourneyStage = stageFromSnapshot({
    caseId: caseDetail?.case_id,
    gateType: currentGate?.gate_type,
    accountStatus,
    nextNode: caseDetail?.next_node,
    onboardingStatus: caseDetail?.onboarding_status,
  });
  const viewMode: ViewMode = currentGate ? 'officer' : 'customer';
  const timeline: TimelineItem[] = useMemo(
    () => buildTimeline({ auditEvents, gates, transactions }),
    [auditEvents, gates, transactions],
  );

  // Runs a workspace action with busy/progress state and surfaces failures
  // through errorMessage instead of an unhandled rejection.
  async function runAction<T>(label: string, action: () => Promise<T>): Promise<T | undefined> {
    setIsBusy(true);
    setProgressLabel(label);
    setErrorMessage(undefined);
    try {
      return await action();
    } catch (error) {
      setErrorMessage(actionErrorText(error));
      return undefined;
    } finally {
      setIsBusy(false);
      setProgressLabel('Ready');
    }
  }

  function clearError() {
    setErrorMessage(undefined);
  }

  async function createCase(nextApplicant: ApplicantSummary = applicant) {
    return runAction('Creating case', async () => {
      const summary = await api.createCase({ playbook_id: playbookId, applicant: nextApplicant });
      persistActiveCaseId(summary.case_id);
      await refreshCase(summary.case_id);
      return summary;
    });
  }

  async function uploadInitialDocuments(inputs: DocumentUploadInput[]) {
    if (!caseDetail) return;
    await runAction('Parsing documents', async () => {
      const upload = await waitAtLeast(
        api.uploadDocumentBatch(caseDetail.case_id, inputs),
        progressDurations.parseMs,
      );
      setDocuments(upload.documents);
      setProgressLabel('Running agent');
      const run = await waitAtLeast(api.runCase(caseDetail.case_id), progressDurations.agentMs);
      await refreshCase(caseDetail.case_id);
      handleRun(run);
    });
  }

  async function uploadArcDocument(input: DocumentUploadInput) {
    if (!caseDetail) return;
    await runAction('ARC 파싱 중', async () => {
      const upload = await api.uploadDocumentBatch(caseDetail.case_id, [input]);
      setDocuments((currentDocuments) => mergeDocuments(currentDocuments, upload.documents));
      setProgressLabel('전환 심사 Agent 실행 중');
      const run = await api.runCase(caseDetail.case_id);
      await refreshCase(caseDetail.case_id);
      handleRun(run);
    });
  }

  async function refreshCase(caseId = caseDetail?.case_id) {
    if (!caseId) return;
    const seq = ++caseRefreshSeq.current;
    const [detail, nextGates, events, nextDocuments] = await Promise.all([
      api.getCase(caseId),
      api.listGates(caseId),
      api.listAuditEvents(caseId),
      api.listDocuments(caseId),
    ]);
    // A newer refresh started while this one was in flight; drop the stale
    // response so it cannot overwrite fresher state.
    if (seq !== caseRefreshSeq.current) return;
    persistActiveCaseId(detail.case_id);
    setCaseDetail(detail);
    setGates(nextGates);
    setAuditEvents(events);
    setDocuments(nextDocuments);
    setCurrentGate(nextGates.find((gate) => gate.status.toLowerCase() === 'pending'));
    await refreshAccountFromCaseState(detail);
  }

  async function refreshBanking(accountId = account?.account_id) {
    if (!accountId) return;
    const seq = ++bankingRefreshSeq.current;
    const [nextAccount, nextTransactions] = await Promise.all([
      api.getAccount(accountId),
      api.listTransactions(accountId),
    ]);
    if (seq !== bankingRefreshSeq.current) return;
    setAccount(nextAccount);
    setTransactions(nextTransactions);
  }

  async function runLivingExpenseDeposit() {
    if (!account) return;
    await runAction('입금 처리 중', async () => {
      await api.createDeposit(account.account_id, bankingPresets.livingExpenseDeposit);
      await refreshBanking(account.account_id);
    });
  }

  async function runNormalTuitionTransfer() {
    if (!account) return;
    await runAction('송금 사전심사 중', async () => {
      await api.createTransfer(account.account_id, bankingPresets.normalTuitionTransfer);
      await refreshBanking(account.account_id);
    });
  }

  async function runRiskyHousingTransfer() {
    if (!account) return;
    await runAction('위험 송금 사전심사 중', async () => {
      const transfer = await api.createTransfer(account.account_id, bankingPresets.riskyHousingTransfer);
      const gate = transfer.agent_result_json.gate;
      if (isGateResponse(gate)) {
        setCurrentGate(gate);
      }
      await refreshBanking(account.account_id);
    });
  }

  async function runTransferFromForm(input: BankingTransferInput) {
    if (!account) return undefined;
    return runAction('송금 처리 중', async () => {
      const transfer = await api.createTransfer(account.account_id, buildTransferRequest(input));
      await refreshBanking(account.account_id);
      return transfer;
    });
  }

  function openTransferReview(gate: GateResponse) {
    setCurrentGate(gate);
  }

  function handleRun(run: WorkflowRunResponse) {
    if (run.gate) {
      setCurrentGate(run.gate);
    }
  }

  async function refreshAccountFromCaseState(detail: CaseDetailResponse) {
    const accountId = accountIdFromCaseState(detail.state);
    if (!accountId) return;
    // Route through refreshBanking so this fetch participates in the same
    // sequence guard and cannot overwrite a fresher banking response.
    await refreshBanking(accountId);
  }

  return {
    playbookId,
    setPlaybookId,
    applicant,
    caseDetail,
    currentGate,
    account,
    setAccount,
    transactions,
    documents,
    setTransactions,
    gates,
    auditEvents,
    timeline,
    isBusy,
    progressLabel,
    errorMessage,
    clearError,
    activeStage,
    viewMode,
    accountStatus,
    createCase,
    uploadInitialDocuments,
    uploadArcDocument,
    refreshCase,
    refreshBanking,
    runLivingExpenseDeposit,
    runNormalTuitionTransfer,
    runRiskyHousingTransfer,
    runTransferFromForm,
    openTransferReview,
    api,
  };
}

function accountIdFromCaseState(state: Record<string, unknown>) {
  const limitedAccount = state.limited_account;
  if (!isRecord(limitedAccount)) return undefined;
  return typeof limitedAccount.account_id === 'string' ? limitedAccount.account_id : undefined;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function mergeDocuments(
  currentDocuments: readonly UploadedDocumentResponse[],
  incomingDocuments: readonly UploadedDocumentResponse[],
): UploadedDocumentResponse[] {
  const incomingIds = new Set(incomingDocuments.map((document) => document.document_id));
  return [
    ...currentDocuments.filter((document) => !incomingIds.has(document.document_id)),
    ...incomingDocuments,
  ];
}

function actionErrorText(error: unknown): string {
  if (error instanceof ApiError) {
    return `요청이 실패했습니다 (HTTP ${error.status})`;
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return '요청 처리 중 문제가 발생했습니다.';
}

function isGateResponse(value: unknown): value is GateResponse {
  return (
    typeof value === 'object' &&
    value !== null &&
    'gate_id' in value &&
    'gate_type' in value &&
    'status' in value
  );
}

async function waitAtLeast<T>(promise: Promise<T>, durationMs: number): Promise<T> {
  if (durationMs <= 0) {
    return promise;
  }

  const [result] = await Promise.all([promise, delay(durationMs)]);
  return result;
}

function delay(durationMs: number) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, durationMs);
  });
}
