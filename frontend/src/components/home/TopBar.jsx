import { ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";

const NAV = [
  { href: "#produit", label: "01 PRODUIT" },
  { href: "#methode", label: "02 MÉTHODE" },
  { href: "#garde-fous", label: "03 GARDE-FOUS" },
];

export default function TopBar({ onOpenApp, onLogin }) {
  return (
    <header className="border-b border-rule bg-paper">
      <div className="mx-auto grid max-w-[1440px] grid-cols-[1fr_auto] items-stretch xl:grid-cols-[minmax(220px,28%)_1fr_auto]">
        <a href="#produit" className="flex min-h-14 items-center gap-3 border-rule px-4 py-3 xl:border-r">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center bg-panel text-ink" aria-hidden="true">
            <img src="/home/logo-mark.svg" alt="" width={36} height={36} className="h-9 w-9" />
          </span>
          <span className="leading-tight">
            <span className="block text-[13px] font-semibold tracking-[0.14em]">FISSURSCAN</span>
            <span className="block font-mono text-[10px] tracking-[0.12em] text-muted">INSPECTION — BÉTON</span>
          </span>
        </a>

        <nav
          className="hidden items-stretch justify-center border-rule font-mono text-[11px] tracking-[0.12em] xl:flex xl:border-r"
          aria-label="Navigation principale"
        >
          {NAV.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="flex min-h-14 items-center whitespace-nowrap border-rule px-4 hover:text-cobalt xl:border-r last:xl:border-r-0"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center justify-end gap-2 px-3 py-2 sm:gap-3 sm:px-4">
          <button
            type="button"
            onClick={onLogin}
            className="min-h-11 px-2 text-sm text-ink hover:text-cobalt"
          >
            Se connecter
          </button>
          <Button type="button" onClick={onOpenApp} className="hidden md:inline-flex">
            Ouvrir l’application
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Button>
        </div>
      </div>
    </header>
  );
}
