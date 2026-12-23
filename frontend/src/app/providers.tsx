import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LazyMotion, MotionConfig } from "motion/react";
import { useState, type ReactNode } from "react";
import { loadMotionFeatures, spring } from "../lib/motion";

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(
    () => new QueryClient({ defaultOptions: { queries: { staleTime: 30_000, retry: 1 } } }),
  );
  return (
    <QueryClientProvider client={client}>
      {/* The animation code arrives after the first render, so it doesn't hold up the page.
          strict: only the small m components may be used, never the full motion ones.
          "user": when the system asks for less motion, things fade instead of moving. */}
      <LazyMotion features={loadMotionFeatures} strict>
        <MotionConfig reducedMotion="user" transition={spring.smooth}>
          {children}
        </MotionConfig>
      </LazyMotion>
    </QueryClientProvider>
  );
}
