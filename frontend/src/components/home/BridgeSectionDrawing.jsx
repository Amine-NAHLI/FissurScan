import { m, useReducedMotion } from "motion/react";
import { cn } from "@/lib/utils";

const VIEW_W = 160;
const VIEW_H = 100;

const DRAWINGS = {
  pont: {
    src: "/home/bridge-elevation-detailed.webp",
    alt: "Élévation gravée d’un pont en béton : tablier, piles, mur de soutènement, chaussée et rivière",
  },
  mur: {
    src: "/home/wall-elevation-detailed.webp",
    alt: "Élévation gravée d’un mur de soutènement : parement, drainage et semelle",
  },
  chaussee: {
    src: "/home/roadway-section-detailed.webp",
    alt: "Coupe gravée d’une chaussée : dalle, joint, rive et couches de fondation",
  },
};

const HOTSPOTS = {
  pont: [
    { id: "tablier", n: 1, x: 42, y: 20, tx: 42, ty: 36.5, frame: { x: 22, y: 33, w: 40, h: 10 } },
    { id: "pile", n: 2, x: 55.2, y: 20, tx: 55.2, ty: 52, frame: { x: 51.6, y: 40.2, w: 7.4, h: 27.5 } },
    { id: "mur", n: 3, x: 8, y: 26, tx: 10.2, ty: 42, frame: { x: 4.2, y: 33.5, w: 12.4, h: 20 } },
    { id: "chaussee", n: 4, x: 82, y: 20, tx: 80, ty: 36, frame: { x: 68, y: 33, w: 20, h: 9 } },
  ],
  mur: [
    { id: "parement", n: 1, x: 43, y: 24, tx: 50.8, ty: 46, frame: { x: 18, y: 30, w: 52, h: 36 } },
    { id: "drainage", n: 2, x: 72.5, y: 22, tx: 72.5, ty: 42, frame: { x: 70.4, y: 29, w: 5.2, h: 40 } },
    { id: "semelle", n: 3, x: 55, y: 82, tx: 54, ty: 72, frame: { x: 41, y: 66, w: 30, h: 12 } },
  ],
  chaussee: [
    { id: "dalle", n: 1, x: 52, y: 22, tx: 58.6, ty: 40, frame: { x: 38, y: 34, w: 28, h: 12 } },
    { id: "joint", n: 2, x: 67.1, y: 22, tx: 67.1, ty: 46, frame: { x: 65.6, y: 34, w: 3.4, h: 26 } },
    { id: "rive", n: 3, x: 12, y: 22, tx: 14, ty: 38, frame: { x: 8, y: 32, w: 14, h: 16 } },
  ],
};

function vx(pct) {
  return (pct / 100) * VIEW_W;
}

function vy(pct) {
  return (pct / 100) * VIEW_H;
}

function Crosshair({ x, y }) {
  return (
    <g stroke="#1D4ED8" strokeWidth="0.35">
      <path d={`M${x - 1.2} ${y}h2.4M${x} ${y - 1.2}v2.4`} />
    </g>
  );
}

