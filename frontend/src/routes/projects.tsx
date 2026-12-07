import { ClientOnly, createFileRoute } from '@tanstack/react-router';
import { lazy, Suspense } from 'react';
const Dashboard = lazy(() => import('@/features/workspace/dashboard'));
export const Route = createFileRoute('/projects')({
  head: () => ({ meta: [
    { title: 'My Diagrams · Visual Workspace' },
    { name: 'description', content: 'Organize your diagrams and start a new architecture, workflow or database schema.' },
    { property: 'og:title', content: 'My Diagrams · Visual Workspace' },
    { property: 'og:description', content: 'Your personal collection of editable diagrams and starter templates.' },
    { property: 'og:type', content: 'website' },
    { name: 'twitter:card', content: 'summary_large_image' },
  ] }),
  component: Projects,
});
function Projects() { return <ClientOnly><Suspense fallback={<div className="min-h-screen bg-canvas" />}><Dashboard /></Suspense></ClientOnly>; }