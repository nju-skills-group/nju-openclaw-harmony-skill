const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { DatabaseSync } = require('node:sqlite');
const { zstdDecompressSync } = require('node:zlib');
const root = __dirname;
const db = new DatabaseSync(path.join(root,'.local/state/agents/main/agent/openclaw-agent.sqlite'),{readOnly:true});
const clean = value => JSON.parse(JSON.stringify(value).replaceAll(root.replaceAll('\\','\\\\'),'<PORT_ROOT>').replaceAll(root.replaceAll('\\','/'),'<PORT_ROOT>'));
for (const id of ['T01','T02']) {
  const runFile = path.join(root,`evidence/baseline/${id}-run.json`);
  const responseFile = path.join(root,`evidence/private/${id}-response.json`);
  if (!fs.existsSync(runFile) || !fs.existsSync(responseFile) || !fs.statSync(responseFile).size) continue;
  const run = JSON.parse(fs.readFileSync(runFile,'utf8').replace(/^\uFEFF/,''));
  const response = JSON.parse(fs.readFileSync(responseFile,'utf8').replace(/^\uFEFF/,''));
  const events = db.prepare('SELECT seq,event_json,event_zstd FROM transcript_events WHERE session_id=? ORDER BY seq').all(run.sessionId).map(row=>({seq:row.seq,event:JSON.parse(row.event_json || zstdDecompressSync(row.event_zstd).toString('utf8'))}));
  const trace = events.filter(x=>x.event.type==='message').map(x=>({seq:x.seq,role:x.event.message.role,toolName:x.event.message.toolName,isError:x.event.message.isError,content:Array.isArray(x.event.message.content)?x.event.message.content.filter(c=>['text','toolCall'].includes(c.type)):x.event.message.content}));
  const answer = (response.payloads || []).map(p=>p.text || '').join('\n');
  const out = path.join(root,'evidence/baseline');
  fs.writeFileSync(path.join(out,`${id}-answer.md`),answer+'\n');
  fs.writeFileSync(path.join(out,`${id}-trace.json`),JSON.stringify(clean(trace),null,2)+'\n');
  fs.writeFileSync(path.join(out,`${id}-receipt.json`),JSON.stringify({sessionId:run.sessionId,exitCode:run.exitCode,startedUtc:run.startedUtc,finishedUtc:run.finishedUtc,modelRequested:run.model,mode:run.mode,agentMeta:response.meta?.agentMeta ? {provider:response.meta.agentMeta.provider,model:response.meta.agentMeta.model,usage:response.meta.agentMeta.usage}:null,stopReason:response.meta?.stopReason,aborted:response.meta?.aborted,traceMessages:trace.length,sourceSkillSha256:crypto.createHash('sha256').update(fs.readFileSync(path.join(root,'source/upstream-1.0.0/SKILL.md'))).digest('hex')},null,2)+'\n');
  console.log(id,JSON.stringify({traceMessages:trace.length,roles:trace.map(x=>[x.role,x.toolName]),toolCalls:trace.flatMap(x=>(Array.isArray(x.content)?x.content:[]).filter(c=>c.type==='toolCall').map(c=>c.name)),answerChars:answer.length}));
}
db.close();
