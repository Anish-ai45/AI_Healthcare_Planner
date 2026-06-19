export default function Header(){
  return (
    <div className="bg-gradient-to-r from-indigo-600 to-violet-600 text-white">
      <header className="mx-auto max-w-7xl px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="h-8 w-8 rounded-xl bg-white/20 grid place-items-center font-bold">AI</div>
          <h1 className="text-lg font-semibold tracking-tight">Healthcare Planner</h1>
        </div>
        <div className="text-xs opacity-90">
          Backend: <code className="opacity-100">/chat</code> • set <code>VITE_API_BASE</code> to override
        </div>
      </header>
    </div>
  );
}
