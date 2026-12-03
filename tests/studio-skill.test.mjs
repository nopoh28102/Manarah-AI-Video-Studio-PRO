import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
test('distributed Manarah skills are identical and match MCP tools',()=>{
 const rel='manarah-video-director/';
 for(const f of ['SKILL.md','references/production-playbook.md','references/motion-example.json']){
  const canonical=readFileSync('skills/'+rel+f,'utf8');
  for(const dir of ['.agents/skills/','.claude/skills/'])assert.equal(readFileSync(dir+rel+f,'utf8'),canonical);
 }
 const skill=readFileSync('skills/'+rel+'SKILL.md','utf8');
 const server=readFileSync('backend/studio_mcp_server.py','utf8');
 for(const name of ['studio_status','analyze_reference','import_video','plan_video','plan_edit','list_voices','start_render','render_status']){assert.ok(skill.includes(name));assert.ok(server.includes("tooldef('"+name+"'"));}
 assert.ok(skill.startsWith('---\nname: manarah-video-director\ndescription:'));
 const pkg=JSON.parse(readFileSync('package.json','utf8'));assert.ok(pkg.build.extraResources.some(x=>x.from==='skills'&&x.to==='skills'));
});
