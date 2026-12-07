import { HttpWorkspaceApi } from "./http-api";
import type { WorkspaceApi } from "./mock-api";

// The app always talks to the FastAPI backend. MockWorkspaceApi remains available
// as a test double, but it is never selected at runtime.
export const workspaceApi: WorkspaceApi = new HttpWorkspaceApi();
