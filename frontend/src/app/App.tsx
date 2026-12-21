import { useEffect } from "react";
import { createBrowserRouter, RouterProvider } from "react-router";
import { initScoliaCursor } from "../lib/cursor.js";
import { Providers } from "./providers";
import { routes } from "./router";

const router = createBrowserRouter(routes);

export function App() {
  useEffect(() => initScoliaCursor(), []);
  return (
    <Providers>
      <RouterProvider router={router} />
    </Providers>
  );
}
