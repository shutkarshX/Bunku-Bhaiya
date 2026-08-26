import { useMemo, type CSSProperties, type ReactNode } from "react";
import { motion } from "framer-motion";
import { profileTag, TICKER_PHRASES, type Profile } from "../lib/bunk";

/* ------------------------------ scroll reveal ------------------------------ */

export function Reveal({
  children,
  delay = 0,
  y = 28,
  className,
}: {
  children: ReactNode;
  delay?: number;
  y?: number;
  className?: string;
}) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration: 0.65, delay, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}

/* ------------------------------ chalk dust bg ------------------------------ */

export function DustField() {
  const motes = useMemo(
    () =>
      Array.from({ length: 20 }, (_, i) => ({
        id: i,
        left: `${Math.random() * 100}%`,
        top: `${8 + Math.random() * 88}%`,
        size: 2 + Math.random() * 2.5,
        t: `${11 + Math.random() * 12}s`,
        d: `${-Math.random() * 14}s`,
        x: `${Math.round(-45 + Math.random() * 90)}px`,
        y: `${Math.round(-95 - Math.random() * 50)}px`,
        o: (0.07 + Math.random() * 0.11).toFixed(2),
      })),
    []
  );
  return (
    <div aria-hidden className="pointer-events-none absolute inset-0 overflow-hidden">
      {motes.map((m) => (
        <span
          key={m.id}
          className="dust"
          style={
            {
              left: m.left,
              top: m.top,
              width: m.size,
              height: m.size,
              "--dust-t": m.t,
              "--dust-d": m.d,
              "--dust-x": m.x,
              "--dust-y": m.y,
              "--dust-o": m.o,
            } as CSSProperties
          }
        />
      ))}
    </div>
  );
}

/* ---------------------------------- logo ----------------------------------- */

export function CapMark({ className = "h-9 w-9" }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden>
      <path d="M32 12 L56 24 L32 36 L8 24 Z" fill="var(--color-marigold)" />
      <path
        d="M20 30 v11 c0 5 24 5 24 0 v-11"
        fill="none"
        stroke="var(--color-chalk)"
        strokeWidth="3.5"
        strokeLinecap="round"
      />
      <line x1="56" y1="24" x2="56" y2="40" stroke="var(--color-chalk)" strokeWidth="3.5" strokeLinecap="round" />
      <circle cx="56" cy="45" r="3.5" fill="var(--color-brick)" />
    </svg>
  );
}

/* ---------------------------------- ticker --------------------------------- */

const Diamond = () => (
  <svg viewBox="0 0 10 10" className="h-2.5 w-2.5 shrink-0" aria-hidden>
    <path d="M5 0 L10 5 L5 10 L0 5 Z" fill="var(--color-board-950)" fillOpacity="0.75" />
  </svg>
);

export function Ticker({ name }: { name?: string }) {
  const phrases =
    name && name.trim()
      ? [`${name.toUpperCase()} KA PERSONAL BUNK BOARD`, ...TICKER_PHRASES]
      : TICKER_PHRASES;
  const row = [...phrases, ...phrases];
  return (
    <div className="relative z-20 overflow-hidden border-b-2 border-board-950 bg-marigold py-2">
      <div className="ticker-track items-center gap-8 pr-8">
        {row.map((phrase, i) => (
          <span
            key={i}
            aria-hidden={i >= phrases.length}
            className="flex items-center gap-8 font-display text-[13px] font-bold tracking-[0.18em] text-board-950"
          >
            {phrase}
            <Diamond />
          </span>
        ))}
      </div>
    </div>
  );
}

/* ---------------------------------- header --------------------------------- */

const NAV = [
  { href: "#register", label: "Register" },
  { href: "#subjects", label: "Subject Hisaab" },
  { href: "#funde", label: "Bhaiya ke Funde" },
  { href: "#faq", label: "Sawaal" },
];

const PencilIcon = () => (
  <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
    <path d="M17 3a2.8 2.8 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
  </svg>
);

