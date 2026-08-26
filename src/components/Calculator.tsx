import { useEffect, useRef, useState, type CSSProperties } from "react";
import confetti from "canvas-confetti";
import { motion } from "framer-motion";
import Gauge from "./Gauge";
import { Reveal } from "./Chrome";
import { useLocalStorage } from "../hooks";
import {
  canBunk,
  clamp,
  displayName,
  EXCUSES,
  mustAttend,
  percent,
  STATUS_RANK,
  statusFor,
  VERDICTS,
  verdictLine,
  type Profile,
  type StatusKey,
} from "../lib/bunk";

const TONE_TEXT: Record<string, string> = {
  brick: "text-brick",
  marigold: "text-marigold",
  mint: "text-mint",
};

/* ------------------------------- tiny pieces ------------------------------- */

function Stepper({
  label,
  hint,
  value,
  onChange,
  min,
  max,
}: {
  label: string;
  hint: string;
  value: number;
  onChange: (v: number) => void;
  min: number;
  max: number;
}) {
  const btn =
    "chalk-btn grid h-9 w-9 place-items-center rounded-lg border-[1.5px] border-ink/40 font-display text-lg font-bold text-ink hover:border-saffron hover:bg-marigold/25";
  return (
    <label className="paper-field block">
      <span className="flex items-baseline justify-between gap-2">
        <span className="font-display text-sm font-bold uppercase tracking-[0.12em] text-ink">{label}</span>
        <span className="font-hand text-lg leading-none text-ink-soft">{hint}</span>
      </span>
      <span className="mt-1 flex items-center gap-3">
        <button type="button" aria-label={`${label} minus one`} className={btn} onClick={() => onChange(clamp(value - 1, min, max))}>
          −
        </button>
        <input
          type="number"
          inputMode="numeric"
          value={value}
          min={min}
          max={max}
          onChange={(e) => {
            const n = parseInt(e.target.value, 10);
            onChange(clamp(Number.isNaN(n) ? 0 : n, min, max));
          }}
          className="text-center"
        />
        <button type="button" aria-label={`${label} plus one`} className={btn} onClick={() => onChange(clamp(value + 1, min, max))}>
          +
        </button>
      </span>
    </label>
  );
}

function ExcuseNote() {
  const [idx, setIdx] = useState(() => Math.floor(Math.random() * EXCUSES.length));
  return (
    <div className="paper-scrap relative mt-8 -rotate-1 p-5 pl-8 pt-6 transition-transform duration-300 hover:rotate-0">
      <span className="absolute -top-2.5 left-6 block h-4 w-16 rotate-[-4deg] bg-marigold/70 shadow-sm" aria-hidden />
      <p className="font-hand text-[11px] font-bold uppercase tracking-[0.22em] text-brick">Bahana of the day</p>
      <motion.p
        key={idx}
        initial={{ opacity: 0, rotate: -3, y: 6 }}
        animate={{ opacity: 1, rotate: 0, y: 0 }}
        transition={{ duration: 0.35 }}
        className="mt-1.5 font-hand text-[22px] leading-snug text-ink"
      >
        “{EXCUSES[idx]}”
      </motion.p>
      <button
        type="button"
        onClick={() => setIdx((i) => (i + 1 + Math.floor(Math.random() * (EXCUSES.length - 1))) % EXCUSES.length)}
        className="chalk-btn mt-3 rounded-full border-[1.5px] border-dashed border-ink/50 px-3.5 py-1 font-display text-xs font-bold uppercase tracking-[0.14em] text-ink hover:bg-marigold/30"
      >
        Naya bahana do
      </button>
    </div>
  );
}

/* -------------------------------- calculator ------------------------------- */

