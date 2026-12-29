import { cn } from "@/lib/utils";

export default function StructureSelector({ structures, selectedId, onSelect, compact = false }) {
  if (compact) {
    return (
      <div className="flex gap-0 overflow-x-auto border border-rule" role="tablist" aria-label="Choix de l’ouvrage">
        {structures.map((item) => {
          const selected = item.id === selectedId;
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={selected}
              onClick={() => onSelect(item.id)}
              className={cn(
                "min-h-11 min-w-[7.5rem] flex-1 border-rule px-3 py-2 text-left font-mono text-[11px] tracking-[0.08em]",
                "border-r last:border-r-0",
                selected ? "bg-ink text-panel" : "bg-panel text-ink hover:text-cobalt"
              )}
            >
              {item.type}
            </button>
          );
        })}
      </div>
    );
  }

  return (
    <div className="border border-rule bg-panel" role="listbox" aria-label="Sélecteur d’ouvrage">
      {structures.map((item, index) => {
        const selected = item.id === selectedId;
        return (
          <button
            key={item.id}
            type="button"
            role="option"
            aria-selected={selected}
            onClick={() => onSelect(item.id)}
            className={cn(
              "grid w-full grid-cols-[auto_1fr_auto] items-start gap-3 px-3 py-3 text-left",
              index < structures.length - 1 ? "border-b border-rule" : "",
              selected ? "bg-[#eef2ff]" : "hover:bg-[#f7f4ee]"
            )}
          >
            <span className={cn("font-mono text-xs", selected ? "text-cobalt" : "text-muted")}>{item.letter}</span>
            <span>
              <span className="block font-mono text-[11px] tracking-[0.12em]">{item.type}</span>
              <span className="mt-1 block text-sm text-muted">{item.summary}</span>
            </span>
            <span className="font-mono text-[10px] tracking-[0.08em] text-ink">{item.status}</span>
          </button>
        );
      })}
    </div>
  );
}
