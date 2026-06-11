import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ArcBridgeApi } from './client';

describe('ArcBridgeApi', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('creates cases through the api proxy', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        case_id: 'case-1',
        playbook_id: 'student',
        run_status: 'created',
        onboarding_status: 'CASE_CREATED',
      }),
    });
    const api = new ArcBridgeApi('/api', fetchMock as unknown as typeof fetch);

    await api.createCase({
      playbook_id: 'student',
      applicant: {
        full_name: 'Zhang Wei',
        birth_date: '2001-03-15',
        nationality: 'China',
        arrival_date: '2026-06-01',
        self_declared_purpose: 'study',
        requested_financial_tasks: ['limited_account', 'housing_deposit', 'tuition'],
      },
    });

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/cases',
      expect.objectContaining({ method: 'POST' }),
    );
  });

  it('uploads batch files with repeated document_types fields', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ case_id: 'case-1', documents: [] }),
    });
    const api = new ArcBridgeApi('/api', fetchMock as unknown as typeof fetch);
    const file = new File(['passport'], 'passport.pdf', { type: 'application/pdf' });

    await api.uploadDocumentBatch('case-1', [{ documentType: 'passport', file }]);

    const [, init] = fetchMock.mock.calls[0];
    expect(fetchMock.mock.calls[0][0]).toBe('/api/cases/case-1/document-files/batch');
    expect(init.method).toBe('POST');
    expect(init.body).toBeInstanceOf(FormData);
  });

  it('lists documents and builds direct document download urls', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [
        {
          case_id: 'case-1',
          document_id: 'doc-passport',
          document_type: 'passport',
          source_type: 'uploaded_file',
        },
      ],
    });
    const api = new ArcBridgeApi('/api', fetchMock as unknown as typeof fetch);

    await api.listDocuments('case-1');

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/cases/case-1/documents',
      expect.objectContaining({ method: 'GET' }),
    );
    expect(api.documentDownloadUrl('case-1', 'doc-passport')).toBe(
      '/api/cases/case-1/documents/doc-passport/download',
    );
  });

  it('submits officer decisions in interactive mode', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        case_id: 'case-1',
        run_status: 'paused',
        onboarding_status: 'SETTLEMENT_MODE_ACTIVE',
      }),
    });
    const api = new ArcBridgeApi('/api', fetchMock as unknown as typeof fetch);

    await api.submitGateDecision(
      'case-1',
      'gate-1',
      { decision: 'APPROVE_EXCEPTION' },
      'interactive',
    );

    expect(fetchMock.mock.calls[0][0]).toBe(
      '/api/cases/case-1/gates/gate-1/decisions?mode=interactive',
    );
  });

  it('lists officer tasks by status', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ tasks: [] }),
    });
    const api = new ArcBridgeApi('/api', fetchMock as unknown as typeof fetch);

    await api.listOfficerTasks('completed');

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/officer/tasks?status=completed',
      expect.objectContaining({ method: 'GET' }),
    );
  });

  it('binds the default browser fetch implementation', async () => {
    const fetchMock = vi.fn(function (this: unknown) {
      if (this !== globalThis) {
        throw new TypeError('Illegal invocation');
      }
      return Promise.resolve({
        ok: true,
        json: async () => ({
          case_id: 'case-1',
          playbook_id: 'student',
          run_status: 'created',
          onboarding_status: 'CASE_CREATED',
          state: {},
        }),
      } as Response);
    });
    vi.stubGlobal('fetch', fetchMock);

    const api = new ArcBridgeApi('/api');

    await api.getCase('case-1');

    expect(fetchMock).toHaveBeenCalledWith('/api/cases/case-1', expect.objectContaining({ method: 'GET' }));
  });
});