export default function Calculator({ profile }: { profile: Profile }) {
  const [attended, setAttended] = useLocalStorage<number>("bunku-attended", 21);
  const [held, setHeld] = useLocalStorage<number>("bunku-held", 26);
  const [req, setReq] = useLocalStorage<number>("bunku-req", 75);
  const [seed, setSeed] = useState(0);
  const you = displayName(profile);
  const named = profile.name.trim().length > 0;

  const pct = percent(attended, held);
  const status: StatusKey = statusFor(pct, req);
  const verdict = VERDICTS[status];
  const nBunk = canBunk(attended, held, req);
  const nAttend = mustAttend(attended, held, req);
  const tone = TONE_TEXT[verdict.tone];

  /* new verdict line whenever the situation changes */
  const sig = `${status}-${attended}-${held}-${req}`;
  const prevSig = useRef(sig);
  useEffect(() => {
    if (prevSig.current !== sig) {
      prevSig.current = sig;
      setSeed((s) => s + 1);
    }
  }, [sig]);

  /* celebrate climbing into a safer tier */
  const rank = STATUS_RANK[status];
  const prevRank = useRef(rank);
  useEffect(() => {
    if (rank > prevRank.current) {
      confetti({
        particleCount: 70,
        spread: 80,
        origin: { y: 0.32 },
        scalar: 0.85,
        colors: ["#f6b62b", "#8fe3a5", "#f3eee0", "#ee8d1c"],
      });
    }
    prevRank.current = rank;
  }, [rank]);

  const setHeldClamped = (h: number) => {
    const hh = clamp(h, 0, 999);
    setHeld(hh);
    setAttended((a) => clamp(a, 0, hh));
  };

  const reqFill = ((req - 50) / 45) * 100;
  const scenarios = [1, 3, 5];

  return (
    <section id="register" className="relative z-10 mx-auto w-full max-w-6xl scroll-mt-8 px-5 pt-6 sm:px-8">
      {/* opening headline */}
      <Reveal>
        <div className="flex flex-wrap items-end justify-between gap-6">
          <div className="max-w-2xl">
            <p className="inline-flex items-center gap-2 rounded-full border border-chalk/25 px-3.5 py-1 font-display text-[11px] font-bold uppercase tracking-[0.24em] text-chalk/70">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-mint" />
              Attendance Register · {profile.semester.trim() || "Sem 4"}
            </p>
            <h1 className="mt-4 font-display text-[clamp(2.4rem,6vw,4.4rem)] font-extrabold leading-[0.98] tracking-tight">
              Kitni bunk <span className="text-marigold">chalegi</span>
              <br />
              aaj, <span className="font-hand font-semibold text-chalk/80">bhaiya se pooch le.</span>
            </h1>
            <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-chalk/65">
              Apne register ke numbers daal, required % set kar — aur turant pata kar le ki agla
              lecture bunk safe hai ya seedha detention ki taraf jaata hai. Maths bhaiya ne sambhal
              li hai, tu sirf decision le.
            </p>
          </div>
          <div className="hidden -rotate-3 lg:block">
            <p className="font-hand text-2xl leading-tight text-chalk/75">
              {named ? `${you}, pehle register bhar,` : "pehle register bhar,"}
              <br />
              phir bunk plan kar
              <span className="blink text-marigold">▍</span>
            </p>
            <svg viewBox="0 0 120 60" className="mt-1 h-12 w-24 text-marigold" fill="none" aria-hidden>
              <path
                d="M8 6 C 40 40, 80 48, 108 38"
                stroke="currentColor"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeDasharray="1 6"
              />
              <path d="M100 30 L110 38 L99 45" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
        </div>
      </Reveal>

      <div className="mt-10 grid gap-8 lg:grid-cols-[400px_1fr]">
        {/* ------------------------- paper register inputs ------------------------- */}
        <Reveal delay={0.08}>
          <div className="paper -rotate-[0.6deg] p-6 pl-14 pr-6 pt-8 transition-transform duration-300 hover:rotate-0">
            <h2 className="font-display text-xl font-extrabold uppercase tracking-tight text-ink">
              Attendance Register
            </h2>
            <p className="mt-1 font-hand text-xl text-ink-soft">numbers hawa se nahi, register se le</p>

            <div className="mt-6 space-y-6">
              <Stepper
                label="Classes attended"
                hint="haaziri"
                value={attended}
                min={0}
                max={held || 0}
                onChange={(v) => setAttended(v)}
              />
              <Stepper
                label="Total classes held"
                hint="kul lecture"
                value={held}
                min={0}
                max={999}
                onChange={setHeldClamped}
              />

              <div>
                <span className="flex items-baseline justify-between">
                  <span className="font-display text-sm font-bold uppercase tracking-[0.12em] text-ink">
                    Required attendance
                  </span>
                  <span className="rounded-md bg-board-800 px-2.5 py-0.5 font-display text-sm font-extrabold text-marigold">
                    {req}%
                  </span>
                </span>
                <input
                  type="range"
                  min={50}
                  max={95}
                  step={1}
                  value={req}
                  aria-label="Required attendance percentage"
                  onChange={(e) => setReq(parseInt(e.target.value, 10))}
                  className="chalk-range mt-2"
                  style={{ "--fill": reqFill } as CSSProperties}
                />
                <span className="flex justify-between font-hand text-base text-ink-soft">
                  <span>50% chill college</span>
                  <span>95% topper mode</span>
                </span>
              </div>
            </div>

            <p className="mt-6 border-t border-dashed border-ink/25 pt-4 font-hand text-lg leading-snug text-ink-soft">
              Tip: college app mein jo “classes conducted” dikhta hai, wahi yahan “held” hai.
            </p>

            <ExcuseNote />
          </div>
        </Reveal>

        {/* ------------------------------ chalk verdict ------------------------------ */}
        <Reveal delay={0.16}>
          <div className="chalk-frame relative overflow-hidden bg-board-900/60 p-6 sm:p-8">
            <div className="absolute right-6 top-5 rotate-2 text-right">
              <p className="font-hand text-xl leading-tight text-chalk/50">bhaiya ka verdict board</p>
              <p className="font-hand text-lg leading-tight text-marigold/80">
                {named ? `likha gaya: ${you} ke naam` : "tera naam kab likhega?"}
              </p>
            </div>

            <div className="grid items-center gap-6 md:grid-cols-[minmax(0,340px)_1fr]">
              <div>
                <Gauge pct={pct} req={req} toneColor={`var(--color-${verdict.tone})`} />

                {/* stamp */}
                <div className="mt-2 flex justify-center">
                  <span
                    key={status}
                    className={`stamp-in inline-block rounded-lg border-[3px] px-5 py-1.5 font-display text-xl font-extrabold uppercase tracking-[0.18em] ${tone}`}
                    style={{ borderColor: "currentcolor" }}
                  >
                    {held === 0 ? "REGISTER KHALI" : verdict.label}
                  </span>
                </div>
              </div>

              <div>
                <p key={seed} className="wiggle-in font-hand text-[26px] leading-snug text-chalk/90">
                  “{held === 0 ? "Semester abhi shuru hi hua hai, register khali hai. Pehle class toh ja, hisaab baad mein hoga!" : verdictLine(status, seed)}”
                  {named && <span className="ml-1.5 whitespace-nowrap text-marigold">— {you} ke liye</span>}
                </p>

                {/* bottom line */}
                <div className={`chalk-dash mt-5 p-4 ${tone}`}>
                  {held === 0 ? (
                    <p className="font-display text-lg font-bold">0 bunk · 0 attend — abhi sab fresh hai</p>
                  ) : nBunk > 0 ? (
                    <>
                      <p className="font-display text-2xl font-extrabold leading-none">
                        Aur {nBunk} bunk <span className="font-hand text-xl font-semibold lowercase tracking-normal">chalega</span>
                      </p>
                      <p className="mt-1.5 text-[13px] text-chalk/60">
                        {nBunk} class aur kaat ke bhi tu {req}% se upar rahega. {nBunk + 1}wa bunk = {req}%
                        ke neeche — wahan se bhaiya bhi nahi bachayega.
                      </p>
                    </>
                  ) : (
                    <>
                      <p className="font-display text-2xl font-extrabold leading-none">
                        Agle {nAttend === Infinity ? "saare" : nAttend} class attend kar
                      </p>
                      <p className="mt-1.5 text-[13px] text-chalk/60">
                        Lagatar {nAttend === Infinity ? "har" : nAttend} lecture haazir raha toh attendance wapas{" "}
                        {req}% pe aayegi. Beech mein ek bhi bunk = reset.
                      </p>
                    </>
                  )}
                </div>

                {/* simulate buttons */}
                <div className="mt-5 flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    onClick={() => setHeldClamped(held + 1)}
                    className="chalk-btn rounded-xl border-2 border-brick/80 px-4 py-2 font-display text-sm font-bold uppercase tracking-wider text-brick hover:bg-brick hover:text-board-950"
                  >
                    Bunk +1
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setHeldClamped(held + 1);
                      setAttended((a) => clamp(a + 1, 0, held + 1));
                    }}
                    className="chalk-btn rounded-xl border-2 border-mint/80 px-4 py-2 font-display text-sm font-bold uppercase tracking-wider text-mint hover:bg-mint hover:text-board-950"
                  >
                    Attend +1
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setAttended(21);
                      setHeld(26);
                      setReq(75);
                    }}
                    className="chalk-btn rounded-xl border-2 border-dashed border-chalk/30 px-4 py-2 font-display text-sm font-bold uppercase tracking-wider text-chalk/60 hover:border-chalk/60 hover:text-chalk"
                  >
                    Reset
                  </button>
                </div>
                <p className="mt-2 font-hand text-lg text-chalk/50">
                  simulate kar ke dekh — “bunk +1” ek aane wali class kaat deta hai
                </p>
              </div>
            </div>

            {/* scenario chips */}
            <div className="mt-7 border-t-2 border-dashed border-chalk/15 pt-5">
              <p className="font-display text-[11px] font-bold uppercase tracking-[0.22em] text-chalk/50">
                Agar agle N lectures bunk maare toh…
              </p>
              <div className="mt-3 flex flex-wrap gap-3">
                {scenarios.map((n) => {
                  const futureHeld = held + n;
                  const futurePct = percent(attended, futureHeld);
                  const s = statusFor(futurePct, req);
                  const c = s === "detained" ? "text-brick border-brick/60" : s === "risky" ? "text-marigold border-marigold/60" : "text-mint border-mint/60";
                  return (
                    <motion.div
                      key={`${n}-${held}-${attended}`}
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: n * 0.05 }}
                      className={`chalk-btn cursor-default rounded-lg border-[1.5px] px-4 py-2 ${c}`}
                    >
                      <span className="font-display text-sm font-extrabold">+{n} bunk</span>
                      <span className="ml-2 font-hand text-lg">{futurePct === null ? "—" : `${futurePct.toFixed(1)}%`}</span>
                    </motion.div>
                  );
                })}
                <div className="chalk-btn rounded-lg border-[1.5px] border-chalk/25 px-4 py-2 text-chalk/80">
                  <span className="font-display text-sm font-extrabold">+{nBunk + 1} bunk</span>
                  <span className="ml-2 font-hand text-lg text-brick">
                    {held > 0
                      ? `${percent(attended, held + nBunk + 1)?.toFixed(1)}% — line paar`
                      : "—"}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
