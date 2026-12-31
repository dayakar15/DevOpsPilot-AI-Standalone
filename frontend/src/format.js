export function formatDate(value){
  if(!value)return 'Not recorded'
  const d=new Date(value.endsWith?.('Z') || /[+-]\d\d:\d\d$/.test(value) ? value : value+'Z')
  return Number.isNaN(d.getTime())?'Unknown date':d.toLocaleString()
}
export const countLabel=(n,label)=>n==null?'Not enough data':n+' '+label
export function formatPercent(n){return typeof n==='number'&&Number.isFinite(n)?n.toFixed(1)+'%':'—'}
export function errorText(error){return error?.message||'Request failed.'}
