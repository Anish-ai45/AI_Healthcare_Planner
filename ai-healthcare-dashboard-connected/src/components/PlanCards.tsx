import type { Plan } from "../types";

export default function PlanCards({ plans }:{ plans: Plan[] }){
  return (
    <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
      {plans.map((p, i)=>(
        <div key={i} className="card p-5 hover:shadow transition-shadow">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold">{p.name || p.plan_id || "Plan"}</h3>
            {typeof p.score === "number" && <span className="badge">Score {p.score.toFixed(2)}</span>}
          </div>
          <div className="mt-3 text-sm text-slate-700 grid grid-cols-2 gap-y-1">
            <Field k="Provider" v={p.provider} />
            <Field k="Metal" v={p.metal} />
            <Field k="Premium" v={money(p.monthly_premium)} />
            <Field k="Deductible" v={money(p.deductible)} />
            <Field k="OOP Max" v={money(p.oop_max)} />
          </div>
          {p.highlights && p.highlights.length>0 && (
            <ul className="mt-3 text-sm list-disc pl-5 text-slate-700">
              {p.highlights.map((h,idx)=>(<li key={idx}>{h}</li>))}
            </ul>
          )}
        </div>
      ))}
    </div>
  );
}

function Field({k, v}:{k:string; v?:string}){
  return <div><span className="text-slate-500">{k}:</span> <span className="font-medium">{v || "—"}</span></div>;
}
function money(n?:number){ return typeof n === "number" ? `$${n.toLocaleString()}` : "—"; }
