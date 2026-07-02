import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArcBridgeApi } from '../api/client';
import type { ApplicantSummary, PlaybookId } from '../api/types';
import { ArcConversionPanel } from '../components/ArcConversionPanel';
import { ApplicationInputPanel } from '../components/ApplicationInputPanel';
import { BankSiteShell } from '../components/BankSiteShell';
import { BankingPanel } from '../components/BankingPanel';
import { CaseSetupPanel } from '../components/CaseSetupPanel';
import { CustomerStatusChatDrawer } from '../components/CustomerStatusChatDrawer';
import { CustomerWaitingCard } from '../components/CustomerWaitingCard';
import { DocumentChecklistUpload } from '../components/DocumentChecklistUpload';
import { JourneyRail } from '../components/JourneyRail';
import { LanguageEntryPage } from '../components/LanguageEntryPage';
import { ServiceHubPage } from '../components/ServiceHubPage';
import { ToastRegion } from '../components/ToastRegion';
import { TopBar } from '../components/TopBar';
import type { CustomerLanguage } from '../domain/language';
import {
  customerLanguageFromStorage,
  customerLanguageStorageKey,
  isCustomerLanguage,
  t,
} from '../domain/language';
import { playbooks } from '../domain/playbooks';
import { activeCaseIdFromStorage, clearActiveCaseIdFromStorage } from '../hooks/demoWorkspaceStorage';
import { useDemoWorkspace } from '../hooks/useDemoWorkspace';
import { useRealtimeEvents } from '../hooks/useRealtimeEvents';
import { useToastMessages } from '../hooks/useToastMessages';

type ApplicationSetupStep = 'input' | 'review';

export function HomeRoute() {
  const navigate = useNavigate();
  const [language, setLanguage] = useState<CustomerLanguage>(() => customerLanguageFromStorage());
  const [hasStarted, setHasStarted] = useState(() => isCustomerLanguage(window.localStorage.getItem(customerLanguageStorageKey)));

  function startLanguageFlow(nextLanguage: CustomerLanguage) {
    setLanguage(nextLanguage);
    setHasStarted(true);
  }

  function startNewCustomerRuntime() {
    clearActiveCaseIdFromStorage();
    navigate('/customer');
  }

  return (
    <BankSiteShell>
      {hasStarted ? (
        <ServiceHubPage language={language} onStartRuntime={startNewCustomerRuntime} />
      ) : (
        <LanguageEntryPage initialLanguage={language} onStart={startLanguageFlow} />
      )}
    </BankSiteShell>
  );
}

