import type { DiagramDocument, Project } from './model';
import type { Transaction, WorkspaceApi } from './mock-api';

const env = import.meta.env;
const configuredBaseUrl = env['VITE_API_BASE_URL'] as string | undefined;

/** Backend origin used by the browser. Override with VITE_API_BASE_URL. */
export const API_BASE_URL = (configuredBaseUrl ?? 'http://127.0.0.1:8091/api/v1').replace(
  /\/+$/,
  '',
);

// The app does not have a login screen yet. Until it does, the HTTP adapter signs
// in the seeded demo account so the frontend can talk to the authenticated API.
const DEMO_EMAIL = (env['VITE_DEMO_EMAIL'] as string | undefined) ?? 'demo@reportify.dev';
const DEMO_PASSWORD = (env['VITE_DEMO_PASSWORD'] as string | undefined) ?? 'demo1234';

type TokenPayload = { access_token: string };

export class HttpWorkspaceApi implements WorkspaceApi {
  readonly transactions: Transaction[] = [];

  private token: string | null = null;
  private tokenRequest: Promise<string> | null = null;

  restore(): void {
    // The server is the source of truth; there is no browser recovery cache.
  }

  async list(): Promise<Project[]> {
    return this.request<Project[]>('GET', '/projects');
  }

  async get(id: string): Promise<Project> {
    return this.request<Project>('GET', `/projects/${encodeURIComponent(id)}`);
  }

  async create(name: string, document: DiagramDocument): Promise<Project> {
    return this.request<Project>('POST', '/projects', { name, document });
  }

  async rename(id: string, name: string): Promise<Project> {
    return this.request<Project>('PATCH', `/projects/${encodeURIComponent(id)}`, { name });
  }

  async duplicate(id: string): Promise<Project> {
    return this.request<Project>('POST', `/projects/${encodeURIComponent(id)}/duplicate`);
  }

  async delete(id: string): Promise<void> {
    await this.request<void>('DELETE', `/projects/${encodeURIComponent(id)}`);
  }

  async save(
    id: string,
    document: DiagramDocument,
    revision: number,
  ): Promise<Project> {
    return this.request<Project>(
      'PUT',
      `/projects/${encodeURIComponent(id)}/document`,
      { document, revision },
      revision,
    );
  }

  private async request<T>(
    method: string,
    path: string,
    payload?: unknown,
    revision?: number,
  ): Promise<T> {
    let token = await this.authenticate();
    let response = await this.send(method, path, token, payload);

    if (response.status === 401) {
      this.token = null;
      token = await this.authenticate(true);
      response = await this.send(method, path, token, payload);
    }

    this.record(method, path, response.status, revision);

    if (!response.ok) {
      throw new Error(await this.errorMessage(response));
    }
    if (response.status === 204) {
      return undefined as T;
    }
    return (await response.json()) as T;
  }

  private async send(
    method: string,
    path: string,
    token: string,
    payload: unknown,
  ): Promise<Response> {
    const headers: Record<string, string> = { Authorization: `Bearer ${token}` };
    const init: RequestInit = { method, headers };
    if (payload !== undefined) {
      headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(payload);
    }

    try {
      return await fetch(`${API_BASE_URL}${path}`, init);
    } catch {
      throw new Error(this.unreachableMessage());
    }
  }

  private async authenticate(force = false): Promise<string> {
    if (!force && this.token) return this.token;
    if (!force && this.tokenRequest) return this.tokenRequest;

    this.tokenRequest = this.login().finally(() => {
      this.tokenRequest = null;
    });
    return this.tokenRequest;
  }

  private async login(): Promise<string> {
    let response: Response;
    try {
      response = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: DEMO_EMAIL, password: DEMO_PASSWORD }),
      });
    } catch {
      throw new Error(this.unreachableMessage());
    }

    if (!response.ok) {
      throw new Error(await this.errorMessage(response));
    }

    const payload = (await response.json()) as Partial<TokenPayload>;
    if (!payload.access_token) {
      throw new Error('The API login response did not include an access token.');
    }

    this.token = payload.access_token;
    return payload.access_token;
  }

  private async errorMessage(response: Response): Promise<string> {
    try {
      const payload = (await response.json()) as { message?: string };
      if (payload.message) return payload.message;
    } catch {
      // Fall through to the status-based message.
    }
    return `API request failed with status ${response.status}.`;
  }

  private unreachableMessage(): string {
    return `Cannot reach the API at ${API_BASE_URL}. Start the backend with "make PORT=8091 dev".`;
  }

  private record(
    method: string,
    path: string,
    status: number,
    revision?: number,
  ): void {
    this.transactions.unshift({
      id: crypto.randomUUID(),
      method,
      path: `/api/v1${path}`,
      status,
      timestamp: new Date().toISOString(),
      ...(revision === undefined ? {} : { revision }),
    });
  }
}
