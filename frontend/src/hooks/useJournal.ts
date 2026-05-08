import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  getTrades,
  addTrade,
  closeTrade,
  deleteTrade,
  getNotes,
  addNote,
  deleteNote,
  type AddTradeParams,
} from "../api/journal";

export function useJournal() {
  const queryClient = useQueryClient();
  const tradesQuery = useQuery({
    queryKey: ["journal-trades"],
    queryFn: getTrades,
    retry: false,
  });

  const addMutation = useMutation({
    mutationFn: addTrade,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["journal-trades"] }),
  });
  const closeMutation = useMutation({
    mutationFn: ({
      tradeId,
      exit_price,
      exit_value,
      exit_date,
    }: {
      tradeId: string;
      exit_price: number;
      exit_value: number;
      exit_date: string;
    }) => closeTrade(tradeId, exit_price, exit_value, exit_date),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["journal-trades"] }),
  });
  const deleteMutation = useMutation({
    mutationFn: deleteTrade,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["journal-trades"] }),
  });

  return {
    trades: tradesQuery.data,
    isLoading: tradesQuery.isLoading,
    error: tradesQuery.error,
    refetch: tradesQuery.refetch,
    addTrade: (params: AddTradeParams) => addMutation.mutateAsync(params),
    closeTrade: (tradeId: string, exit_price: number, exit_value: number, exit_date: string) =>
      closeMutation.mutateAsync({ tradeId, exit_price, exit_value, exit_date }),
    deleteTrade: (tradeId: string) => deleteMutation.mutateAsync(tradeId),
  };
}

export function useNotes(tradeId: string | null) {
  const queryClient = useQueryClient();
  const notesQuery = useQuery({
    queryKey: ["notes", tradeId],
    queryFn: () => (tradeId ? getNotes(tradeId) : Promise.resolve({ notes: [] })),
    enabled: !!tradeId,
    retry: false,
  });
  const addMutation = useMutation({
    mutationFn: ({ tradeId, note }: { tradeId: string; note: string }) => addNote(tradeId, note),
    onSuccess: (_: unknown, variables: { tradeId: string; note: string }) =>
      queryClient.invalidateQueries({ queryKey: ["notes", variables.tradeId] }),
  });
  const deleteMutation = useMutation({
    mutationFn: deleteNote,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["notes", tradeId] }),
  });
  return {
    notes: notesQuery.data?.notes ?? [],
    isLoading: notesQuery.isLoading,
    addNote: (note: string) => tradeId && addMutation.mutateAsync({ tradeId, note }),
    deleteNote: deleteMutation.mutateAsync,
  };
}
