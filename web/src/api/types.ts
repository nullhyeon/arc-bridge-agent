export type PlaybookId = 'student' | 'foreign_worker';

export type DocumentType =
  | 'passport'
  | 'visa'
  | 'admission_letter'
  | 'tuition_invoice'
  | 'residence_proof'
  | 'employment_contract'
  | 'workplace_confirmation'
  | 'lease_contract'
  | 'landlord_account'
  | 'arc';

export type GateType =
  | 'onboarding_officer_decision'
  | 'transaction_exception_review'
  | 'arc_conversion_decision';

export interface ApplicantSummary {
  full_name: string;
  birth_date: string;
  nationality: string;
  arrival_date: string;
  self_declared_purpose: string;
  requested_financial_tasks: string[];
}

export interface CaseSummaryResponse {
  case_id: string;
  playbook_id: string;
  run_status: string;
  onboarding_status: string;
  playbook_status?: string | null;
  current_node?: string | null;
  next_node?: string | null;
}

export interface CaseDetailResponse extends CaseSummaryResponse {
  state: Record<string, unknown>;
}

export interface UploadedDocumentResponse {
  case_id: string;
  document_id: string;
  document_type: DocumentType;
  source_type: string;
  filename?: string | null;
  file_hash?: string | null;
  parsed_document?: Record<string, unknown>;
}

export interface BatchUploadResponse {
  case_id: string;
  documents: UploadedDocumentResponse[];
}

export interface GateResponse {
  gate_id: string;
  case_id: string;
  gate_type: GateType;
  status: string;
  source_node: string;
  resume_node: string;
  source_packet_id?: string | null;
  summary: string;
  decision_payload_json?: Record<string, unknown> | null;
  created_at: string;
  resolved_at?: string | null;
}

export type OfficerTaskStatus = 'pending' | 'completed' | 'all';

export interface OfficerTaskItem {
  case_id: string;
  gate_id: string;
  gate_type: GateType;
  status: 'pending' | 'completed';
  title: string;
  customer_name: string;
  business_id: string;
  received_at: string;
  priority: string;
  summary: string;
  review_reasons: string[];
  risk_signals: string[];
}

export interface OfficerTasksResponse {
  tasks: OfficerTaskItem[];
}

export type RealtimeEventType =
  | 'connected'
  | 'heartbeat'
  | 'officer_task_created'
  | 'officer_task_resolved'
  | 'case_updated'
  | 'banking_updated';

export interface RealtimeEventPayload {
  event_id: string;
  event_type: RealtimeEventType;
  scope: 'officer' | 'customer' | string;
  case_id?: string | null;
  gate_id?: string | null;
  gate_type?: GateType | string | null;
  account_id?: string | null;
  transaction_id?: string | null;
  reason?: string | null;
  created_at: string;
}

export interface WorkflowRunResponse {
  case_id: string;
  playbook_id: string;
  run_status: string;
  onboarding_status: string;
  current_node?: string | null;
  next_node?: string | null;
  gate?: GateResponse | null;
}

export interface BankingAccountResponse {
  account_id: string;
  case_id: string;
  account_type: string;
  status: string;
  balance: number;
  currency: string;
  daily_transfer_limit: number;
  created_at: string;
  updated_at: string;
}

export interface BankingTransactionResponse {
  transaction_id: string;
  account_id: string;
  case_id: string;
  transaction_type: 'DEPOSIT' | 'TRANSFER' | string;
  purpose_id?: string | null;
  amount: number;
  currency: string;
  counterparty_name?: string | null;
  expected_counterparty_name?: string | null;
  status: 'SUCCESS' | 'PENDING_REVIEW' | 'FAILED' | string;
  agent_review_status: string;
  balance_before: number;
  balance_after: number;
  sandbox_result: string;
  sandbox_reason_codes: string[];
  event_json: Record<string, unknown>;
  agent_result_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface AuditEventResponse {
  event_id: string;
  case_id: string;
  event_type: string;
  actor_type: string;
  message: string;
  payload_json: Record<string, unknown>;
  created_at: string;
}

export interface CustomerChatStatus {
  run_status: string;
  onboarding_status: string;
  current_node?: string | null;
  next_node?: string | null;
  gate_id?: string | null;
  gate_type?: GateType | string | null;
  gate_status?: string | null;
  latest_transaction_status?: string | null;
}

export interface CustomerChatResponse {
  message_id: string;
  case_id: string;
  question: string;
  answer: string;
  current_status: CustomerChatStatus;
  sources: string[];
  suggested_actions: string[];
  prohibited_decision_claims: string[];
  created_at?: string | null;
}

export interface CustomerChatHistoryResponse {
  messages: CustomerChatResponse[];
}
