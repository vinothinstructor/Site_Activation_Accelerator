export interface RankedSite {
  site_id: string;
  name: string;
  country: string;
  city: string;
  principal_investigator: string;
  therapeutic_areas: string[];
  past_trial_count: number;
  avg_enrollment_performance: number;
  avg_screen_failure_rate: number;
  regulatory_complexity_score: number;
  avacare_network_member: boolean;
  rank: number;
  score: number;
  reasoning: string;
}

export interface SiteSelectionResult {
  ranked_sites: RankedSite[];
  total_candidates_evaluated: number;
  evaluation_time_ms: number;
  country_distribution: Record<string, number>;
  therapeutic_area_detected: string;
}

export interface ActivationRequest {
  protocol_synopsis: string;
  target_countries: string[];
}

export interface HealthResponse {
  status: string;
  llm_mode: string;
}

export interface ActivationStartResponse {
  activation_id: string;
  ws_url: string;
}
