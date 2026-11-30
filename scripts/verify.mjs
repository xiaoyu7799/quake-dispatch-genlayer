import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {encode,read,verifyRun,hash} from './runtime.mjs';

const {log,verified}=await verifyRun();
for (const [tag,reason] of Object.entries({
 'reject-outsider':'ASSIGNEE_ONLY','reject-replay':'ALREADY_DECIDED','reject-stale-review':'STALE_REPORT',
})) {
 assert.equal(verified.find(x=>x.tag===tag)?.contractError,reason,tag);
}
const owner=log.actors[0].toLowerCase();
const cases=await Promise.all(['us6000m0xl','us7000n7n8'].map(id=>read(log.address,'get_case',[owner+':'+id])));
assert.deepEqual(cases,[log.snapshots.closed,log.snapshots.below]);
const [closed,below]=cases;
assert.equal(closed.state,'CLOSED');
assert.equal(below.state,'BELOW_POLICY');
assert.equal(closed.observation.status,'reviewed');
assert.equal(below.observation.status,'reviewed');
assert.equal(closed.observation.milli,7500);
assert.equal(below.observation.milli,7000);
assert.deepEqual(below.tasks,{});
assert.deepEqual(Object.keys(closed.tasks).sort(),['ACCESS_REVIEW','COMMUNICATIONS_CHECK']);
const files=[['ACCESS_REVIEW',2,'report-rev2.txt'],['COMMUNICATIONS_CHECK',1,'comms-report.txt']];
for(const [role,revision,name] of files){
 const task=closed.tasks[role];
 assert.equal(task.state,'VERIFIED');
 assert.equal(task.revision,revision);
 assert.equal(task.digest,hash(await readFile('examples/'+name)));
}
const lint=JSON.parse(await readFile('evidence/lint-deployed.json'));
assert.equal(lint.deployedSourceSha256,log.sourceSha256);
assert.equal(lint.exitCode,0);
assert(lint.output.lint.ok&&lint.output.validate.ok);
await writeFile('evidence/verification.json',encode({chainId:61999,address:log.address,
 sourceSha256:log.sourceSha256,sourceMatches:true,verifiedAt:new Date(),transactions:verified,finalizedCases:cases})+'\n');