export function Header({ profile, onEdit }: { profile: Profile; onEdit: () => void }) {
  const tag = profileTag(profile);
  return (
    <header className="relative z-10 mx-auto flex w-full max-w-6xl items-center justify-between gap-3 px-5 py-5 sm:px-8">
      <a href="#register" className="group flex items-center gap-3">
        <motion.span
          className="block transition-transform duration-300 group-hover:-rotate-6 group-hover:scale-110"
          whileTap={{ scale: 0.9 }}
        >
          <CapMark />
        </motion.span>
        <span className="font-display text-xl font-extrabold tracking-tight text-chalk">
          BUNKU<span className="text-marigold">·</span>BHIYA
        </span>
      </a>
      <nav className="hidden items-center gap-7 md:flex">
        {NAV.map((n) => (
          <a
            key={n.href}
            href={n.href}
            className="link-scribble text-[13px] font-semibold uppercase tracking-[0.14em] text-chalk/70 transition-colors hover:text-chalk"
          >
            {n.label}
          </a>
        ))}
      </nav>
      <button
        type="button"
        onClick={onEdit}
        title="Apna board edit karo"
        className="chalk-btn chalk-frame-soft group flex items-center gap-2.5 bg-board-800/60 px-3 py-1.5 text-left"
      >
        <span className="min-w-0">
          <span className="block max-w-[130px] truncate font-hand text-[1.35rem] leading-none text-marigold sm:max-w-[180px]">
            {profile.name.trim() || "Naam likho"}
          </span>
          <span className="mt-0.5 block max-w-[150px] truncate text-[10px] font-semibold tracking-wide text-chalk-faint sm:max-w-[220px]">
            {tag || "tera board · tera naam"}
          </span>
        </span>
        <span className="text-chalk-faint transition-colors group-hover:text-marigold">
          <PencilIcon />
        </span>
      </button>
    </header>
  );
}

/* ---------------------------------- footer --------------------------------- */

const MugIcon = () => (
  <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden>
    <path d="M4 9h12v8a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4V9Z" />
    <path d="M16 10h2.5a2.5 2.5 0 0 1 0 5H16" />
    <path d="M8 5c0-1 1-1.5 1-2.5M12 5c0-1 1-1.5 1-2.5" opacity="0.7" />
  </svg>
);

export function Footer() {
  return (
    <footer className="relative z-10 mt-24 border-t-2 border-dashed border-chalk/15">
      <div className="mx-auto grid w-full max-w-6xl gap-10 px-5 py-14 sm:px-8 md:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <div className="flex items-center gap-3">
            <CapMark className="h-8 w-8" />
            <span className="font-display text-lg font-extrabold text-chalk">
              BUNKU<span className="text-marigold">·</span>BHIYA
            </span>
          </div>
          <p className="mt-4 max-w-sm text-sm leading-relaxed text-chalk/60">
            Attendance apni, zimmedari apni. Bhaiya sirf hisaab deta hai — bunk ka decision aur
            uska anjaam, dono tere. Yeh tool kisi university ka official calculator nahi hai.
          </p>
          <p className="mt-4 flex items-center gap-2 font-hand text-xl text-chalk/70">
            <span className="text-marigold"><MugIcon /></span> chai ke saath bana, hostel room no. 204 mein.
          </p>
        </div>
        <div>
          <h3 className="font-display text-sm font-bold uppercase tracking-[0.2em] text-marigold">Shortcut</h3>
          <ul className="mt-4 space-y-2.5">
            {NAV.map((n) => (
              <li key={n.href}>
                <a href={n.href} className="link-scribble text-sm text-chalk/70 hover:text-chalk">
                  {n.label}
                </a>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="font-display text-sm font-bold uppercase tracking-[0.2em] text-marigold">Source</h3>
          <p className="mt-4 text-sm leading-relaxed text-chalk/60">
            Inspired by the open-source project{" "}
            <a
              href="https://github.com/shutkarshX/Bunku-Bhaiya"
              target="_blank"
              rel="noreferrer"
              className="link-scribble font-semibold text-mint"
            >
              shutkarshX/Bunku-Bhaiya
            </a>{" "}
            on GitHub. Star de dena, bhaiya khush rahega.
          </p>
          <p className="mt-4 text-xs text-chalk/40">
            © {new Date().getFullYear()} Bunku Bhaiya · Sem 4 se, pyaar ke saath.
          </p>
        </div>
      </div>
    </footer>
  );
}
