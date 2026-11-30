import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { AuthGate } from "./AuthGate";
import { StoreProvider } from "./workspace/store";
import { WorkspaceApp } from "./workspace/WorkspaceApp";

const queryClient = new QueryClient();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <AuthGate>
        <StoreProvider>
          <WorkspaceApp />
        </StoreProvider>
      </AuthGate>
    </QueryClientProvider>
  </StrictMode>,
);
