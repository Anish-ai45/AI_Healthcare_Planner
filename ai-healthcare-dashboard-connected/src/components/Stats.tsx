import type { Plan } from "../types";

const fmtUSD = (n:number)=> `$${n.toLocaleString()}`;

export default function Stats({ plans }:{ plans: Plan[] }){
  const avgPremium = plans.length ? Math.round(plans.map(p=>p.monthly_premium||0).reduce((a,b)=>a+b,0)/plans.length) : 0;
  const bestScore = plans.length ? Math.max(...plans.map(p=>p.score||0)) : 0;
  const count = plans.length;

  const Stat = ({title, value}:{title:string, value:string}) => (
    <div className="card p-5">
      <div className="text-xs text-slate-500">{title}</div>
      <div className="mt-1 text-2xl font-semibold">{value}</div>
    </div>
  );

  return (
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
      <Stat title="Plans found" value={String(count)} />
      <Stat title="Avg monthly premium" value={count ? fmtUSD(avgPremium) : "—"} />
      <Stat title="Top plan score" value={count ? bestScore.toFixed(2) : "—"} />
    </div>
  );
}
