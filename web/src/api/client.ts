import type {
  ApplicantSummary,
  AuditEventResponse,
  BankingAccountResponse,
  BankingTransactionResponse,
  BatchUploadResponse,
  CaseDetailResponse,
  CaseSummaryResponse,
  CustomerChatHistoryResponse,
  CustomerChatResponse,
  DocumentType,
  GateResponse,
  OfficerTasksResponse,
  OfficerTaskStatus,
  PlaybookId,
  UploadedDocumentResponse,
  WorkflowRunResponse,
} from './types';

type FetchLike = typeof fetch;

export interface CreateCaseRequest {
  playbook_id: PlaybookId;
  applicant: ApplicantSummary;
}

export interface DocumentUploadInput {
  documentType: DocumentType;
  file: File;
}

export interface DepositRequest {
  amount: number;
  currency: string;
  purpose_id?: string | null;
  payer_name?: string | null;
  expected_payer_name?: string | null;
}

export interface TransferRequest {
  amount: number;
  currency: string;
  purpose_id: string;
  payee_name: string;
  expected_payee_name?: string | null;
  evidence_document_types: DocumentType[];
}

export class ApiError extends Error {
  readonly status: number;
  readonly payload: unknown;

  constructor(
    message: string,
    status: number,
    payload: unknown,
  ) {
    super(message);
    this.status = status;
    this.payload = payload;
  }
}

export class ArcBridgeApi {
  private readonly baseUrl: string;
  private readonly fetchImpl: FetchLike;

  constructor(
    baseUrl = import.meta.env.VITE_API_BASE_URL || '/api',
    fetchImpl: FetchLike = globalThis.fetch.bind(globalThis),
  ) {
    this.baseUrl = baseUrl;
    this.fetchImpl = fetchImpl;
  }

  createCase(request: CreateCaseRequest): Promise<CaseSummaryResponse> {
    return this.postJson('/cases', request);
  }

  getCase(caseId: string): Promise<CaseDetailResponse> {
    return this.getJson(`/cases/${caseId}`);
  }

  runCase(caseId: string): Promise<WorkflowRunResponse> {
    return this.postJson(`/cases/${caseId}/run`, {});
  }

  listGates(caseId: string): Promise<GateResponse[]> {
    return this.getJson(`/cases/${caseId}/gates`);
  }

  listOfficerTasks(status: OfficerTaskStatus = 'pending'): Promise<OfficerTasksResponse> {
    return this.getJson(`/officer/tasks?status=${status}`);
  }

  submitGateDecision(
    caseId: string,
    gateId: string,
    payload: Record<string, unknown>,
    mode: 'auto' | 'interactive' = 'auto',
  ): Promise<WorkflowRunResponse> {
    return this.postJson(`/cases/${caseId}/gates/${gateId}/decisions?mode=${mode}`, payload);
  }

  listAuditEvents(caseId: string): Promise<AuditEventResponse[]> {
    return this.getJson(`/cases/${caseId}/audit-events`);
  }

  uploadDocumentBatch(caseId: string, inputs: DocumentUploadInput[]): Promise<BatchUploadResponse> {
    const formData = new FormData();
    for (const input of inputs) {
      formData.append('document_types', input.documentType);
      formData.append('files', input.file);
    }
    return this.request(`/cases/${caseId}/document-files/batch`, {
      method: 'POST',
      body: formData,
    });
  }

  listDocuments(caseId: string): Promise<UploadedDocumentResponse[]> {
    return this.getJson(`/cases/${caseId}/documents`);
  }

  documentDownloadUrl(caseId: string, documentId: string): string {
    return `${this.baseUrl}/cases/${encodeURIComponent(caseId)}/documents/${encodeURIComponent(documentId)}/download`;
  }

  eventStreamUrl(path: `/events/${string}`): string {
    return `${this.baseUrl}${path}`;
  }

  createCustomerChatMessage(caseId: string, message: string): Promise<CustomerChatResponse> {
    return this.postJson(`/chat/customer/${caseId}/messages`, { message });
  }

  listCustomerChatMessages(caseId: string): Promise<CustomerChatHistoryResponse> {
    return this.getJson(`/chat/customer/${caseId}/messages`);
  }

  createLimitedAccount(caseId: string): Promise<BankingAccountResponse> {
    return this.postJson(`/banking/cases/${caseId}/limited-account`, {});
  }

  getAccount(accountId: string): Promise<BankingAccountResponse> {
    return this.getJson(`/banking/accounts/${accountId}`);
  }

  createDeposit(accountId: string, request: DepositRequest): Promise<BankingTransactionResponse> {
    return this.postJson(`/banking/accounts/${accountId}/deposits`, request);
  }

  createTransfer(accountId: string, request: TransferRequest): Promise<BankingTransactionResponse> {
    return this.postJson(`/banking/accounts/${accountId}/transfers`, request);
  }

  listTransactions(accountId: string): Promise<BankingTransactionResponse[]> {
    return this.getJson(`/banking/accounts/${accountId}/transactions`);
  }

  private getJson<T>(path: string): Promise<T> {
    return this.request(path, { method: 'GET' });
  }

  private postJson<T>(path: string, body: unknown): Promise<T> {
    return this.request(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  }

  private async request<T>(path: string, init: RequestInit): Promise<T> {
    const response = await this.fetchImpl(`${this.baseUrl}${path}`, init);
    const payload = await response.json().catch(() => null);
    if (!response.ok) {
      throw new ApiError(`API request failed: ${path}`, response.status, payload);
    }
    return payload as T;
  }
}
