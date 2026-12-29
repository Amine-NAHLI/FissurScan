import { useEffect, useState } from "react";
import HomePage from "./pages/HomePage.jsx";
import TestDashboard from "./pages/TestDashboard.jsx";

function readRoute() {
  return window.location.hash === "#/app" ? "app" : "home";
}

export default function App() {
  const [route, setRoute] = useState(readRoute);

  useEffect(() => {
    const onHashChange = () => setRoute(readRoute());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  if (route === "app") {
    return <TestDashboard />;
  }

  return (
    <HomePage
      onOpenApp={() => {
        window.location.hash = "#/app";
      }}
    />
  );
}
