import { HttpWorkspaceApi } from './http-api';
import { MockWorkspaceApi, type WorkspaceApi } from './mock-api';

function createApi(): WorkspaceApi {
  // Set VITE_USE_MOCK_API=true to keep using the browser-only adapter.
  if ((import.meta.env['VITE_USE_MOCK_API'] as string | undefined) === 'true') {
    return new MockWorkspaceApi();
  }
  return new HttpWorkspaceApi();
}

export const workspaceApi = createApi();
