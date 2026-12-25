import type { Lang } from './i18n'

export type User = { id: string; handle: string; synthetic: boolean }
export type Profile = {
  language: Lang; region: string; setting: string; skills: string; experience: string; capital: string;
  interests: string; resources: string; weekly_hours: number; constraints: string;
}
export type Opportunity = { name: string; fit: string; assumptions: string[]; resources: string[]; risks: string[]; next_step: string }
export type Venture = { id: string; name: string; context: Partial<Opportunity> }
export type Saved = { id: string; created_at: string }
export type Case = { units: number; price: string; per_unit: string; fixed: string; origin: string }
export const cases = ['pessimistic', 'realistic', 'optimistic'] as const
export type CaseName = typeof cases[number]
export type FinanceInput = Record<CaseName, Case> & {
  startup: { label: string; amount: string }[]; capital: string; financing: string; monthly_debt_payment: string;
  months: number; origin: string;
}
export type Scenario = {
  revenue: string; variable_cost: string; contribution_per_unit: string; total_contribution: string;
  operating_profit: string; break_even_units: number | null; break_even_revenue: string | null;
  net_monthly_cash_flow: string; closing_cash: string; cash_forecast: { month: number; closing: string }[];
}
export type Finance = Partial<Saved> & { inputs: FinanceInput; results: {
  startup_requirement: string; unfunded_startup: string; cash_after_startup: string; scenarios: Record<CaseName, Scenario>;
} }
export type Experiment = Saved & {
  hypothesis: string; experiment: string; resources: string; days: number; success_criterion: string; expected_learning: string;
}
export type Observation = Saved & { result: string; experiment_id: string | null; reached_criterion: boolean | null }
export type Artifact = Saved & { kind: string; title: string; sections: string[]; origin: string; projection?: Record<string, string> }
export type Task = Saved & { day: number; title: string; action: string; completed: boolean; phase: string; milestone: boolean }
export type Roadmap = Saved & { change_summary: string; tasks: Task[] }
export type Transaction = Saved & { kind: string; amount: string; label: string }
export type Assessment = Saved & { scheme_id: string; status: string; missing: string[]; conditions: {
  field: string; explanation: string; evidence_id: string; outcome: string;
}[] }
export type Scheme = {
  id: string; name: string; aliases: Record<Lang, string[]>; authority: string; geography: string; category: string;
  benefit: string; documents: string[]; procedure: string; availability: string; operational: string; verified_on: string;
  application_url: string | null; evidence: { id: string; url: string; summary: string }[];
  rules: { field: string; explanation: string; evidence_id: string }[];
}
export type Workspace = {
  venture: Venture; finance: Finance[]; experiments: Experiment[]; observations: Observation[]; assessments: Assessment[];
  artifacts: Artifact[]; roadmaps: Roadmap[]; transactions: Transaction[]; totals: { sales: string; expenses: string };
}
export type Flow = { id: string; workflow: string; status: string; result: {
  profile?: Profile; question?: string; items?: Opportunity[]; answer?: string; change_summary?: string; tasks?: Task[];
  customers?: string[]; customer_needs?: string[]; pricing_assumptions?: string[]; distribution_assumptions?: string[];
  risks?: string[]; competitive_questions?: string[]; experiments?: Experiment[]; previous_roadmap_id?: string;
} }
