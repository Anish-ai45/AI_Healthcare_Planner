import { useState } from "react";

export default function Sidebar({ onFetch }: { onFetch: (msg: string) => void }) {
  const [zip, setZip] = useState("72801");
  const [age, setAge] = useState<number | "">(32);
  const [gender, setGender] = useState("Male");
  const [condition, setCondition] = useState("diabetes");
  const [meds, setMeds] = useState("medium");
  const [budget, setBudget] = useState<number | "">(400);
  const [metal, setMetal] = useState("Silver");
  const [dental, setDental] = useState(true);

  // 🔹 New: mode + free-text state
  const [mode, setMode] = useState<"form" | "free">("form");
  const [freeText, setFreeText] = useState("");

  function build() {
    const parts = [
      `I am a ${age || ""}-year-old ${gender.toLowerCase()} living in ${zip}.`,
      `Condition(s): ${condition || "none"}.`,
      `Medication usage ${meds}.`,
      budget ? `Budget under $${budget}/month.` : "",
      metal ? `Prefer ${metal} plan.` : "",
      dental ? "I also need dental." : "",
    ].filter(Boolean);
    return parts.join(" ");
  }

  function submit(e: React.FormEvent) {
    e.preventDefault();

    const message =
      mode === "free" ? freeText.trim() : build().trim();

    if (!message) return;
    onFetch(message);
  }

  return (
    <aside className="card p-5 space-y-4">
      <div>
        <h2 className="text-base font-semibold">Member filters / AI Agent</h2>
        <p className="text-xs text-slate-500 mt-1">
          Use the structured form or type in natural language for the AI agent.
        </p>
      </div>

      {/* 🔹 Mode toggle */}
      <div className="flex text-xs bg-slate-100 rounded-lg p-1 gap-1">
        <button
          type="button"
          onClick={() => setMode("form")}
          className={`flex-1 py-1 rounded-md ${
            mode === "form" ? "bg-white font-semibold shadow" : "text-slate-600"
          }`}
        >
          Form mode
        </button>
        <button
          type="button"
          onClick={() => setMode("free")}
          className={`flex-1 py-1 rounded-md ${
            mode === "free" ? "bg-white font-semibold shadow" : "text-slate-600"
          }`}
        >
          Free-text AI Agent
        </button>
      </div>

      <form onSubmit={submit} className="space-y-4">
        {mode === "form" ? (
          // 🔹 Existing structured form (unchanged)
          <div className="grid grid-cols-2 gap-3">
            <Field label="ZIP">
              <input
                className="input"
                value={zip}
                onChange={(e) => setZip(e.target.value)}
              />
            </Field>
            <Field label="Age">
              <input
                className="input"
                type="number"
                value={age}
                onChange={(e) =>
                  setAge(e.target.value ? Number(e.target.value) : "")
                }
              />
            </Field>
            <Field label="Gender">
              <select
                className="select"
                value={gender}
                onChange={(e) => setGender(e.target.value)}
              >
                <option>Male</option>
                <option>Female</option>
                <option>Other</option>
              </select>
            </Field>
            <Field label="Condition(s)">
              <input
                className="input"
                value={condition}
                onChange={(e) => setCondition(e.target.value)}
                placeholder="e.g., diabetes, neck pain"
              />
            </Field>
            <Field label="Medication usage">
              <select
                className="select"
                value={meds}
                onChange={(e) => setMeds(e.target.value)}
              >
                <option>low</option>
                <option>medium</option>
                <option>high</option>
              </select>
            </Field>
            <Field label="Budget ($/mo)">
              <input
                className="input"
                type="number"
                value={budget}
                onChange={(e) =>
                  setBudget(e.target.value ? Number(e.target.value) : "")
                }
              />
            </Field>
            <Field label="Metal">
              <select
                className="select"
                value={metal}
                onChange={(e) => setMetal(e.target.value)}
              >
                <option>Bronze</option>
                <option>Silver</option>
                <option>Gold</option>
                <option>Platinum</option>
              </select>
            </Field>
            <div className="flex items-end gap-2">
              <input
                id="dental"
                type="checkbox"
                checked={dental}
                onChange={(e) => setDental(e.target.checked)}
              />
              <label htmlFor="dental" className="text-sm text-slate-700">
                Add Dental
              </label>
            </div>
          </div>
        ) : (
          // 🔹 New free-text AI Agent textarea
          <div>
            <Field label="Describe in your own words">
              <textarea
                className="input min-h-[120px]"
                placeholder={`E.g. "I'm 32 male in 72801 with neck pain. Prefer Silver under $400/month and I need dental. Monthly meds."`}
                value={freeText}
                onChange={(e) => setFreeText(e.target.value)}
              />
            </Field>
          </div>
        )}

        <button className="btn-primary w-full" type="submit">
          {mode === "form"
            ? "Get plan recommendations"
            : "Ask AI agent for plans"}
        </button>
      </form>
    </aside>
  );
}

function Field({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <label className="block text-xs text-slate-600 mb-1">{label}</label>
      {children}
    </div>
  );
}
