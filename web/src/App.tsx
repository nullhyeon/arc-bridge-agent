import { useState } from 'react';
import { CaseSetupPanel } from './components/CaseSetupPanel';
import { DocumentChecklistUpload } from './components/DocumentChecklistUpload';
import { JourneyRail } from './components/JourneyRail';
import { OfficerReviewPanel } from './components/OfficerReviewPanel';
import { RightInspector } from './components/RightInspector';
import { StatusBadge } from './components/StatusBadge';
import { TopBar } from './components/TopBar';
import { useDemoWorkspace } from './hooks/useDemoWorkspace';
import './styles.css';

export default function App() {
  const workspace = useDemoWorkspace();
  const [selectedTimelineId, setSelectedTimelineId] = useState<string>();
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
      }
    } finally {
      setIsApproving(false);
    }
  }

  return (
    <main className="app-shell">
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
            <OfficerReviewPanel gate={workspace.currentGate} onApprove={approveCurrentGate} isBusy={isBusy} />
          ) : !workspace.caseDetail ? (
            <CaseSetupPanel
              playbookId={workspace.playbookId}
              applicant={workspace.applicant}
              onCreate={workspace.createCase}
              isBusy={isBusy}
            />
          ) : workspace.account ? (
            <section className="workspace-panel">
              <p className="eyebrow">Customer View</p>
              <h1>제한계좌 발급</h1>
              <div className="account-summary">
                <div>
                  <span>Account</span>
                  <strong>{workspace.account.account_id}</strong>
                </div>
                <div>
                  <span>Status</span>
                  <StatusBadge tone="review" label={workspace.account.status} />
                </div>
                <div>
                  <span>Daily transfer limit</span>
                  <strong>{workspace.account.daily_transfer_limit.toLocaleString()} KRW</strong>
                </div>
              </div>
            </section>
          ) : (
            <DocumentChecklistUpload
              playbookId={workspace.playbookId}
              onUpload={workspace.uploadInitialDocuments}
              isBusy={isBusy}
              progressLabel={workspace.progressLabel}
            />
          )}
        </section>
        <RightInspector
          timeline={workspace.timeline}
          selectedId={selectedTimelineId}
          onSelect={setSelectedTimelineId}
        />
      </div>
    </main>
  );
}
