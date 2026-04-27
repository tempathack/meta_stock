import { createBrowserRouter, Navigate, RouterProvider } from "react-router-dom";
import { Shell } from "./shell";
import { LiveDataPage } from "../pages/live/LiveDataPage";

const router = createBrowserRouter([
  {
    path: "/",
    element: (
      <Shell>
        <Navigate to="/live" replace />
      </Shell>
    ),
  },
  {
    path: "/live",
    element: (
      <Shell>
        <LiveDataPage />
      </Shell>
    ),
  },
]);

export function AppRouter() {
  return <RouterProvider router={router} />;
}
