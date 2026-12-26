const PALETTES = [
  { a: "#6d645c", b: "#3d3833", crack: "#1b1613", heat: "#c45a32" },
  { a: "#7a7168", b: "#454039", crack: "#221c18", heat: "#d4783a" },
  { a: "#5f5a54", b: "#2f2c28", crack: "#161311", heat: "#c45a32" },
  { a: "#746b62", b: "#3a342f", crack: "#1d1815", heat: "#cf6a3c" },
];

export default function OuvrageArt({ index, label }) {
  const p = PALETTES[index % PALETTES.length];
  const cracks = [
    "M210 40 C230 90, 190 130, 220 180 S250 250, 210 310",
    "M80 70 C140 90, 160 150, 130 210 S90 270, 150 330",
    "M40 200 C110 180, 170 220, 240 190 S320 230, 380 200",
    "M300 30 C280 90, 320 140, 290 200 S250 270, 310 340",
  ];

  return (
    <svg viewBox="0 0 420 340" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <linearGradient id={`g${index}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor={p.a} />
          <stop offset="100%" stopColor={p.b} />
        </linearGradient>
      </defs>
      <rect width="420" height="340" fill={`url(#g${index})`} />
      <g opacity="0.18" stroke="#f3eee6" strokeWidth="1">
        {Array.from({ length: 7 }, (_, i) => (
          <line key={`v${i}`} x1={i * 70} y1="0" x2={i * 70} y2="340" />
        ))}
        {Array.from({ length: 5 }, (_, i) => (
          <line key={`h${i}`} x1="0" y1={i * 85} x2="420" y2={i * 85} />
        ))}
      </g>
      <path d={cracks[index % cracks.length]} fill="none" stroke={p.crack} strokeWidth="3" />
      <path
        d={cracks[index % cracks.length]}
        fill="none"
        stroke={p.heat}
        strokeWidth="14"
        opacity="0.28"
      />
      <text x="18" y="322" fill="#f3eee6" fontSize="12" letterSpacing="2" opacity="0.7">
        {label}
      </text>
    </svg>
  );
}
