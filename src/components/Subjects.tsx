import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Reveal } from "./Chrome";
import { useLocalStorage } from "../hooks";
import {
  canBunk,
  clamp,
  DEFAULT_SUBJECTS,
  displayName,
  mustAttend,
  percent,
  statusFor,
  uid,
  type Profile,
  type StatusKey,
  type Subject,
} from "../lib/bunk";

const REQ_DEFAULT = 75;

const BADGE: Record<StatusKey, { label: string; cls: string }> = {
  solid: { label: "SOLID", cls: "bg-mint/15 text-mint border-mint/50" },
  safe: { label: "SAFE", cls: "bg-mint/10 text-mint border-mint/40" },
  risky: { label: "RISKY", cls: "bg-marigold/10 text-marigold border-marigold/50" },
  detained: { label: "DETAINED", cls: "bg-brick/10 text-brick border-brick/50" },
};

function MiniStepper({
  value,
  onChange,
  max,
  label,
}: {
  value: number;
  onChange: (v: number) => void;
  max: number;
  label: string;
}) {
  const btn =
    "chalk-btn grid h-7 w-7 place-items-center rounded-md border border-chalk/25 font-display text-sm font-bold text-chalk/80 hover:border-marigold hover:text-marigold";
  return (
    <div className="flex items-center gap-2" aria-label={label}>
      <button type="button" className={btn} onClick={() => onChange(clamp(value - 1, 0, max))}>
        −
      </button>
      <span className="w-7 text-center font-display text-base font-extrabold">{value}</span>
      <button type="button" className={btn} onClick={() => onChange(clamp(value + 1, 0, max))}>
        +
      </button>
    </div>
  );
}

