import { ClientOnly, createFileRoute } from "@tanstack/react-router";
import { lazy, Suspense } from "react";
const Editor = lazy(() => import("@/features/workspace/editor"));
export const Route = createFileRoute("/")({
  validateSearch: (search: Record<string, unknown>): { project?: string } => typeof search['project'] === 'string' ? { project: search['project'] } : {},
  head: () => ({ meta: [
    { title: "Diagram Editor · Visual Workspace" },
    { name: "description", content: "Create and edit system architectures, flowcharts and database diagrams in Visual Workspace." },
    { property: "og:title", content: "Diagram Editor · Visual Workspace" },
    { property: "og:description", content: "A canvas for your next system architecture, workflow or visual idea." },
    { property: "og:type", content: "website" },
    { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: Index,
});
function Index() {
  return <ClientOnly fallback={<div className="min-h-screen bg-canvas" />}><Suspense fallback={<div className="min-h-screen bg-canvas" />}><Editor /></Suspense></ClientOnly>;
}
