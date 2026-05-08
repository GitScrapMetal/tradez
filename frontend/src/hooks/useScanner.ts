import { useMutation, useQueryClient } from "@tanstack/react-query";
import { runScan, type ScanRunParams } from "../api/scan";

export function useScanner() {
  const queryClient = useQueryClient();
  const mutation = useMutation({
    mutationFn: (params: ScanRunParams) => runScan(params),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["scan"] });
    },
  });
  return {
    runScan: mutation.mutateAsync,
    isLoading: mutation.isPending,
    error: mutation.error,
    data: mutation.data,
  };
}
