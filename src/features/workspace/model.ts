import { z } from 'zod';
import type { Node, Edge, Viewport } from '@xyflow/react';
export const componentKinds = ['rectangle','rounded','circle','diamond','database','client','browser','server','gateway','service','cache','queue','cloud','text','note','entity'] as const;
export type ComponentKind = typeof componentKinds[number];
export type Tone = 'mint' | 'blue' | 'amber' | 'rose' | 'plain';
export type ShapeData = { label: string; subtitle: string; kind: ComponentKind; tone: Tone; fontSize: number; bold: boolean };
export type DiagramNode = Node<ShapeData, 'workspace'>;
export type DiagramDocument = { schemaVersion: 1; nodes: DiagramNode[]; edges: Edge[]; viewport: Viewport; settings: { gridVisible: boolean; snapToGrid: boolean } };
export type Project = { id: string; name: string; description: string; updatedAt: string; revision: number; document: DiagramDocument };
const nodeSchema = z.object({ id: z.string(), type: z.literal('workspace'), position: z.object({x:z.number().finite(),y:z.number().finite()}), width: z.number().positive().optional(), height: z.number().positive().optional(), data: z.object({label:z.string().max(1000),subtitle:z.string().max(1000),kind:z.enum(componentKinds),tone:z.enum(['mint','blue','amber','rose','plain']),fontSize:z.number().min(8).max(72),bold:z.boolean()}) }).passthrough();
export const documentSchema = z.object({ schemaVersion:z.literal(1),nodes:z.array(nodeSchema).max(2000),edges:z.array(z.object({id:z.string(),source:z.string(),target:z.string(),type:z.string().optional(),label:z.string().optional()}).passthrough()).max(5000),viewport:z.object({x:z.number().finite(),y:z.number().finite(),zoom:z.number().min(0.1).max(4)}),settings:z.object({gridVisible:z.boolean(),snapToGrid:z.boolean()}) }).superRefine((doc,ctx)=>{ const ids=new Set<string>(); for(const item of [...doc.nodes,...doc.edges]) { if(ids.has(item.id)) ctx.addIssue({code:'custom',message:'Every object must have a unique ID.'}); ids.add(item.id); } const nodes=new Set(doc.nodes.map(n=>n.id)); for(const e of doc.edges) if(!nodes.has(e.source)||!nodes.has(e.target)) ctx.addIssue({code:'custom',message:'Connections must reference existing shapes.'}); });
export function validateDocument(input: unknown): DiagramDocument { return documentSchema.parse(input) as DiagramDocument; }
export function makeNode(kind: ComponentKind, x: number, y: number, label: string, tone: Tone = 'plain', id: string = crypto.randomUUID()): DiagramNode { return {id,type:'workspace',position:{x,y},width:160,height:94,data:{kind,label,subtitle:'',tone,fontSize:13,bold:true}}; }
export function emptyDocument(): DiagramDocument { return {schemaVersion:1,nodes:[],edges:[],viewport:{x:0,y:0,zoom:1},settings:{gridVisible:true,snapToGrid:true}}; }
