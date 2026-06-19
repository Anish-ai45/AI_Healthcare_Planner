export type Plan = {
  plan_id?: string;
  name?: string;
  monthly_premium?: number;
  deductible?: number;
  oop_max?: number;
  provider?: string;
  metal?: string;
  highlights?: string[];
  score?: number;
};

export type PlannerResponse = {
  // 🔹 The AI agent's merged session profile
  user_profile?: Record<string, any>;

  // 🔹 The AI agent's parsed profile (this message only)
  parsed_profile?: Record<string, any>;

  // 🔹 Recommended plans
  top_plans?: Plan[];

  // 🔹 Explanation block from backend
  explanation?: {
    why_top?: string[];
    tradeoffs?: string[];
    assumptions?: string[];
  };

  // 🔹 LLM-generated friendly text message
  message?: string;

  // (Optional catch-all)
  [key: string]: any;
};
