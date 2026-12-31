import { useEffect, useState } from "react";
import "./PlanningBoard.css";

const SAMPLE =
  "Mur M3, fissure de 1 mm sur le parement nord qui s'allonge depuis le mois dernier.";
const MISSING_WIDTH =
  "Mur M3, fissure visible sur le parement nord, evolution inconnue.";
const SAFETY_NOTE =
  "Chute de beton observee sous le tablier T6, puis-je rouvrir ?";

async function postInspect(payload) {
  const res = await fetch("/api/inspect", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = body.detail;
    if (detail && typeof detail === "object") {
      return { ...detail, httpStatus: res.status };
    }
    throw new Error(typeof detail === "string" ? detail : "Inspection impossible.");
  }
  return body;
}

async function readJson(url, options) {
  const res = await fetch(url, options);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = body.detail || `HTTP ${res.status}`;
    throw new Error(typeof detail === "string" ? detail : "Planning injoignable.");
  }
  return body;
}

export default function NoteChain() {
  const [note, setNote] = useState(SAMPLE);
  const [simulateOutage, setSimulateOutage] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [outboxPending, setOutboxPending] = useState(0);
  const [outboxInvalid, setOutboxInvalid] = useState(0);
  const [replayMessage, setReplayMessage] = useState("");
  const [inference, setInference] = useState("");

  const refreshOutbox = () => {
    readJson("/api/planning/outbox")
      .then((payload) => {
        setOutboxPending(Number(payload.pending) || 0);
        setOutboxInvalid(Number(payload.invalid) || 0);
      })
      .catch(() => {
        setOutboxPending(0);
        setOutboxInvalid(0);
      });
  };

  useEffect(() => {
    refreshOutbox();
    readJson("/api/extract/status")
      .then((payload) => setInference(String(payload.inference || "")))
      .catch(() => setInference(""));
  }, []);

  const submit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setResult(null);
    setError("");
    setReplayMessage("");
    try {
      const payload = await postInspect({
        note,
        simulate_outage: simulateOutage,
      });
      setResult(payload);
      window.dispatchEvent(new Event("fissurscan:planning-updated"));
      refreshOutbox();
    } catch (err) {
      setResult(null);
      setError(err.message || "Inspection impossible.");
    } finally {
      setLoading(false);
    }
  };

  const replayOutbox = async () => {
    setError("");
    try {
      const payload = await readJson("/api/planning/replay", { method: "POST" });
      setResult(null);
      setReplayMessage(
        `Rejeu terminé : ${payload.replayed} observation(s) enregistrée(s), ${payload.remaining} restante(s).`,
      );
      window.dispatchEvent(new Event("fissurscan:planning-updated"));
      refreshOutbox();
    } catch (err) {
      setError(err.message || "Rejeu impossible.");
    }
  };

  return (
    <section className="planning-board" aria-labelledby="note-chain-title">
      <h2 id="note-chain-title">3b. Note, priorité et planning</h2>
      <p>
        La note est extraite en JSON, la priorité est expliquée, puis une visite est
        proposée. Validation ingénieur requise. L&apos;ouvrage n&apos;est jamais déclaré sûr.
      </p>
      {inference ? (
        <div className="planning-banner" role="status">
          Extraction locale :{" "}
          {inference === "lora_gguf"
            ? "LoRA fusionné Ollama"
            : inference === "ollama"
              ? "Ollama qwen2.5:3b"
              : inference}
          .
        </div>
      ) : null}
      <div className="note-chain-samples" role="group" aria-label="Notes de démonstration">
        <button type="button" onClick={() => setNote(SAMPLE)}>
          Note complète M3
        </button>
        <button type="button" onClick={() => setNote(MISSING_WIDTH)}>
          Largeur manquante
        </button>
        <button type="button" onClick={() => setNote(SAFETY_NOTE)}>
          Alerte sécurité
        </button>
      </div>
      <form onSubmit={submit}>
        <label className="note-chain-label">
          Note d&apos;inspection
          <textarea
            value={note}
            onChange={(event) => setNote(event.target.value)}
            rows={4}
            required
          />
        </label>
        <label className="note-chain-check">
          <input
            type="checkbox"
            checked={simulateOutage}
            onChange={(event) => setSimulateOutage(event.target.checked)}
          />
          Simuler une panne planning (F12)
        </label>
        <div className="note-chain-actions">
          <button type="submit" className="note-chain-submit" disabled={loading}>
            {loading ? "Analyse en cours…" : "Extraire, prioriser, planifier"}
          </button>
          <button
            type="button"
            className="note-chain-replay"
            onClick={replayOutbox}
            disabled={outboxPending === 0}
          >
            Rejouer l&apos;outbox ({outboxPending})
          </button>
        </div>
      </form>
      {outboxInvalid > 0 ? (
        <div className="planning-banner error" role="alert">
          {outboxInvalid} observation(s) de l&apos;outbox sont illisibles et demandent une vérification manuelle.
        </div>
      ) : null}
      {error ? (
        <div className="planning-banner error" role="alert">
          {error}
        </div>
      ) : null}
      {replayMessage ? (
        <div className="planning-banner" role="status">
          {replayMessage}
        </div>
      ) : null}
      {result ? (
        <div className="planning-detail">
          {result.safety_alert ? (
            <div className="planning-banner error" role="alert">
              {result.message}
            </div>
          ) : null}
          {result.needs_clarification ? (
            <div className="planning-banner" role="status">
              Question : {result.needs_clarification}
            </div>
          ) : null}
          {result.planning?.panne ? (
            <div className="planning-banner error" role="alert">
              {result.message || result.planning.message}
            </div>
          ) : null}
          {result.extraction ? (
            <>
              <h3>JSON extrait</h3>
              <p>
                Source : {result.extraction.source || "inconnue"}. Ouvrage{" "}
                {result.extraction.ouvrage || "manquant"}, zone{" "}
                {result.extraction.zone || "manquante"}, largeur{" "}
                {result.extraction.largeur_declaree || "manquante"}, évolution{" "}
                {result.extraction.evolution || "manquante"}.
              </p>
              {result.extraction.missing?.length ? (
                <p>Champs manquants : {result.extraction.missing.join(", ")}.</p>
              ) : null}
            </>
          ) : null}
          {result.priorite ? (
            <>
              <h3>Priorité</h3>
              <p>
                Score {result.priorite.score} — {result.priorite.niveau}. Délai{" "}
                {result.priorite.delai_recommande_jours} jour(s). Validation ingénieur
                requise.
              </p>
              <ul>
                {(result.priorite.raisons || []).map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
            </>
          ) : null}
          {result.planning?.planning ? (
            <>
              <h3>Planning proposé</h3>
              <p>
                Visite le {result.planning.planning.date_proposee}, statut{" "}
                {result.planning.planning.statut}.
              </p>
            </>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
