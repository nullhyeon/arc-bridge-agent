import { useMemo, useState } from 'react';
import { ArcBridgeApi, type DocumentUploadInput } from '../api/client';
import type {
  ApplicantSummary,
  AuditEventResponse,
  BankingAccountResponse,
  BankingTransactionResponse,
  CaseDetailResponse,
  GateResponse,
  PlaybookId,
  WorkflowRunResponse,
} from '../api/types';
import { stageFromSnapshot, type JourneyStage } from '../domain/journey';
import { playbooks } from '../domain/playbooks';
import { bankingPresets } from '../domain/presets';
import { buildTimeline, type TimelineItem } from '../domain/timeline';

type DemoApi = Pick<
  ArcBridgeApi,
  | 'createCase'
  | 'uploadDocumentBatch'
  | 'runCase'
  | 'getCase'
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

export function useDemoWorkspace(api: DemoApi = new ArcBridgeApi()) {
  const [playbookId, setPlaybookId] = useState<PlaybookId>('student');
  const [caseDetail, setCaseDetail] = useState<CaseDetailResponse>();
  const [currentGate, setCurrentGate] = useState<GateResponse>();
  const [account, setAccount] = useState<BankingAccountResponse>();
  const [transactions, setTransactions] = useState<BankingTransactionResponse[]>([]);
  const [gates, setGates] = useState<GateResponse[]>([]);
  const [auditEvents, setAuditEvents] = useState<AuditEventResponse[]>([]);
  const [isBusy, setIsBusy] = useState(false);
  const [progressLabel, setProgressLabel] = useState('Ready');

  const applicant = playbooks[playbookId].defaultApplicant;
  const accountStatus: 'none' | 'limited' | 'standard' = caseDetail?.onboarding_status === 'COMPLETED'
    ? 'standard'
    : account
      ? 'limited'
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

  async function createCase(nextApplicant: ApplicantSummary = applicant) {
    setIsBusy(true);
    setProgressLabel('Creating case');
    try {
      const summary = await api.createCase({ playbook_id: playbookId, applicant: nextApplicant });
      await refreshCase(summary.case_id);
    } finally {
      setIsBusy(false);
      setProgressLabel('Ready');
    }
  }

  async function uploadInitialDocuments(inputs: DocumentUploadInput[]) {
    if (!caseDetail) return;
    setIsBusy(true);
    setProgressLabel('Parsing documents');
    try {
      await api.uploadDocumentBatch(caseDetail.case_id, inputs);
      setProgressLabel('Running agent');
      const run = await api.runCase(caseDetail.case_id);
      await refreshCase(caseDetail.case_id);
      handleRun(run);
    } finally {
      setIsBusy(false);
      setProgressLabel('Ready');
    }
  }

  async function uploadArcDocument(input: DocumentUploadInput) {
    if (!caseDetail) return;
    setIsBusy(true);
    setProgressLabel('ARC 파싱 중');
    try {
      await api.uploadDocumentBatch(caseDetail.case_id, [input]);
      setProgressLabel('전환 심사 Agent 실행 중');
      const run = await api.runCase(caseDetail.case_id);
      await refreshCase(caseDetail.case_id);
      handleRun(run);
    } finally {
      setIsBusy(false);
      setProgressLabel('Ready');
    }
  }

  async function refreshCase(caseId = caseDetail?.case_id) {
    if (!caseId) return;
    const [detail, nextGates, events] = await Promise.all([
      api.getCase(caseId),
      api.listGates(caseId),
      api.listAuditEvents(caseId),
    ]);
    setCaseDetail(detail);
    setGates(nextGates);
    setAuditEvents(events);
    setCurrentGate(nextGates.find((gate) => gate.status.toLowerCase() === 'pending'));
  }

  async function refreshBanking(accountId = account?.account_id) {
    if (!accountId) return;
    const [nextAccount, nextTransactions] = await Promise.all([
      api.getAccount(accountId),
      api.listTransactions(accountId),
    ]);
    setAccount(nextAccount);
    setTransactions(nextTransactions);
  }

  async function runLivingExpenseDeposit() {
    if (!account) return;
    setIsBusy(true);
    setProgressLabel('입금 처리 중');
    try {
      await api.createDeposit(account.account_id, bankingPresets.livingExpenseDeposit);
      await refreshBanking(account.account_id);
    } finally {
      setIsBusy(false);
      setProgressLabel('Ready');
    }
  }

  async function runNormalTuitionTransfer() {
    if (!account) return;
    setIsBusy(true);
    setProgressLabel('송금 사전심사 중');
    try {
      await api.createTransfer(account.account_id, bankingPresets.normalTuitionTransfer);
      await refreshBanking(account.account_id);
    } finally {
      setIsBusy(false);
      setProgressLabel('Ready');
    }
  }

  async function runRiskyHousingTransfer() {
    if (!account) return;
    setIsBusy(true);
    setProgressLabel('위험 송금 사전심사 중');
    try {
      const transfer = await api.createTransfer(account.account_id, bankingPresets.riskyHousingTransfer);
      const gate = transfer.agent_result_json.gate;
      if (isGateResponse(gate)) {
        setCurrentGate(gate);
      }
      await refreshBanking(account.account_id);
    } finally {
      setIsBusy(false);
      setProgressLabel('Ready');
    }
  }

  function handleRun(run: WorkflowRunResponse) {
    if (run.gate) {
      setCurrentGate(run.gate);
    }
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
    setTransactions,
    gates,
    auditEvents,
    timeline,
    isBusy,
    progressLabel,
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
    api,
  };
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
