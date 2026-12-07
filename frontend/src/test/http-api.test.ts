import { afterEach, describe, expect, it, vi } from 'vitest';
import { emptyDocument } from '@/features/workspace/model';
import { HttpWorkspaceApi } from '@/features/workspace/http-api';

type Call = { url: string; init?: RequestInit };

function response(body: unknown, status = 200): Response {
  return {
    status,
    ok: status >= 200 && status < 300,
    json: async () => body,
  } as Response;
}

const project = {
  id: 'p1',
  name: 'Demo',
  description: '',
  updatedAt: '2026-12-07T14:30:00Z',
  revision: 0,
  document: emptyDocument(),
};

describe('HttpWorkspaceApi', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('logs in the demo user and calls the backend on port 8091', async () => {
    const calls: Call[] = [];
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        calls.push({ url, ...(init === undefined ? {} : { init }) });
        if (url.endsWith('/auth/login')) return response({ access_token: 'test-token' });
        if (url === 'http://127.0.0.1:8091/api/v1/projects') return response([project]);
        return response({ message: 'Not found.' }, 404);
      }),
    );

    const api = new HttpWorkspaceApi();
    await expect(api.list()).resolves.toEqual([project]);

    expect(calls[0]?.url).toBe('http://127.0.0.1:8091/api/v1/auth/login');
    expect(calls[1]?.url).toBe('http://127.0.0.1:8091/api/v1/projects');
    const headers = calls[1]?.init?.headers as Record<string, string>;
    expect(headers['Authorization']).toBe('Bearer test-token');
    expect(api.transactions[0]).toMatchObject({
      method: 'GET',
      path: '/api/v1/projects',
      status: 200,
    });
  });

  it('sends the save revision and surfaces conflict messages', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith('/auth/login')) return response({ access_token: 'test-token' });
        return response({ message: 'Save conflict: a newer revision already exists.' }, 409);
      }),
    );

    const api = new HttpWorkspaceApi();
    await expect(api.save('p1', emptyDocument(), 4)).rejects.toThrow('Save conflict');
    expect(api.transactions[0]).toMatchObject({
      method: 'PUT',
      path: '/api/v1/projects/p1/document',
      status: 409,
      revision: 4,
    });
  });
});
