import { describe, it, expect } from 'vitest';
import { architecture } from '@/features/workspace/templates';
import { validateDocument, emptyDocument, makeNode } from '@/features/workspace/model';
import { MockWorkspaceApi } from '@/features/workspace/mock-api';
describe('Diagram documents',()=>{
 it('keeps schema version 1 for editable templates',()=>{expect(validateDocument(architecture()).schemaVersion).toBe(1);});
 it('rejects duplicate object IDs',()=>{const d=architecture();const n=d.nodes[0];if(!n)throw new Error('Missing fixture');d.nodes.push(n);expect(()=>validateDocument(d)).toThrow('unique ID');});
 it('rejects connections to missing nodes',()=>{const d=emptyDocument();d.edges=[{id:'edge',source:'missing',target:'missing'}];expect(()=>validateDocument(d)).toThrow('existing shapes');});
 it('rejects unsupported node types',()=>{const d=architecture();const n=d.nodes[0];if(!n)throw new Error('Missing fixture');expect(()=>validateDocument({...d,nodes:[{...n,type:'executable'}]})).toThrow();});
});
describe('Mock project transactions',()=>{
 it('creates, saves and reopens editable diagrams',async()=>{const api=new MockWorkspaceApi([]);const p=await api.create('My diagram',emptyDocument());const d=emptyDocument();d.nodes=[makeNode('rectangle',0,0,'Frontend'),makeNode('database',250,0,'Database')];d.edges=[{id:'edge',source:d.nodes[0]?.id??'',target:d.nodes[1]?.id??''}];await api.save(p.id,d,1);const loaded=await api.get(p.id);expect(loaded.document.nodes.map(n=>n.data.label)).toEqual(['Frontend','Database']);expect(loaded.document.edges).toHaveLength(1);expect(api.transactions.some(t=>t.method==='PUT'&&t.revision===1)).toBe(true);});
 it('rejects older revisions instead of overwriting newer saves',async()=>{const api=new MockWorkspaceApi([]);const p=await api.create('Revision test',emptyDocument());await api.save(p.id,architecture(),2);await expect(api.save(p.id,emptyDocument(),1)).rejects.toThrow('newer revision');expect((await api.get(p.id)).document.nodes).toHaveLength(8);});
 it('duplicates without sharing mutable documents and deletes projects',async()=>{const api=new MockWorkspaceApi([]);const p=await api.create('Original',architecture());const copy=await api.duplicate(p.id);await api.save(copy.id,emptyDocument(),1);expect((await api.get(p.id)).document.nodes).toHaveLength(8);await api.delete(copy.id);expect((await api.list()).map(p=>p.id)).toEqual([p.id]);});
});
