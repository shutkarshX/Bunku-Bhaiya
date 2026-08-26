import { useAnimatedNumber } from "../hooks";

const CX = 130;
const CY = 122;
const R = 96;

/** value 0..100 → point on the top semicircle */
function pt(value: number, radius = R): [number, number] {
  const theta = (value / 100) * Math.PI - Math.PI / 2;
  return [CX + radius * Math.sin(theta), CY - radius * Math.cos(theta)];
}

function arcPath(from: number, to: number, radius = R): string {
  const [x1, y1] = pt(from, radius);
  const [x2, y2] = pt(to, radius);
  const large = to - from > 50 ? 1 : 0;
  return `M ${x1.toFixed(2)} ${y1.toFixed(2)} A ${radius} ${radius} 0 ${large} 1 ${x2.toFixed(2)} ${y2.toFixed(2)}`;
}

interface GaugeProps {
  pct: number | null;
  req: number;
  toneColor: string;
}

export default function Gauge({ pct, req, toneColor }: GaugeProps) {
  const target = pct ?? 0;
  const animated = useAnimatedNumber(target, 750);
  const display = pct === null ? null : animated;
  const [nx, ny] = pt(animated, R - 26);
  const [tx1, ty1] = pt(req, R - 14);
  const [tx2, ty2] = pt(req, R + 14);
  let [lx, ly] = pt(req, R + 27);
  let anchor: "middle" | "start" | "end" = "middle";
  /* keep the label inside the viewBox near the apex */
  if (ly < 18) {
    ly = 16;
    lx = CX + 16;
    anchor = "start";
  }
  lx = Math.min(Math.max(lx, 16), 244);

  return (
    <svg
      viewBox="0 0 260 150"
      className="w-full max-w-[340px] mx-auto select-none"
      role="img"
      aria-label={`Attendance ${pct === null ? "not set" : pct.toFixed(1) + " percent"}`}
    >
      {/* dashed chalk track */}
      <path
        d={arcPath(0, 100)}
        fill="none"
        stroke="var(--color-chalk)"
        strokeOpacity="0.22"
        strokeWidth="2.5"
        strokeDasharray="1 7"
        strokeLinecap="round"
      />
      {/* danger zone: 0 → req */}
      <path
        d={arcPath(0, Math.max(req, 2))}
        fill="none"
        stroke="var(--color-brick)"
        strokeOpacity="0.5"
        strokeWidth="9"
        strokeLinecap="round"
        style={{ transition: "d 0.4s ease" }}
      />
      {/* safe zone: req → 100 */}
      <path
        d={arcPath(Math.min(req, 98), 100)}
        fill="none"
        stroke="var(--color-mint)"
        strokeOpacity="0.45"
        strokeWidth="9"
        strokeLinecap="round"
      />
      {/* required marker */}
      <line
        x1={tx1}
        y1={ty1}
        x2={tx2}
        y2={ty2}
        stroke="var(--color-marigold)"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <text
        x={lx}
        y={ly}
        textAnchor={anchor}
        fill="var(--color-marigold)"
        fontSize="12"
        fontWeight="700"
        fontFamily="var(--font-body)"
      >
        {req}%
      </text>
      {/* needle */}
      <line
        x1={CX}
        y1={CY}
        x2={nx}
        y2={ny}
        stroke="var(--color-chalk)"
        strokeWidth="4"
        strokeLinecap="round"
      />
      <line
        x1={CX}
        y1={CY}
        x2={CX - (nx - CX) * 0.22}
        y2={CY - (ny - CY) * 0.22}
        stroke="var(--color-chalk)"
        strokeWidth="4"
        strokeLinecap="round"
        strokeOpacity="0.6"
      />
      <circle cx={CX} cy={CY} r="9" fill={toneColor} stroke="var(--color-board-950)" strokeWidth="3" />
      {/* end labels */}
      <text x={CX - R - 6} y={CY + 18} textAnchor="middle" fill="var(--color-chalk)" fillOpacity="0.45" fontSize="11" fontFamily="var(--font-body)">
        0
      </text>
      <text x={CX + R + 8} y={CY + 18} textAnchor="middle" fill="var(--color-chalk)" fillOpacity="0.45" fontSize="11" fontFamily="var(--font-body)">
        100
      </text>
      {/* big reading */}
      <text
        x={CX}
        y={CY - 34}
        textAnchor="middle"
        fill="var(--color-chalk)"
        fontSize="34"
        fontWeight="800"
        fontFamily="var(--font-display)"
        letterSpacing="-1"
      >
        {display === null ? "—" : `${display.toFixed(1)}%`}
      </text>
      <text
        x={CX}
        y={CY - 16}
        textAnchor="middle"
        fill="var(--color-chalk-faint)"
        fontSize="9.5"
        letterSpacing="2.5"
        fontFamily="var(--font-body)"
      >
        CURRENT ATTENDANCE
      </text>
    </svg>
  );
}
