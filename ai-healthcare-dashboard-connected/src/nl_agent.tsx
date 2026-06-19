import { useState } from "react";

export default function NLAgent() {
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [parsed, setParsed] = useState<any>(null);
  const [profile, setProfile] = useState<any>(null);
  const [plans, setPlans] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const sendMessage = async () => {
    setLoading(true);
    setError(null);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });

      const data = await res.json();
      if (!res.ok) {
        setError(data.detail || "Error");
      } else {
        setParsed(data.parsed_profile);
        setProfile(data.user_profile);
        setPlans(data.top_plans);
        setMsg(data.message);
      }
    } catch (err: any) {
      setError(err.message || "Network error");
    }

    setLoading(false);
  };

  return (
    <div className="p-6 max-w-4xl mx-auto text-gray-900">
      <h1 className="text-2xl font-bold mb-3">AI Healthcare NL Agent</h1>
      <p className="text-gray-600 mb-4">
        Type in natural language (e.g., “I’m 32 male in 72801 with neck pain.
        Prefer Silver under $400 and dental.”)
      </p>

      <textarea
        className="w-full border rounded-lg p-3 min-h-[120px]"
        placeholder="Describe your healthcare needs..."
        value={text}
        onChange={(e) => setText(e.target.value)}
      />

      <button
        onClick={sendMessage}
        disabled={loading || !text.trim()}
        className="bg-blue-600 text-white px-4 py-2 rounded-lg mt-3 disabled:opacity-50"
      >
        {loading ? "Thinking..." : "Ask AI"}
      </button>

      {error && <div className="text-red-600 mt-3">{error}</div>}
      {msg && <div className="text-green-700 mt-3">{msg}</div>}

      {/* Parsed result */}
      {parsed && (
        <div className="mt-6 bg-gray-100 p-4 rounded-lg">
          <h2 className="font-semibold">Parsed (this message)</h2>
          <pre className="text-sm">{JSON.stringify(parsed, null, 2)}</pre>
        </div>
      )}

      {/* Merged profile */}
      {profile && (
        <div className="mt-6 bg-gray-100 p-4 rounded-lg">
          <h2 className="font-semibold">Merged User Profile</h2>
          <pre className="text-sm">{JSON.stringify(profile, null, 2)}</pre>
        </div>
      )}

      {/* Recommended plans */}
      {plans && (
        <div className="mt-6 bg-gray-100 p-4 rounded-lg">
          <h2 className="font-semibold">Recommended Plans</h2>
          <pre className="text-sm">{JSON.stringify(plans, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}
