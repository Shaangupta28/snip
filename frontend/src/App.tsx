import { Suspense, lazy } from "react";
import { Navigate, Outlet, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import NotFound from "./pages/NotFound";

// The chart library is large, so it is only downloaded when someone opens a link's stats.
const LinkDetail = lazy(() => import("./pages/LinkDetail"));

/** Shows the page only to logged-in users; everyone else is sent to the login page. */
function RequireLogin() {
  const { username, loading } = useAuth();
  if (loading) return <p className="p-10 text-muted">Loading…</p>;
  if (!username) return <Navigate to="/login" replace />;
  return (
    <Layout>
      <Suspense fallback={<p className="text-muted">Loading…</p>}><Outlet /></Suspense>
    </Layout>
  );
}

export default function App() {
  const { username, loading } = useAuth();
  return (
    <Routes>
      <Route path="/" element={loading ? null : <Navigate to={username ? "/dashboard" : "/login"} replace />} />
      <Route path="/login" element={<Login />} />
      <Route element={<RequireLogin />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/dashboard/links/:id" element={<LinkDetail />} />
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
