import { useEffect, useMemo, useState } from "react";
import "./PlanningBoard.css";

const NIVEAU_COLORS = {
  faible: "#2f6f4e",
  moderee: "#a16207",
  elevee: "#c2410c",
  critique_alerte: "#9f1239",
};

function markerColor(niveau) {
  return NIVEAU_COLORS[niveau] || "#4b5c73";
}

async function readJson(url) {
  const res = await fetch(url);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = body.detail || `HTTP ${res.status}`;
    throw new Error(typeof detail === "string" ? detail : "Planning injoignable.");
  }
  return res.json();
}

export default function PlanningBoard() {
  const [ouvrages, setOuvrages] = useState([]);
  const [priorite, setPriorite] = useState("");
  const [dateVisite, setDateVisite] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams();
    if (priorite) params.set("priorite", priorite);
    if (dateVisite) params.set("date", dateVisite);
    const query = params.toString();
    const load = () => {
      setLoading(true);
      readJson(`/api/ouvrages${query ? `?${query}` : ""}`)
        .then((payload) => {
          setOuvrages(payload.ouvrages || []);
          setError("");
        })
        .catch((err) => {
          setOuvrages([]);
          setError(err.message || "Impossible de charger la carte fictive.");
        })
        .finally(() => setLoading(false));
    };
    load();
    window.addEventListener("fissurscan:planning-updated", load);
    return () => window.removeEventListener("fissurscan:planning-updated", load);
  }, [priorite, dateVisite]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      return undefined;
    }
    let cancelled = false;
    const load = () => {
      readJson(`/api/history/${selectedId}`)
        .then((payload) => {
          if (!cancelled) setDetail(payload);
        })
        .catch((err) => {
          if (!cancelled) {
            setDetail(null);
            setError(err.message || "Historique indisponible.");
          }
        });
    };
    load();
    window.addEventListener("fissurscan:planning-updated", load);
    return () => {
      cancelled = true;
      window.removeEventListener("fissurscan:planning-updated", load);
    };
  }, [selectedId]);

  const selected = useMemo(
    () => ouvrages.find((row) => row.id === selectedId) || null,
    [ouvrages, selectedId],
  );

  return (
    <section className="planning-board" aria-labelledby="planning-title">
      <h2 id="planning-title">4. Priorité et planning</h2>
      <p>
        Carte schématique des 30 ouvrages fictifs. Un clic ouvre l&apos;historique et le
        planning proposé. Validation ingénieur requise, jamais de statut « sûr ».
      </p>
      <div className="planning-banner">
        Coordonnées fictives uniquement (C12). Aucune tuile de carte réelle.
      </div>
      {error ? (
        <div className="planning-banner error" role="alert">
          {error}
        </div>
      ) : null}

      <div className="planning-filters">
        <label>
          Priorité
          <select value={priorite} onChange={(event) => setPriorite(event.target.value)}>
            <option value="">Toutes</option>
            <option value="faible">Faible</option>
            <option value="moderee">Modérée</option>
            <option value="elevee">Élevée</option>
            <option value="critique_alerte">Critique</option>
          </select>
        </label>
        <label>
          Date de visite
          <input
            type="date"
            value={dateVisite}
            onChange={(event) => setDateVisite(event.target.value)}
          />
        </label>
      </div>

      <div className="planning-map" role="group" aria-label="Plan schématique des ouvrages fictifs">
        {ouvrages.map((row) => (
          <button
            key={row.id}
            type="button"
            className="planning-marker"
            style={{
              left: `${Number(row.x_fictif) / 10}%`,
              top: `${Number(row.y_fictif) / 10}%`,
              background: markerColor(row.priorite_niveau),
            }}
            aria-pressed={selectedId === row.id}
            aria-label={`${row.id}, ${row.label}, priorité ${row.priorite_niveau || "non renseignée"}`}
            onClick={() => setSelectedId(row.id)}
          >
            {row.id}
          </button>
        ))}
      </div>

      <ul className="planning-legend">
        <li>
          <span style={{ background: NIVEAU_COLORS.faible }} />
          Faible
        </li>
        <li>
          <span style={{ background: NIVEAU_COLORS.moderee }} />
          Modérée
        </li>
        <li>
          <span style={{ background: NIVEAU_COLORS.elevee }} />
          Élevée
        </li>
        <li>
          <span style={{ background: NIVEAU_COLORS.critique_alerte }} />
          Critique
        </li>
        <li>
          <span style={{ background: "#4b5c73" }} />
          Non renseignée
        </li>
      </ul>

      <div className="planning-detail">
        {loading ? <p className="planning-empty">Chargement de la carte…</p> : null}
        {!loading && ouvrages.length === 0 ? (
          <p className="planning-empty">Aucun ouvrage pour ces filtres.</p>
        ) : null}
        {selected ? (
          <>
            <h3>
              {selected.id} — {selected.label}
            </h3>
            <p>
              Type {selected.type}. Dernière inspection {selected.derniere_inspection_date}.
              Priorité {selected.priorite_niveau || "non renseignée"}. Visite proposée{" "}
              {selected.date_proposee || "aucune"}.
            </p>
            <h3>Historique</h3>
            {detail?.historique?.length ? (
              <ul>
                {detail.historique.map((item) => (
                  <li key={item.id}>
                    {item.created_at} — {item.resume}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="planning-empty">Aucun historique pour cet ouvrage.</p>
            )}
            <h3>Planning</h3>
            {detail?.planning?.length ? (
              <ul>
                {detail.planning.map((item) => (
                  <li key={item.id}>
                    {item.date_proposee} — {item.statut} ({item.priorite_niveau}), validation ingénieur requise
                  </li>
                ))}
              </ul>
            ) : (
              <p className="planning-empty">Aucune visite planifiée.</p>
            )}
          </>
        ) : (
          <p className="planning-empty">Sélectionnez un ouvrage sur la carte.</p>
        )}
      </div>
    </section>
  );
}
