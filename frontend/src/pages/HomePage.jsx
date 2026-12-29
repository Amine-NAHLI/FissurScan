import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowRight } from "lucide-react";
import { LazyMotion, domAnimation, m, useReducedMotion } from "motion/react";
import { Button } from "@/components/ui/button";
import BridgeSectionDrawing, { DrawingChrome } from "@/components/home/BridgeSectionDrawing.jsx";
import InspectionPanel from "@/components/home/InspectionPanel.jsx";
import StructureSelector from "@/components/home/StructureSelector.jsx";
import TopBar from "@/components/home/TopBar.jsx";
import WorkflowStrip from "@/components/home/WorkflowStrip.jsx";
import { STRUCTURES, getStructure, getZone } from "@/data/homeDemoData";

const MAX_IMAGE_BYTES = 10 * 1024 * 1024;
const ACCEPTED_TYPES = ["image/jpeg", "image/png"];

export default function HomePage({ onOpenApp }) {
  const reduced = useReducedMotion();
  const fileRef = useRef(null);
  const previewUrlRef = useRef(null);
  const [structureId, setStructureId] = useState("pont");
  const [zoneId, setZoneId] = useState("pile");
  const [hoveredZoneId, setHoveredZoneId] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [fileError, setFileError] = useState("");
  const [loginNote, setLoginNote] = useState("");

  const structure = useMemo(() => getStructure(structureId), [structureId]);
  const zone = useMemo(() => getZone(structure, zoneId), [structure, zoneId]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const selectStructure = (nextId) => {
    const next = getStructure(nextId);
    setStructureId(next.id);
    setZoneId(next.defaultZoneId);
    setHoveredZoneId(null);
  };

  const openPicker = () => {
    fileRef.current?.click();
  };

  const onFileChange = (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    if (!ACCEPTED_TYPES.includes(file.type)) {
      setFileError("Format refusé. Utilisez une photo JPG ou PNG.");
      return;
    }
    if (file.size > MAX_IMAGE_BYTES) {
      setFileError("Fichier trop lourd. La photo doit faire 10 Mo maximum.");
      return;
    }
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
    const url = URL.createObjectURL(file);
    previewUrlRef.current = url;
    setPreviewUrl(url);
    setFileError("");
  };

  const previewNote = previewUrl
    ? "Aperçu local uniquement. L’analyse n’est pas encore branchée au backend : aucun résultat n’est calculé."
    : "Lecture de démonstration. Résultat provisoire, à faire valider.";

  return (
    <LazyMotion features={domAnimation}>
    <div className="min-h-screen bg-paper text-ink">
      <a href="#produit" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:bg-panel focus:px-3 focus:py-2">
        Aller au contenu
      </a>
      <TopBar
        onOpenApp={onOpenApp}
        onLogin={() => setLoginNote("La connexion inspecteur / ingénieur sera disponible au Build 1.")}
      />
      {loginNote ? (
        <p className="border-b border-rule px-4 py-2 text-sm text-muted" role="status">
          {loginNote}
        </p>
      ) : null}

      <input
        ref={fileRef}
        type="file"
        accept="image/jpeg,image/png"
        className="sr-only"
        tabIndex={-1}
        aria-hidden="true"
        onChange={onFileChange}
      />

      <main id="produit" className="mx-auto max-w-[1440px]">
        <div className="grid xl:grid-cols-[minmax(260px,28%)_1fr]">
          <section className="border-rule px-4 py-6 xl:border-r xl:px-6 xl:py-8">
            <p className="font-mono text-[11px] tracking-[0.16em] text-muted">ASSISTANT D’INSPECTION — BÉTON</p>
            <m.h1
              className="mt-4 max-w-[16ch] text-[2rem] font-semibold leading-[1.05] tracking-tight sm:text-[2.4rem]"
              initial={reduced ? false : { opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: reduced ? 0 : 0.4 }}
            >
              L’ouvrage en coupe. La fissure en preuve.
            </m.h1>
            <p className="mt-4 max-w-[38ch] text-[15px] leading-7 text-muted">
              Choisissez une zone de l’ouvrage, ajoutez une photo : FissurScan montre ce qu’il voit, où il a regardé et
              signale son incertitude.
            </p>
            <div className="mt-6 flex flex-wrap items-center gap-4">
              <Button type="button" onClick={openPicker}>
                Analyser une photo
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
              <a href="#methode" className="inline-flex min-h-11 items-center text-sm hover:text-cobalt">
                Voir la méthode →
              </a>
            </div>

            <div className="mt-8 hidden md:block">
              <StructureSelector structures={STRUCTURES} selectedId={structureId} onSelect={selectStructure} />
            </div>
            <div className="mt-6 md:hidden">
              <StructureSelector
                structures={STRUCTURES}
                selectedId={structureId}
                onSelect={selectStructure}
                compact
              />
            </div>

            <p
              id="garde-fous"
              className="mt-6 border border-rule bg-panel px-3 py-3 text-sm leading-6"
            >
              Résultat provisoire. L’ingénieur corrige, valide et décide.
            </p>
          </section>

          <section className="px-4 py-6 xl:px-6 xl:py-8">
            <DrawingChrome figureRight={structure.figureRight}>
              <div className="relative">
                <BridgeSectionDrawing
                  structureId={structure.id}
                  zones={structure.zones}
                  selectedZoneId={zone.id}
                  hoveredZoneId={hoveredZoneId}
                  onSelectZone={setZoneId}
                  onHoverZone={setHoveredZoneId}
                />
                <div className="mt-4">
                  <InspectionPanel
                    zone={zone}
                    previewUrl={previewUrl}
                    previewNote={previewNote}
                    fileError={fileError}
                    onOpenDossier={onOpenApp}
                    onNewPhoto={openPicker}
                  />
                </div>
              </div>
            </DrawingChrome>
          </section>
        </div>
      </main>

      <WorkflowStrip />
    </div>
    </LazyMotion>
  );
}
