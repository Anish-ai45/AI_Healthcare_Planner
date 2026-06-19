const API_BASE = (import.meta as any).env?.VITE_API_BASE || "";

// persist a session id in localStorage so FastAPI can keep a profile
export function getSessionId(){
  const KEY = "aihp.session_id";
  let v = localStorage.getItem(KEY);
  if(!v){
    v = crypto.randomUUID();
    localStorage.setItem(KEY, v);
  }
  return v;
}

export async function fetchPlans(message: string){
  const session_id = getSessionId();
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id })
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
