import type { Plan } from "../types";

export default function PlansTable({ plans }:{ plans: Plan[] }){
  return (
    <div className="card overflow-hidden">
      <div className="overflow-auto max-h-[420px]">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-slate-50">
            <tr>
              <th className="text-left p-3">Plan</th>
              <th className="text-left p-3">Provider</th>
              <th className="text-right p-3">Premium</th>
              <th className="text-right p-3">Deductible</th>
              <th className="text-right p-3">OOP Max</th>
              <th className="text-right p-3">Score</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {plans.map((p, i)=>(
              <tr key={i} className={i % 2 ? "bg-white" : "bg-slate-50/40"}>
                <td className="p-3">
                  <div className="font-medium">{p.name || p.plan_id || "Plan"}</div>
                  {p.metal && <div className="badge mt-1">{p.metal}</div>}
                </td>
                <td className="p-3">{p.provider || "—"}</td>
                <td className="p-3 text-right">{n(p.monthly_premium)}</td>
                <td className="p-3 text-right">{n(p.deductible)}</td>
                <td className="p-3 text-right">{n(p.oop_max)}</td>
                <td className="p-3 text-right">{p.score != null ? p.score.toFixed(2) : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!plans.length && <div className="text-sm text-slate-500 p-3">No plans yet. Use the form on the left.</div>}
    </div>
  );
}
function n(v?:number){ return typeof v === "number" ? `$${v.toLocaleString()}` : "—"; }
