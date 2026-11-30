import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {startRun,ensureDeployment,hash} from './runtime.mjs';

const run=await startRun(4);
if(run.done) process.exit(0);
await ensureDeployment(run);
const owner=run.accounts[0].address.toLowerCase();
const roster=JSON.stringify(run.accounts.slice(1).map(a=>a.address.toLowerCase()));
const primary='us6000m0xl';
const below='us7000n7n8';
const key=owner+':'+primary;
const other=owner+':'+below;
const first=hash(await readFile('examples/report-rev1.txt'));
const second=hash(await readFile('examples/report-rev2.txt'));
const comms=hash(await readFile('examples/comms-report.txt'));
const access='ACCESS_REVIEW';
const channel='COMMUNICATIONS_CHECK';
const op=run.operation;
await op('open-reviewed','open_case',[primary,roster]);
await Promise.all([
 op('open-below-policy','open_case',[below,roster]),
 op('activate-reviewed','activate',[key],1),
]);
await Promise.all([
 op('activate-below-policy','activate',[other],3),
 op('reject-outsider','submit',[key,access,first],2,'FAILURE'),
 op('reject-replay','activate',[key],0,'FAILURE'),
]);
await Promise.all([
 op('report-access','submit',[key,access,first],1),
 op('report-comms','submit',[key,channel,comms],2),
]);
await op('return-access','review',[key,access,1,false]);
await Promise.all([
 op('correct-access','submit',[key,access,second],1),
 op('accept-comms','review',[key,channel,1,true]),
]);
await op('reject-stale-review','review',[key,access,1,true],0,'FAILURE');
await op('accept-access','review',[key,access,2,true]);
const closed=await run.snapshot('closed','get_case',[key]);
const noTasks=await run.snapshot('below','get_case',[other]);
assert.equal(closed.state,'CLOSED');
assert.equal(closed.tasks[access].revision,2);
assert.equal(closed.tasks[access].digest,second);
assert.equal(closed.tasks[channel].digest,comms);
assert.equal(noTasks.state,'BELOW_POLICY');
assert.deepEqual(noTasks.tasks,{});
await run.finish();