export function CustomerWorkspaceRoute() {
  const navigate = useNavigate();
  const { caseId } = useParams<{ caseId?: string }>();
  const api = useMemo(() => new ArcBridgeApi(), []);
  const [language] = useState<CustomerLanguage>(() => customerLanguageFromStorage());
  const workspace = useDemoWorkspace(api);
  const [applicationDraft, setApplicationDraft] = useState<ApplicantSummary>(() => workspace.applicant);
  const [applicationSetupStep, setApplicationSetupStep] = useState<ApplicationSetupStep>('input');
  const workspaceRef = useRef(workspace);
  const { messages, showToast } = useToastMessages();
  const loadedCaseId = workspace.caseDetail?.case_id;
  const isBusy = workspace.isBusy;
  const customerEventUrl = useMemo(
    () => loadedCaseId ? api.eventStreamUrl(`/events/customer/${encodeURIComponent(loadedCaseId)}`) : undefined,
    [api, loadedCaseId],
  );

  useEffect(() => {
    workspaceRef.current = workspace;
  });

  const workspaceError = workspace.errorMessage;
  useEffect(() => {
    if (!workspaceError) return;
    showToast(`${t(language, 'toast.actionFailed')} ${workspaceError}`);
    workspaceRef.current.clearError();
  }, [language, showToast, workspaceError]);

  useEffect(() => {
    if (caseId) return;
    const activeCaseId = activeCaseIdFromStorage();
    if (activeCaseId) {
      navigate(`/customer/cases/${activeCaseId}`, { replace: true });
    }
  }, [caseId, navigate]);

  useEffect(() => {
    if (!caseId || loadedCaseId === caseId) return;
    let isCurrent = true;
    void Promise.resolve().then(async () => {
      if (!isCurrent) return;
      await workspaceRef.current.refreshCase(caseId).catch(() => undefined);
    });
    return () => {
      isCurrent = false;
    };
  }, [caseId, loadedCaseId]);

  const handleCustomerRealtimeEvent = useCallback((event: { event_type: string; case_id?: string | null }) => {
    if (!event.case_id) return;
    void workspaceRef.current.refreshCase(event.case_id);
    if (event.event_type === 'banking_updated') {
      showToast(t(language, 'toast.bankingUpdated'));
      return;
    }
    showToast(t(language, 'toast.caseUpdated'));
  }, [language, showToast]);

  useRealtimeEvents({
    enabled: Boolean(loadedCaseId),
    eventTypes: ['case_updated', 'banking_updated'],
    onEvent: handleCustomerRealtimeEvent,
    url: customerEventUrl,
  });

  function handlePlaybookChange(nextPlaybookId: PlaybookId) {
    workspace.setPlaybookId(nextPlaybookId);
    setApplicationDraft(playbooks[nextPlaybookId].defaultApplicant);
    setApplicationSetupStep('input');
  }

  function continueToApplicationReview(nextApplicant: ApplicantSummary) {
    setApplicationDraft(nextApplicant);
    setApplicationSetupStep('review');
  }

  async function createCaseAndNavigate(nextApplicant = applicationDraft) {
    const summary = await workspace.createCase(nextApplicant);
    if (summary?.case_id) {
      navigate(`/customer/cases/${summary.case_id}`, { replace: true });
    }
  }

  return (
    <BankSiteShell onHome={() => navigate('/')}>
      <section className="runtime-service-page" id="service">
        <div className="runtime-service-header">
          <p className="service-breadcrumb">{t(language, 'runtime.breadcrumb')}</p>
          <div>
            <span className="service-kicker">{t(language, 'runtime.kicker')}</span>
            <h1>{t(language, 'runtime.title')}</h1>
            <p>{t(language, 'runtime.description')}</p>
          </div>
        </div>
        <div className="app-shell">
          <TopBar
            playbookId={workspace.playbookId}
            onPlaybookChange={handlePlaybookChange}
            caseId={workspace.caseDetail?.case_id}
            accountStatus={workspace.accountStatus}
            language={language}
          />
          <JourneyRail activeStage={workspace.activeStage} language={language} />
          <div className="workspace-grid">
            <section className="main-workspace">
              {workspace.currentGate ? (
                <CustomerWaitingCard
                  gate={workspace.currentGate}
                  onRefresh={() => void workspace.refreshCase()}
                  isBusy={isBusy}
                  language={language}
                />
              ) : !workspace.caseDetail ? (
                applicationSetupStep === 'input' ? (
                  <ApplicationInputPanel
                    key={workspace.playbookId}
                    playbookId={workspace.playbookId}
                    applicant={applicationDraft}
                    onContinue={continueToApplicationReview}
                    language={language}
                  />
                ) : (
                  <CaseSetupPanel
                    playbookId={workspace.playbookId}
                    applicant={applicationDraft}
                    onCreate={createCaseAndNavigate}
                    onEdit={() => setApplicationSetupStep('input')}
                    isBusy={isBusy}
                    language={language}
                  />
                )
              ) : workspace.caseDetail.next_node === 'receive_arc_document' ? (
                <ArcConversionPanel
                  onUpload={workspace.uploadArcDocument}
                  isBusy={isBusy}
                  progressLabel={workspace.progressLabel}
                  language={language}
                />
              ) : workspace.account ? (
                <BankingPanel
                  account={workspace.account}
                  transactions={workspace.transactions}
                  onDeposit={workspace.runLivingExpenseDeposit}
                  onTransfer={workspace.runTransferFromForm}
                  onReviewRequired={workspace.openTransferReview}
                  isBusy={isBusy}
                  accountStatus={workspace.accountStatus === 'standard' ? 'standard' : 'limited'}
                  language={language}
                />
              ) : (
                <DocumentChecklistUpload
                  playbookId={workspace.playbookId}
                  onUpload={workspace.uploadInitialDocuments}
                  isBusy={isBusy}
                  progressLabel={workspace.progressLabel}
                  language={language}
                />
              )}
            </section>
          </div>
        </div>
      </section>
      <CustomerStatusChatDrawer
        api={api}
        caseId={loadedCaseId}
        activeStage={workspace.activeStage}
        language={language}
      />
      <ToastRegion messages={messages} />
    </BankSiteShell>
  );
}