export default function Subjects({ profile }: { profile: Profile }) {
  const [subjects, setSubjects] = useLocalStorage<Subject[]>("bunku-subjects", DEFAULT_SUBJECTS);
  const [name, setName] = useState("");
  const named = profile.name.trim().length > 0;
  const courseBits = [profile.branch.trim(), profile.semester.trim()].filter(Boolean).join(", ");

  const totalAttended = subjects.reduce((s, x) => s + x.attended, 0);
  const totalHeld = subjects.reduce((s, x) => s + x.held, 0);
  const overall = percent(totalAttended, totalHeld);
  const counts = subjects.reduce(
    (acc, s) => {
      acc[statusFor(percent(s.attended, s.held), REQ_DEFAULT)] += 1;
      return acc;
    },
    { solid: 0, safe: 0, risky: 0, detained: 0 } as Record<StatusKey, number>
  );

  const patch = (id: string, fn: (s: Subject) => Subject) =>
    setSubjects((all) => all.map((s) => (s.id === id ? fn(s) : s)));

  const addSubject = () => {
    const trimmed = name.trim();
    if (!trimmed) return;
    setSubjects((all) => [...all, { id: uid(), name: trimmed.slice(0, 24), attended: 0, held: 0 }]);
    setName("");
  };

  const rotations = ["-rotate-[0.7deg]", "rotate-[0.5deg]", "-rotate-[0.4deg]", "rotate-[0.8deg]"];

  return (
    <section id="subjects" className="relative z-10 mx-auto mt-28 w-full max-w-6xl scroll-mt-8 px-5 sm:px-8">
      <Reveal>
        <div className="flex flex-wrap items-end justify-between gap-6">
          <div>
            <p className="font-hand text-2xl text-marigold">
              subject-wise hisaab
              {named && (
                <span className="ml-2 text-chalk-faint">
                  — {displayName(profile)}
                  {courseBits ? `, ${courseBits}` : ""}
                </span>
              )}
            </p>
            <h2 className="mt-1 font-display text-3xl font-extrabold tracking-tight sm:text-[2.6rem] sm:leading-tight">
              Har subject ka <span className="text-brick">alag</span> mood hota hai.
            </h2>
            <p className="mt-3 max-w-xl text-[15px] text-chalk/65">
              Maths-III mein full haaziri aur COA mein attendance gayab — overall % sab nahi batata.
              Yahan har subject ka register rakh, {REQ_DEFAULT}% ke hisaab se status dekh. Sab kuch tere
              browser mein saved rehta hai.
            </p>
          </div>

          {/* overall strip */}
          <div className="chalk-frame-soft flex items-center gap-5 bg-board-900/70 px-5 py-4">
            <div>
              <p className="font-display text-[10px] font-bold uppercase tracking-[0.22em] text-chalk/50">Overall</p>
              <p className="font-display text-3xl font-extrabold text-chalk">
                {overall === null ? "—" : `${overall.toFixed(1)}%`}
              </p>
            </div>
            <div className="h-10 w-px bg-chalk/15" />
            <div className="flex gap-3 text-center">
              <span className="rounded-md border border-mint/40 px-2.5 py-1 text-xs font-bold text-mint">{counts.solid + counts.safe} safe</span>
              <span className="rounded-md border border-marigold/40 px-2.5 py-1 text-xs font-bold text-marigold">{counts.risky} risky</span>
              <span className="rounded-md border border-brick/40 px-2.5 py-1 text-xs font-bold text-brick">{counts.detained} detained</span>
            </div>
          </div>
        </div>
      </Reveal>

      {/* add form */}
      <Reveal delay={0.06}>
        <form
          className="mt-8 flex max-w-md items-center gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            addSubject();
          }}
        >
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Naya subject — jaise ‘Operating Systems’"
            maxLength={24}
            className="chalk-frame-soft w-full bg-board-900/70 px-4 py-2.5 text-sm text-chalk placeholder:text-chalk/35 focus:border-marigold/60 focus:outline-none"
          />
          <button
            type="submit"
            disabled={!name.trim()}
            className="chalk-btn shrink-0 rounded-xl bg-marigold px-5 py-2.5 font-display text-sm font-extrabold uppercase tracking-wider text-board-950 disabled:cursor-not-allowed disabled:opacity-40"
          >
            Jod de
          </button>
        </form>
      </Reveal>

      {/* subject cards */}
      <div className="mt-8 grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
        <AnimatePresence mode="popLayout">
          {subjects.map((s, i) => {
            const pct = percent(s.attended, s.held);
            const status = statusFor(pct, REQ_DEFAULT);
            const badge = BADGE[status];
            const bunk = canBunk(s.attended, s.held, REQ_DEFAULT);
            const attend = mustAttend(s.attended, s.held, REQ_DEFAULT);
            const tone =
              status === "detained" ? "text-brick" : status === "risky" ? "text-marigold" : "text-mint";
            return (
              <motion.article
                key={s.id}
                layout
                initial={{ opacity: 0, y: 24, rotate: 0 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: "-40px" }}
                exit={{ opacity: 0, scale: 0.9, transition: { duration: 0.2 } }}
                transition={{ duration: 0.5, delay: (i % 3) * 0.07 }}
                className={`chalk-frame group relative bg-board-900/70 p-5 transition-colors duration-300 hover:bg-board-800/80 ${rotations[i % rotations.length]}`}
              >
                <button
                  type="button"
                  aria-label={`Remove ${s.name}`}
                  onClick={() => setSubjects((all) => all.filter((x) => x.id !== s.id))}
                  className="chalk-btn absolute right-4 top-4 grid h-7 w-7 place-items-center rounded-full border border-chalk/20 text-chalk/40 opacity-0 transition-opacity hover:border-brick hover:text-brick group-hover:opacity-100 focus:opacity-100"
                >
                  <svg viewBox="0 0 12 12" className="h-3 w-3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden>
                    <path d="M2 2 L10 10 M10 2 L2 10" />
                  </svg>
                </button>

                <div className="flex items-start justify-between gap-3 pr-6">
                  <h3 className="font-display text-lg font-extrabold tracking-tight">{s.name}</h3>
                  <span className={`shrink-0 rounded-md border px-2 py-0.5 font-display text-[10px] font-extrabold uppercase tracking-[0.16em] ${badge.cls}`}>
                    {s.held === 0 ? "NEW" : badge.label}
                  </span>
                </div>

                <p className={`mt-1 font-display text-4xl font-extrabold tracking-tight ${tone}`}>
                  {pct === null ? "—" : `${pct.toFixed(1)}%`}
                </p>

                <div className="mt-4 grid grid-cols-2 gap-3 border-t border-dashed border-chalk/15 pt-4">
                  <div>
                    <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-chalk/45">Attended</p>
                    <div className="mt-1.5">
                      <MiniStepper
                        label={`${s.name} attended`}
                        value={s.attended}
                        max={s.held}
                        onChange={(v) => patch(s.id, (x) => ({ ...x, attended: clamp(v, 0, x.held) }))}
                      />
                    </div>
                  </div>
                  <div>
                    <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-chalk/45">Held</p>
                    <div className="mt-1.5">
                      <MiniStepper
                        label={`${s.name} held`}
                        value={s.held}
                        max={999}
                        onChange={(v) =>
                          patch(s.id, (x) => {
                            const h = clamp(v, 0, 999);
                            return { ...x, held: h, attended: clamp(x.attended, 0, h) };
                          })
                        }
                      />
                    </div>
                  </div>
                </div>

                <p className="mt-4 font-hand text-lg leading-snug text-chalk/70">
                  {s.held === 0
                    ? "Abhi class shuru nahi hui — register fresh hai."
                    : bunk > 0
                    ? `${bunk} bunk aur chalega ${REQ_DEFAULT}% pe reh ke.`
                    : attend === 0
                    ? `Ekdum tight — ${REQ_DEFAULT}% se kaafi upar hai.`
                    : `${attend} class lagatar attend kar, tab ${REQ_DEFAULT}% aayega.`}
                </p>
              </motion.article>
            );
          })}
        </AnimatePresence>

        {subjects.length === 0 && (
          <div className="chalk-dash col-span-full p-10 text-center">
            <p className="font-hand text-2xl text-chalk/60">
              Register khali hai bhai — upar se subject jod, hisaab shuru kar.
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
