import {readFile} from 'node:fs/promises';
import {chain,read} from '../scripts/runtime.mjs';

const config=JSON.parse(await readFile(new URL('../deployment.json',import.meta.url)));
const evidence=JSON.parse(await readFile(new URL('../evidence/verification.json',import.meta.url)));
const eventId=process.argv[2] ?? evidence.finalizedCases[0]?.event;
const sample=evidence.finalizedCases.find(record=>record.event===eventId);
if(!sample) throw new Error('Event ID is not present in the published acceptance evidence');
const key=sample.owner.toLowerCase()+':'+sample.event;
await chain();
console.log(JSON.stringify(await read(config.address,'get_case',[key]),null,2));
