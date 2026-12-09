export interface IdeaEvaluation {
  id: string;
  idea_id: string;
  evaluated_by: string | null;
  feasibility_score: number;
  business_impact_score: number;
  cost_effort_score: number;
  strategic_alignment_score: number;
  overall_score: number;
  feasibility_rationale: string;
  business_impact_rationale: string;
  cost_effort_rationale: string;
  strategic_alignment_rationale: string;
  strengths: string[];
  weaknesses: string[];
  risks: string[];
  missing_information: string[];
  weights_used: Record<string, number>;
  ai_model: string;
  prompt_version: string;
  created_at: string;
}

export interface ImprovementSuggestion {
  id: string;
  idea_id: string;
  generated_by: string | null;
  mvp_recommendations: string[];
  scope_reduction_suggestions: string[];
  technical_improvements: string[];
  potential_risks: string[];
  edge_cases: string[];
  missing_requirements: string[];
  success_metrics: string[];
  suggested_implementation_approach: string;
  ai_model: string;
  prompt_version: string;
  created_at: string;
}
