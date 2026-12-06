export const PERIODS = ['1D','5D','10D','20D','60D','120D','250D','YTD'] as const;
export function percent(v:number|null|undefined):string {return v==null||!Number.isFinite(v)?'—':`${v>0?'+':''}${(v*100).toFixed(2)}%`}
export function heat(v:number|null|undefined) {if(v==null||!Number.isFinite(v)||v===0)return undefined; const a=Math.min(.22,.035+Math.abs(v)*.7);return {color:v>0?'#d23e51':'#008f65',backgroundColor:v>0?`rgba(224,64,81,${a})`:`rgba(0,153,103,${a})`};}
