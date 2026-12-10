import type { IdeaStatus } from "./idea";

export type RelationshipType =
  | "POTENTIAL_DUPLICATE"
  | "OVERLAPPING"
  | "RELATED"
  | "DUPLICATE_OF"
  | "MERGED_INTO";

export interface RelatedIdeaBrief {
  id: string;
  idea_code: string;
  title: string;
  department: string;
  status: IdeaStatus;
}

export interface IdeaRelationship {
  id: string;
  source_idea_id: string;
  target_idea_id: string;
  relationship_type: RelationshipType;
  similarity_score: number | null;
  explanation: string | null;
  created_by: string | null;
  created_at: string;
  target_idea: RelatedIdeaBrief | null;
  source_idea: RelatedIdeaBrief | null;
}

export interface SimilarIdeaMatch {
  idea_id: string;
  idea_code: string;
  title: string;
  department: string;
  status: IdeaStatus;
  similarity_score: number;
  classification: string;
  overlap_explanation: string | null;
  /** False when the match is an idea the user may not open; title and details are withheld. */
  can_view?: boolean;
}

export interface DuplicateDetectionResult {
  idea_id: string;
  matches: SimilarIdeaMatch[];
  existing_relationships: IdeaRelationship[];
}

export interface CreateRelationshipRequest {
  target_idea_id: string;
  relationship_type: RelationshipType;
  explanation?: string;
}

export interface MergeIdeaRequest {
  target_idea_id: string;
  reason: string;
}

export interface PreSubmitDuplicateCheckRequest {
  title: string;
  description: string;
  department?: string;
  expected_impact?: string;
}

export interface PreSubmitDuplicateCheckResponse {
  matches: SimilarIdeaMatch[];
  has_potential_duplicates: boolean;
}
