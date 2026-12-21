import type { RouteObject } from "react-router";
import { AppShell } from "../components/layout/AppShell";
import { NotFoundPage } from "./NotFoundPage";
import { PlaceholderPage } from "./PlaceholderPage";

// Swap each placeholder for its page in src/features/ as the feature is built.
export const routes: RouteObject[] = [
  {
    element: <AppShell />,
    children: [
      { index: true, element: <PlaceholderPage page="home" /> },
      { path: "search", element: <PlaceholderPage page="search" /> },
      { path: "communities", element: <PlaceholderPage page="communities" /> },
      { path: "questions", element: <PlaceholderPage page="questions" /> },
      { path: "library", element: <PlaceholderPage page="library" /> },
      { path: "notifications", element: <PlaceholderPage page="notifications" /> },
      { path: "profile", element: <PlaceholderPage page="profile" /> },
      { path: "compose", element: <PlaceholderPage page="compose" /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];