function HotspotVisuals({ hotspots, selectedId, hoveredZoneId, reduced }) {
  return (
    <svg
      viewBox={`0 0 ${VIEW_W} ${VIEW_H}`}
      preserveAspectRatio="xMidYMid meet"
      className="pointer-events-none absolute inset-0 h-full w-full"
      aria-hidden="true"
    >
      <g id="hotspots">
        {hotspots.map((spot) => {
          const active = spot.id === selectedId;
          const hovered = spot.id === hoveredZoneId;
          const cobalt = active || hovered;
          const x = vx(spot.x);
          const y = vy(spot.y);
          const tx = vx(spot.tx);
          const ty = vy(spot.ty);
          const frameX = vx(spot.frame.x);
          const frameY = vy(spot.frame.y);
          const frameW = vx(spot.frame.w);
          const frameH = vy(spot.frame.h);
          return (
            <g key={spot.id}>
              <m.path
                d={`M${x} ${y}L${tx} ${ty}`}
                fill="none"
                stroke={cobalt ? "#1D4ED8" : "#17181A"}
                strokeWidth="0.28"
                initial={reduced ? false : { pathLength: 0 }}
                animate={{ pathLength: 1 }}
                transition={{ duration: reduced ? 0 : 0.55, ease: "easeOut" }}
              />
              {active ? (
                <g>
                  <rect
                    x={frameX}
                    y={frameY}
                    width={frameW}
                    height={frameH}
                    fill="none"
                    stroke="#1D4ED8"
                    strokeWidth="0.35"
                    strokeDasharray="1.2 0.9"
                  />
                  <Crosshair x={frameX} y={frameY} />
                  <Crosshair x={frameX + frameW} y={frameY} />
                  <Crosshair x={frameX} y={frameY + frameH} />
                  <Crosshair x={frameX + frameW} y={frameY + frameH} />
                </g>
              ) : null}
              <circle
                cx={x}
                cy={y}
                r="2.3"
                fill={active ? "#1D4ED8" : "#FBFAF6"}
                stroke={cobalt ? "#1D4ED8" : "#17181A"}
                strokeWidth="0.35"
              />
              <text
                x={x}
                y={y + 0.85}
                textAnchor="middle"
                fill={active ? "#FBFAF6" : cobalt ? "#1D4ED8" : "#17181A"}
                fontFamily="IBM Plex Mono, monospace"
                fontSize="2.4"
              >
                {spot.n}
              </text>
            </g>
          );
        })}
      </g>
    </svg>
  );
}

function HotspotButtons({ hotspots, zones, selectedId, onSelectZone, onHoverZone }) {
  return hotspots.map((spot) => {
    const zone = zones.find((item) => item.id === spot.id);
    const active = spot.id === selectedId;
    return (
      <button
        key={spot.id}
        type="button"
        aria-pressed={active}
        aria-label={`Zone ${spot.n}, ${zone?.name ?? spot.id}${active ? ", sélectionnée" : ""}`}
        className="absolute h-11 w-11 -translate-x-1/2 -translate-y-1/2 cursor-pointer rounded-[2px] bg-transparent"
        style={{ left: `${spot.x}%`, top: `${spot.y}%` }}
        onClick={() => onSelectZone(spot.id)}
        onMouseEnter={() => onHoverZone(spot.id)}
        onMouseLeave={() => onHoverZone(null)}
        onFocus={() => onHoverZone(spot.id)}
        onBlur={() => onHoverZone(null)}
      />
    );
  });
}

export default function BridgeSectionDrawing({
  structureId,
  zones,
  selectedZoneId,
  hoveredZoneId,
  onSelectZone,
  onHoverZone,
}) {
  const reduced = useReducedMotion();
  const drawing = DRAWINGS[structureId] ?? DRAWINGS.pont;
  const hotspots = HOTSPOTS[structureId] ?? HOTSPOTS.pont;
  const selected = hotspots.find((item) => item.id === selectedZoneId) ?? hotspots[0];

  return (
    <div className="relative aspect-[16/10] w-full bg-paper">
      <img
        src={drawing.src}
        alt={drawing.alt}
        width={1600}
        height={1000}
        className="absolute inset-0 h-full w-full object-contain"
      />
      <HotspotVisuals
        hotspots={hotspots}
        selectedId={selected.id}
        hoveredZoneId={hoveredZoneId}
        reduced={reduced}
      />
      <HotspotButtons
        hotspots={hotspots}
        zones={zones}
        selectedId={selected.id}
        onSelectZone={onSelectZone}
        onHoverZone={onHoverZone}
      />
    </div>
  );
}

export function DrawingChrome({ figureRight, children, className }) {
  return (
    <div className={cn("relative border border-rule bg-paper", className)}>
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-rule px-4 py-2 font-mono text-[10px] tracking-[0.12em] text-muted">
        <span>FIG. 01 — ÉLÉVATION / COUPE</span>
        <span>{figureRight}</span>
      </div>
      {children}
    </div>
  );
}
