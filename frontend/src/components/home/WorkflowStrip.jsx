import { WORKFLOW_STEPS } from "@/data/homeDemoData";

export default function WorkflowStrip() {
  return (
    <section id="methode" className="border-t border-rule bg-paper">
      <div className="mx-auto grid max-w-[1440px] grid-cols-1 md:grid-cols-2 xl:grid-cols-4">
        {WORKFLOW_STEPS.map((step, index) => (
          <article
            key={step.id}
            className={`border-rule px-5 py-5 ${index < WORKFLOW_STEPS.length - 1 ? "border-b" : ""} ${
              index % 2 === 0 ? "md:border-r" : ""
            } ${index < 2 ? "md:border-b" : "md:border-b-0"} xl:border-b-0 ${
              index < WORKFLOW_STEPS.length - 1 ? "xl:border-r" : "xl:border-r-0"
            }`}
          >
            <p className="font-mono text-[11px] tracking-[0.14em] text-muted">
              {step.id} {step.title}
            </p>
            <p className="mt-2 text-sm leading-6 text-ink">{step.text}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
