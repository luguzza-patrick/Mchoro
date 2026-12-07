import { describe, expect, it } from "vitest";
import { workspaceApi } from "@/features/workspace/api";
import { HttpWorkspaceApi } from "@/features/workspace/http-api";
import { MockWorkspaceApi } from "@/features/workspace/mock-api";

describe("workspaceApi", () => {
  it("uses the real backend client instead of the mock adapter", () => {
    expect(workspaceApi).toBeInstanceOf(HttpWorkspaceApi);
    expect(workspaceApi).not.toBeInstanceOf(MockWorkspaceApi);
  });
});
