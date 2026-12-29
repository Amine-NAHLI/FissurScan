import { ArrowRight } from "lucide-react";
import { AnimatePresence, m, useReducedMotion } from "motion/react";
import { Button } from "@/components/ui/button";
import ConcretePhoto from "./ConcretePhoto.jsx";

export default function InspectionPanel({
  zone,
  previewUrl,
  previewNote,
  fileError,
  onOpenDossier,
  onNewPhoto,
}) {
  const reduced = useReducedMotion();
  const rows = [
    ["CONFIANCE", `${zone.confidence} % · lecture provisoire`],
    ["ÉTAT", zone.state],
    ["DOUTE", zone.doubt],
    ["ACTION", zone.action],
  ];

  return (
    <aside className="border border-rule bg-panel" aria-live="polite">
      <AnimatePresence mode="wait">
        <m.div
          key={`${zone.id}-${previewUrl ?? "demo"}`}
          initial={reduced ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={reduced ? { opacity: 1 } : { opacity: 0, y: -6 }}
          transition={{ duration: reduced ? 0 : 0.22 }}
        >
          <div className="border-b border-rule px-3 py-2">
            <p className="font-mono text-[10px] tracking-[0.14em] text-muted">
              ZONE SÉLECTIONNÉE — {zone.name.toUpperCase()}
            </p>
            <h2 className="mt-1 text-base font-semibold tracking-tight">{zone.panelTitle}</h2>
          </div>

          <div className="px-3 py-3">
            <div className="relative border border-rule bg-[#e7e1d4]">
              <div className="h-[108px] overflow-hidden">
                <ConcretePhoto
                  src={previewUrl}
                  alt={
                    previewUrl
                      ? "Aperçu local de la photo ajoutée, zone regardée encadrée"
                      : "Photo de démonstration de béton avec fissure probable"
                  }
                />
              </div>
              <div className="pointer-events-none absolute inset-[12%] border border-dashed border-cobalt" />
              <span className="absolute left-[13%] top-[14%] bg-panel px-1 font-mono text-[10px] tracking-[0.12em] text-cobalt">
                ZONE REGARDÉE
              </span>
            </div>

            {previewNote ? <p className="mt-2 text-xs leading-5 text-muted">{previewNote}</p> : null}
            {fileError ? <p className="mt-2 text-xs leading-5 text-vermilion">{fileError}</p> : null}

            <dl className="mt-3 divide-y divide-rule border-y border-rule">
              {rows.map(([label, value]) => (
                <div key={label} className="grid grid-cols-[6.5rem_1fr] gap-2 py-1.5">
                  <dt className="font-mono text-[10px] tracking-[0.12em] text-muted">{label}</dt>
                  <dd className="text-sm">{value}</dd>
                </div>
              ))}
            </dl>

            <div className="mt-3 flex flex-wrap items-center gap-3">
              <Button type="button" onClick={onOpenDossier}>
                Voir le dossier
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
              <button type="button" onClick={onNewPhoto} className="min-h-11 text-sm hover:text-cobalt">
                Nouvelle photo
              </button>
            </div>
          </div>
        </m.div>
      </AnimatePresence>
    </aside>
  );
}
