import { Route, Routes } from "react-router";
import Layout from "./components/Layout";
import Landing from "./pages/Landing";
import Placeholder from "./pages/Placeholder";

/** Routes from specification section 17. Pages are filled in by later stages. */
const PLACEHOLDERS = [
  { path: "/analyse", title: "Analyse" },
  { path: "/jobs/:id", title: "Progress" },
  { path: "/results/:id", title: "Results" },
  { path: "/history", title: "History" },
  { path: "/login", title: "Sign in" },
  { path: "/register", title: "Create account" },
  { path: "/about", title: "About" },
  { path: "/privacy", title: "Privacy" },
  { path: "/admin", title: "Admin" },
];

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Landing />} />
        {PLACEHOLDERS.map(({ path, title }) => (
          <Route key={path} path={path} element={<Placeholder title={title} />} />
        ))}
        <Route path="*" element={<Placeholder title="Page not found" missing />} />
      </Route>
    </Routes>
  );
}
