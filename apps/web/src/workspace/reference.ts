import { useQuery } from "@tanstack/react-query";
import { useMemo } from "react";
import { api } from "../api/client";
import { deformationRequest } from "../lib/geometry";
import { materialInput } from "../lib/material";
import { exampleInputs, findExample } from "../projects/examples";
import { buildRequest } from "./requests";
import type { Inputs } from "./model";

/** The example the home page's story is about: the paper's rolled I in grade 1.4301. */
export const REFERENCE_EXAMPLE = "rolled-i";

export type Reference = ReturnType<typeof useReference>;

/**
 * The engine's answers for the reference section, for the story on the home page: the material curve, the three
 * resistances and the base curve of compression. The request bodies are built exactly as the workspace builds them
 * for a project of this example, so the answers are the ones the workspace would show.
 */
export function useReference() {
  const example = findExample(REFERENCE_EXAMPLE);
  const inputs: Inputs | null = useMemo(() => (example ? exampleInputs(example) : null), [example]);
  const requests = useMemo(() => {
    if (!inputs) return null;
    const material = materialInput(inputs.material);
    const tension = buildRequest(inputs, "tension");
    const compression = buildRequest(inputs, "compression");
    const bending = buildRequest(inputs, "bending");
    const baseBody = material ? deformationRequest(material, inputs.deformation) : null;
    return { material, tension, compression, bending, baseBody };
  }, [inputs]);
  const common = { staleTime: Infinity, retry: false } as const;

  const material = useQuery({
    queryKey: ["reference", "material-model", requests?.material],
    queryFn: ({ signal }) => api.materialModel({ material: requests!.material!, graph_view: "true_scale" }, signal),
    enabled: requests?.material != null,
    ...common,
  });
  const tension = useQuery({
    queryKey: ["reference", "tension", requests?.tension],
    queryFn: ({ signal }) => api.tension((requests!.tension as { body: Parameters<typeof api.tension>[0] }).body, signal),
    enabled: requests?.tension != null,
    ...common,
  });
  const compression = useQuery({
    queryKey: ["reference", "compression", requests?.compression],
    queryFn: ({ signal }) => api.compression((requests!.compression as { body: Parameters<typeof api.compression>[0] }).body, signal),
    enabled: requests?.compression != null,
    ...common,
  });
  const bending = useQuery({
    queryKey: ["reference", "bending", requests?.bending],
    queryFn: ({ signal }) => api.bending((requests!.bending as { body: Parameters<typeof api.bending>[0] }).body, signal),
    enabled: requests?.bending != null,
    ...common,
  });
  // the base curve of compression (B.6, B.7) with this section's point
  const base = useQuery({
    queryKey: ["reference", "deformation", requests?.baseBody],
    queryFn: ({ signal }) => api.deformationCapacity(requests!.baseBody!, signal),
    enabled: requests?.baseBody != null,
    ...common,
  });
  const all = [material, tension, compression, bending, base];
  const error = all.find((q) => q.isError)?.error ?? null;
  const loading = error === null && all.some((q) => q.isPending);
  return { example, material, tension, compression, bending, base, loading, error: error as Error | null };
}
