import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { calculateSnapshot, type NormalizedInput } from '../lib/snapshot';

const date=process.argv[2];
if(!date || !/^\d{4}-\d{2}-\d{2}$/.test(date)) throw new Error('Pass the trading date YYYY-MM-DD');
const source=JSON.parse(readFileSync(`data/normalized/massive/${date}.json`,'utf8')) as NormalizedInput;
if(source.asOf!==date || source.source!=='Massive')throw new Error('Unexpected snapshot source or date');
const result=calculateSnapshot(source);
mkdirSync('data/calculated/massive',{recursive:true});
const output=JSON.stringify(result);
writeFileSync(`data/calculated/massive/${date}.json`,output);
writeFileSync('data/snapshot.json',output);
console.log(`Built Massive static snapshot for ${date}`);
