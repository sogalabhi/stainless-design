import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";

/** Table 5.1 grades: the one query the shell needs. Result queries (tension, compression, bending, combined, summary) join in M2 and M3. */
export function useGrades() {
  return useQuery({ queryKey: ["grades"], queryFn: () => api.grades(), staleTime: Infinity });
}
