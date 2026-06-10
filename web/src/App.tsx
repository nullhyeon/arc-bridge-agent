import { useState } from 'react';
import { ArcConversionPanel } from './components/ArcConversionPanel';
import { BankSiteShell } from './components/BankSiteShell';
import { BankingPanel } from './components/BankingPanel';
import { CaseSetupPanel } from './components/CaseSetupPanel';
import { DocumentChecklistUpload } from './components/DocumentChecklistUpload';
import { JourneyRail } from './components/JourneyRail';
import { OfficerReviewPanel } from './components/OfficerReviewPanel';
import { ServiceHubPage } from './components/ServiceHubPage';
import { TopBar } from './components/TopBar';
import { useDemoWorkspace } from './hooks/useDemoWorkspace';
import './styles.css';

export default function App() {
  const workspace = useDemoWorkspace();
  const [hasEnteredRuntime, setHasEnteredRuntime] = useState(false);
  const [isApproving, setIsApproving] = useState(false);
  const isBusy = workspace.isBusy || isApproving;

  async function approveCurrentGate() {
    if (!workspace.currentGate || !workspace.caseDetail) return;
    const gate = workspace.currentGate;
    setIsApproving(true);
    try {
      if (gate.gate_type === 'onboarding_officer_decision') {
        await workspace.api.submitGateDecision(
          workspace.caseDetail.case_id,
          gate.gate_id,
          {
            decision_type: 'APPROVED_LIMITED_ACCOUNT',
            decision_reason: 'Officer confirmed the onboarding review packet.',
            reviewed_findings: [],
          },
          'interactive',
        );
        const account = await workspace.api.createLimitedAccount(workspace.caseDetail.case_id);
        workspace.setAccount(account);
        await workspace.refreshCase(workspace.caseDetail.case_id);
      } else if (gate.gate_type === 'transaction_exception_review') {
        await workspace.api.submitGateDecision(
          workspace.caseDetail.case_id,
          gate.gate_id,
          {
            decision: 'APPROVE_EXCEPTION',
            officer_notes: 'Officer approved pending transfer for web demo.',
          },
          'interactive',
        );
        if (workspace.account) {
          await workspace.refreshBanking(workspace.account.account_id);
        }
        await workspace.refreshCase(workspace.caseDetail.case_id);
      } else if (gate.gate_type === 'arc_conversion_decision') {
        await workspace.api.submitGateDecision(
          workspace.caseDetail.case_id,
          gate.gate_id,
          {
            decision: 'APPROVED_CONVERSION',
            decision_reason: 'ARC information matched onboarding history.',
          },
          'auto',
        );
        await workspace.refreshCase(workspace.caseDetail.case_id);
      }
    } finally {
      setIsApproving(false);
    }
  }

  if (!hasEnteredRuntime) {
    return (
      <BankSiteShell>
        <ServiceHubPage onStartRuntime={() => setHasEnteredRuntime(true)} />
      </BankSiteShell>
    );
  }

  return (
    <BankSiteShell onHome={() => setHasEnteredRuntime(false)}>
      <section className="runtime-service-page" id="service">
        <div className="runtime-service-header">
          <p className="service-breadcrumb">개인 &gt; My뱅킹 &gt; 외국인 금융정착</p>
          <div>
            <span className="service-kicker">Agent Runtime 내장 서비스</span>
            <h1>외국인 금융정착</h1>
            <p>고객 제출 문서와 계좌 이벤트를 기반으로 온보딩, 제한계좌, 송금 사전 확인, ARC 전환을 진행합니다.</p>
          </div>
        </div>
        <div className="app-shell">
          <TopBar
            playbookId={workspace.playbookId}
            onPlaybookChange={workspace.setPlaybookId}
            caseId={workspace.caseDetail?.case_id}
            accountStatus={workspace.accountStatus}
          />
          <JourneyRail activeStage={workspace.activeStage} />
          <div className="workspace-grid">
            <section className="main-workspace">
              {workspace.currentGate ? (
                <OfficerReviewPanel
                  gate={workspace.currentGate}
                  documents={workspace.documents}
                  documentDownloadUrl={(document) => workspace.api.documentDownloadUrl(document.case_id, document.document_id)}
                  onApprove={approveCurrentGate}
                  isBusy={isBusy}
                />
              ) : !workspace.caseDetail ? (
                <CaseSetupPanel
                  key={`${workspace.playbookId}:${workspace.applicant.full_name}:${workspace.applicant.self_declared_purpose}`}
                  playbookId={workspace.playbookId}
                  applicant={workspace.applicant}
                  onCreate={workspace.createCase}
                  isBusy={isBusy}
                />
              ) : workspace.caseDetail.next_node === 'receive_arc_document' ? (
                <ArcConversionPanel
                  onUpload={workspace.uploadArcDocument}
                  isBusy={isBusy}
                  progressLabel={workspace.progressLabel}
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
                />
              ) : (
                <DocumentChecklistUpload
                  playbookId={workspace.playbookId}
                  onUpload={workspace.uploadInitialDocuments}
                  isBusy={isBusy}
                  progressLabel={workspace.progressLabel}
                />
              )}
            </section>
          </div>
        </div>
      </section>
    </BankSiteShell>
  );
}
