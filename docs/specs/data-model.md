# Data model

Defined in `frontend/src/features/workspace/model.ts`. All persisted/imported documents must pass `validateDocument` (Zod).

## Project

```ts
type Project = {
  id: string;            // UUID, or `demo-<template>` for seeds
  name: string;
  description: string;
  updatedAt: string;     // ISO 8601 timestamp
  revision: number;      // save counter; 0 until first successful save
  document: DiagramDocument;
};
```

`revision` is the optimistic-concurrency token. It increments on every save and stale saves are rejected (see [workspace-api.md](workspace-api.md)).

## DiagramDocument

```ts
type DiagramDocument = {
  schemaVersion: 1;
  nodes: DiagramNode[];       // max 2000
  edges: Edge[];              // max 5000
  viewport: { x: number; y: number; zoom: number };  // zoom 0.1–4
  settings: { gridVisible: boolean; snapToGrid: boolean };
};
```

The schema is versioned (`schemaVersion: 1`). Breaking changes must bump the version rather than silently reinterpreting old documents. Node and edge objects use `passthrough`, so extra keys on them survive validation; unknown keys on the document root, viewport, settings, and node `data` are stripped by Zod.

### Node

```ts
type DiagramNode = {
  id: string;
  type: 'workspace';                 // only registered node type
  position: { x: number; y: number }; // finite numbers
  width?: number;                     // positive, optional
  height?: number;                    // positive, optional
  data: ShapeData;
};

type ShapeData = {
  label: string;       // max 1000 chars
  subtitle: string;    // max 1000 chars, may contain newlines
  kind: ComponentKind;
  tone: 'mint' | 'blue' | 'amber' | 'rose' | 'plain';
  fontSize: number;    // 8–72
  bold: boolean;
};
```

Factories:

- `makeNode(kind, x, y, label, tone = 'plain', id = crypto.randomUUID())` returns a `160×94` node, `subtitle: ''`, `fontSize: 13`, `bold: true`. In the editor, `note` shapes default to the `amber` tone.
- `emptyDocument()` returns no nodes/edges, viewport `{x:0,y:0,zoom:1}`, grid on, snap on.

### Edge

```ts
type Edge = {
  id: string;
  source: string;   // must reference an existing node id
  target: string;   // must reference an existing node id
  type?: string;    // 'smoothstep' (default in editor) | 'straight' | 'default'
  label?: string;
  markerEnd?: ...;  // arrowhead (set by editor/templates)
};
```

Edges created interactively get `type: 'smoothstep'` and `markerEnd: { type: 'arrowclosed' }`.

## Validation rules

`validateDocument(input: unknown): DiagramDocument` fails with a Zod error when any of these do not hold:

1. `schemaVersion` is exactly `1`.
2. Every node has `type: 'workspace'`, finite position, positive optional width/height, and valid `data` (kind enum, tone enum, font size 8–72, bounded strings, boolean bold).
3. Node count ≤ 2000 and edge count ≤ 5000.
4. Viewport coordinates are finite and `0.1 ≤ zoom ≤ 4`.
5. IDs are unique across **all** nodes and edges (message: "Every object must have a unique ID.").
6. Every edge's `source` and `target` reference an existing node (message: "Connections must reference existing shapes.").

## Component registry

`frontend/src/features/workspace/library.ts` is the data-driven registry. The same `kind` can appear under several names/categories.

| Category | Entries |
| --- | --- |
| Basic shapes | Rectangle, Rounded, Ellipse, Diamond, Text, Sticky note |
| System architecture | User / Client, Browser, Server, API Gateway, Microservice, Database, Cache, Queue, Cloud |
| Flowchart | Start / End, Process, Decision |
| Data & database | Entity, Data store |

`componentKinds` (16 values) is the single source of truth for accepted kinds: `rectangle`, `rounded`, `circle`, `diamond`, `database`, `client`, `browser`, `server`, `gateway`, `service`, `cache`, `queue`, `cloud`, `text`, `note`, `entity`.

Rendering rules (`.diagram-node.node-*` in `styles.css`):

- `circle` uses a pill/circle radius; `diamond` uses a clip-path; `text` is transparent with no border.
- Tone class controls the fill; `plain` uses the default surface.
- Node icons come from `componentIcon(kind)` with `Square` as fallback.
- Handles are hidden until hover/selection; nodes render a `NodeResizer` when selected (min 100×60).

## Templates

`frontend/src/features/workspace/templates.ts` exports `templates` (id, name, description, `create()`) and `seedProjects()`.

| Template id | Name | Contents |
| --- | --- | --- |
| `architecture` | System architecture | 8 nodes (client → gateway → auth/order/notification services; users db, PostgreSQL, message queue) and 7 labelled smoothstep edges. Node IDs are stable (`client`, `gateway`, `orders`, …) and subtitles describe each component. |
| `flowchart` | Approval workflow | Start → Review request → Approved? → Complete, with a labelled "Yes" edge. |
| `database` | Database schema | 3 entity nodes (Users, Orders, Products), height 150, with card-style subtitles and 1:many edges. |

Seed projects use IDs `demo-architecture`, `demo-flowchart`, `demo-database`. The first is named "Commerce system architecture"; all seeds are revision `0` and share a fixed `updatedAt` date. Templates and imports are always editable structured documents, never flattened images.
