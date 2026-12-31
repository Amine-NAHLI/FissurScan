import { useEffect, useState } from "react";
import { fetchHealth } from "../api/client.js";
import UploadInspect from "../components/UploadInspect.jsx";
import VisionResult from "../components/VisionResult.jsx";
import AgentChat from "../components/AgentChat.jsx";
import ValidationLog from "../components/ValidationLog.jsx";
import NoteChain from "../components/NoteChain.jsx";
import PlanningBoard from "../components/PlanningBoard.jsx";

export default function TestDashboard() {
  const [health, setHealth] = useState(null);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch(() => setHealth({ status: "offline" }));
  }, []);

  return (
    <main style={{ maxWidth: 1100, margin: "0 auto", padding: "24px", fontFamily: "system-ui, sans-serif" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <div>
          <p style={{ margin: 0 }}>
            <a href="#/" style={{ color: "#17181A" }}>
              ← Accueil
            </a>
          </p>
          <h1 style={{ margin: "8px 0 0" }}>FissurScan</h1>
          <p style={{ margin: "4px 0 0", color: "#555" }}>
            Assistant d'aide à l'inspection du béton (ne remplace pas l'expertise officielle d'un ingénieur).
          </p>
        </div>
        <span>API: {health ? (health.status === "ok" ? "Connectée" : "Hors ligne") : "Chargement..."}</span>
      </header>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        <UploadInspect />
        <VisionResult />
        <AgentChat />
      </div>
      <div style={{ marginTop: 16 }}>
        <NoteChain />
      </div>
      <div style={{ marginTop: 16 }}>
        <PlanningBoard />
      </div>
      <div style={{ marginTop: 16 }}>
        <ValidationLog />
      </div>
    </main>
  );
}
