import { type Project, type DiagramDocument, validateDocument } from './model';
import { seedProjects } from './templates';
export type Transaction = { id:string; method:string; path:string; status:number; timestamp:string; revision?:number };
export interface WorkspaceApi { list():Promise<Project[]>; get(id:string):Promise<Project>; create(name:string,document:DiagramDocument):Promise<Project>; rename(id:string,name:string):Promise<Project>; duplicate(id:string):Promise<Project>; delete(id:string):Promise<void>; save(id:string,document:DiagramDocument,revision:number):Promise<Project>; restore():void; readonly transactions:Transaction[] }
const KEY='visual-workspace-demo-v1';
export class MockWorkspaceApi implements WorkspaceApi {
 private projects:Project[]; readonly transactions:Transaction[]=[];
 constructor(projects=seedProjects()) { this.projects=structuredClone(projects); }
 restore() { try { const raw=localStorage.getItem(KEY); if(raw) { const parsed:unknown=JSON.parse(raw); if(!Array.isArray(parsed))return; const restored:Project[]=[]; for(const value of parsed) { if(typeof value!=='object'||value===null||typeof value.id!=='string'||typeof value.name!=='string'||typeof value.revision!=='number')throw new Error('Invalid recovery'); restored.push({...value,document:validateDocument(value.document)} as Project); } this.projects=restored; } } catch { /* Keep valid seed if recovery is damaged. */ } }
 private async record(method:string,path:string,revision?:number) { this.transactions.unshift({id:crypto.randomUUID(),method,path:`/api/v1${path}`,status:200,timestamp:new Date().toISOString(),...(revision===undefined?{}:{revision})}); await new Promise(resolve=>setTimeout(resolve,150)); }
 private persist() { if(typeof localStorage!=='undefined')localStorage.setItem(KEY,JSON.stringify(this.projects)); }
 private find(id:string) { const p=this.projects.find(p=>p.id===id);if(!p)throw new Error('Project not found.');return p; }
 async list() { await this.record('GET','/projects');return structuredClone(this.projects); }
 async get(id:string) { await this.record('GET',`/projects/${id}`);return structuredClone(this.find(id)); }
 async create(name:string,document:DiagramDocument) { const p:Project={id:crypto.randomUUID(),name:name.trim()||'Untitled diagram',description:'',updatedAt:new Date().toISOString(),revision:0,document:validateDocument(document)};await this.record('POST','/projects');this.projects.unshift(p);this.persist();return structuredClone(p); }
 async rename(id:string,name:string) { await this.record('PATCH',`/projects/${id}`);const p=this.find(id);p.name=name.trim()||p.name;p.updatedAt=new Date().toISOString();this.persist();return structuredClone(p); }
 async duplicate(id:string) { const p=this.find(id);return this.create(`${p.name} (copy)`,structuredClone(p.document)); }
 async delete(id:string) { await this.record('DELETE',`/projects/${id}`);this.projects=this.projects.filter(p=>p.id!==id);this.persist(); }
 async save(id:string,document:DiagramDocument,revision:number) { const valid=validateDocument(document);await this.record('PUT',`/projects/${id}/document`,revision);const p=this.find(id);if(revision<=p.revision)throw new Error('Save conflict: a newer revision already exists.');p.document=structuredClone(valid);p.revision=revision;p.updatedAt=new Date().toISOString();this.persist();return structuredClone(p); }
}
export const mockApi=new MockWorkspaceApi();
