"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { getErrorMessage } from "@/services/api/error-handler";
import { ideaService } from "@/services/idea.service";
import type { IdeaCreateRequest, IdeaListFilters, IdeaUpdateRequest } from "@/types/idea";

export const IDEA_QUERY_KEYS = {
  all: ["ideas"] as const,
  list: (filters: IdeaListFilters) => ["ideas", "list", filters] as const,
  detail: (id: string) => ["ideas", "detail", id] as const,
};

export function useIdeas(filters: IdeaListFilters = {}) {
  return useQuery({
    queryKey: IDEA_QUERY_KEYS.list(filters),
    queryFn: () => ideaService.getIdeas(filters),
  });
}

export function useIdea(ideaId: string) {
  return useQuery({
    queryKey: IDEA_QUERY_KEYS.detail(ideaId),
    queryFn: () => ideaService.getIdeaById(ideaId),
    enabled: Boolean(ideaId),
  });
}

export function useCreateIdea() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: IdeaCreateRequest) => ideaService.createIdea(payload),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: IDEA_QUERY_KEYS.all });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success(
        created.status === "DRAFT"
          ? `Draft ${created.idea_code} saved`
          : `Idea ${created.idea_code} submitted successfully`
      );
    },
    onError: (err) => {
      toast.error(getErrorMessage(err));
    },
  });
}

export function useSubmitDraft() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (ideaId: string) => ideaService.submitDraft(ideaId),
    onSuccess: (submitted) => {
      queryClient.setQueryData(IDEA_QUERY_KEYS.detail(submitted.id), submitted);
      queryClient.invalidateQueries({ queryKey: IDEA_QUERY_KEYS.all });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success(`Idea ${submitted.idea_code} submitted successfully`);
    },
    onError: (err) => {
      toast.error(getErrorMessage(err));
    },
  });
}

export function useUpdateIdea(ideaId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: IdeaUpdateRequest) => ideaService.updateIdea(ideaId, payload),
    onSuccess: (updated) => {
      queryClient.setQueryData(IDEA_QUERY_KEYS.detail(ideaId), updated);
      queryClient.invalidateQueries({ queryKey: IDEA_QUERY_KEYS.all });
      toast.success("Idea updated successfully");
    },
    onError: (err) => {
      toast.error(getErrorMessage(err));
    },
  });
}

export function useDeleteIdea() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (ideaId: string) => ideaService.deleteIdea(ideaId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: IDEA_QUERY_KEYS.all });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Idea removed successfully");
    },
    onError: (err) => {
      toast.error(getErrorMessage(err));
    },
  });
}
