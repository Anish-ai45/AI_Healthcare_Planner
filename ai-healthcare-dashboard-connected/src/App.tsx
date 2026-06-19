import { useState } from "react";
import Header from "./components/Header";
import Sidebar from "./components/Sidebar";
import Stats from "./components/Stats";
import PlansTable from "./components/PlansTable";
import PlanCards from "./components/PlanCards";
import { fetchPlans } from "./api";
import type { Plan, PlannerResponse } from "./types";

export default function App() {
  const [plans, setPlans] = useState<Plan[]>([]);
  const [raw, setRaw] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 🔹 New: keep parsed + merged profiles + friendly message
  const [parsedProfile, setParsedProfile] = useState<any>(null);
  const [userProfile, setUserProfile] = useState<any>(null);
  const [agentMessage, setAgentMessage] = useState<string | null>(null);

  async function handleFetch(message: string) {
    setBusy(true);
    setError(null);
    try {
      const data: PlannerResponse = await fetchPlans(message);
      setRaw(data);

      // for professor: what the AI agent did
      setParsedProfile(data.parsed_profile ?? null);
      setUserProfile(data.user_profile ?? null);
      setAgentMessage(data.message ?? null);

      // Map backend plan shape to frontend `Plan` shape
      const mapped = (data.top_plans || []).map((p: any) => ({
        plan_id: p.Plan_id || undefined,
        name: p.Plan_name || `${p.Insurance_provider || "Plan"}`,
        monthly_premium:
          p.Monthly_premium_USD ?? p.monthly_premium ?? undefined,
        deductible: p.Deductible_USD ?? p.deductible ?? undefined,
        oop_max: p.Out_of_pocket_USD ?? p.oop_max ?? undefined,
        provider: p.Insurance_provider ?? p.provider ?? undefined,
        metal: p.Plan_metal_level ?? p.metal ?? undefined,
        highlights: p.highlights ?? [],
        score: p.plan_score ?? p.score ?? undefined,
      }));
      setPlans(mapped);
    } catch (e: any) {
      setError(e.message || "Request failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen">
      <Header />
      <div className="mx-auto max-w-7xl px-6 py-6 grid grid-cols-1 lg:grid-cols-[360px_1fr] gap-6">
        <Sidebar onFetch={handleFetch} />

        <main className="space-y-6">
          <Stats plans={plans} />
          <PlansTable plans={plans} />
          <PlanCards plans={plans} />

          {/* AI agent summary message */}
          {agentMessage && (
            <div className="card p-4 text-sm text-slate-800">
              <span className="font-semibold">Agent:</span> {agentMessage}
            </div>
          )}

          {/* Parsed + merged profiles */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="card p-5">
              <h3 className="font-semibold mb-2">Parsed Profile (this query)</h3>
              <pre className="mt-2 text-xs overflow-auto whitespace-pre-wrap">
                {parsedProfile
                  ? JSON.stringify(parsedProfile, null, 2)
                  : "—"}
              </pre>
            </div>

            <div className="card p-5">
              <h3 className="font-semibold mb-2">Merged User Profile (session)</h3>
              <pre className="mt-2 text-xs overflow-auto whitespace-pre-wrap">
                {userProfile ? JSON.stringify(userProfile, null, 2) : "—"}
              </pre>
            </div>
          </div>

          {/* Raw response for debugging */}
          <div className="card p-5">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold">Raw Response</h3>
              {busy && <span className="badge">Loading…</span>}
            </div>
            {error && (
              <div className="mt-2 text-sm text-red-600">{error}</div>
            )}
            <pre className="mt-2 text-xs overflow-auto whitespace-pre-wrap">
              {raw ? JSON.stringify(raw, null, 2) : "—"}
            </pre>
          </div>
        </main>
      </div>
    </div>
  );
}
