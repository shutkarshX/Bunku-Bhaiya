import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Reveal } from "./Chrome";
import { FAQS, FUNDE } from "../lib/bunk";

/* ------------------------------- bhaiya ke funde ------------------------------ */

export function Funde() {
  return (
    <section id="funde" className="relative z-10 mx-auto mt-28 w-full max-w-6xl scroll-mt-8 px-5 sm:px-8">
      <div className="grid gap-10 lg:grid-cols-[minmax(0,360px)_1fr]">
        {/* sticky intro column */}
        <div className="lg:sticky lg:top-14 lg:self-start">
          <Reveal>
            <p className="font-hand text-2xl text-marigold">saat funde, saaton sona</p>
            <h2 className="mt-1 font-display text-3xl font-extrabold tracking-tight sm:text-[2.6rem] sm:leading-tight">
              Bhaiya ke <span className="text-mint">funde</span> —<br />
              bunk ki shastra.
            </h2>
            <p className="mt-4 text-[15px] leading-relaxed text-chalk/65">
              Calculator sirf hisaab deta hai; asal game toh strategy ka hai. Yeh saaton funde
              bhaiya ne 8 semester, 3 detention scare aur 1 hostel warden se seekhe hain.
              Padh le, phir bunk maar — informed bunk, safe bunk.
            </p>
            <div className="chalk-dash mt-6 inline-block -rotate-1 px-4 py-2">
              <p className="font-hand text-xl text-chalk/80">
                disclaimer: funde follow karke bhi pakde gaye toh
                <span className="text-brick"> zimmedari bhaiya nahi lega.</span>
              </p>
            </div>
          </Reveal>
        </div>

        {/* the seven */}
        <div>
          {FUNDE.map((f, i) => (
            <Reveal key={f.title} delay={(i % 2) * 0.06}>
              <article
                className={`group flex gap-5 border-b border-dashed border-chalk/15 py-6 transition-all duration-300 hover:border-marigold/40 sm:gap-8 ${
                  i % 2 === 1 ? "lg:translate-x-6" : ""
                }`}
              >
                <span className="w-14 shrink-0 select-none font-hand text-5xl font-bold leading-none text-marigold/85 transition-transform duration-300 group-hover:-rotate-6 group-hover:scale-110 sm:w-20 sm:text-6xl">
                  {i + 1}
                </span>
                <div>
                  <h3 className="font-display text-lg font-extrabold tracking-tight text-chalk transition-colors group-hover:text-marigold sm:text-xl">
                    {f.title}
                  </h3>
                  <p className="mt-2 max-w-xl text-[14.5px] leading-relaxed text-chalk/65">{f.body}</p>
                  <p className="mt-2 font-hand text-lg text-mint/80">— {f.note}</p>
                </div>
              </article>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

/* ------------------------------------ faq ------------------------------------ */

export function Faq() {
  const [open, setOpen] = useState<number | null>(0);
  return (
    <section id="faq" className="relative z-10 mx-auto mt-28 w-full max-w-6xl scroll-mt-8 px-5 sm:px-8">
      <div className="grid gap-10 lg:grid-cols-[minmax(0,360px)_1fr]">
        <div className="lg:sticky lg:top-14 lg:self-start">
          <Reveal>
            <p className="font-hand text-2xl text-marigold">junior ke sawaal</p>
            <h2 className="mt-1 font-display text-3xl font-extrabold tracking-tight sm:text-[2.6rem] sm:leading-tight">
              Jo sab poochte hain,{" "}
              <span className="font-hand font-semibold text-chalk/80">par class mein nahi.</span>
            </h2>
            <p className="mt-4 max-w-sm text-[15px] leading-relaxed text-chalk/65">
              Hostel ki chai pe sabse zyada poochhe jaane wale sawaal, bhaiya ke seedhe jawaab ke
              saath. Koi gyaan nahi, sirf kaam ki baat.
            </p>
          </Reveal>
        </div>

        <div className="space-y-3">
          {FAQS.map((f, i) => {
            const isOpen = open === i;
            return (
              <Reveal key={f.q} delay={i * 0.05}>
                <div
                  className={`chalk-frame-soft overflow-hidden bg-board-900/70 transition-colors duration-300 ${
                    isOpen ? "border-marigold/50" : "hover:border-chalk/30"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setOpen(isOpen ? null : i)}
                    aria-expanded={isOpen}
                    className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left"
                  >
                    <span className={`font-display text-[15px] font-bold sm:text-base ${isOpen ? "text-marigold" : "text-chalk"}`}>
                      {f.q}
                    </span>
                    <motion.span
                      animate={{ rotate: isOpen ? 45 : 0 }}
                      transition={{ duration: 0.25 }}
                      className={`grid h-8 w-8 shrink-0 place-items-center rounded-full border ${
                        isOpen ? "border-marigold text-marigold" : "border-chalk/25 text-chalk/60"
                      }`}
                    >
                      <svg viewBox="0 0 14 14" className="h-3.5 w-3.5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden>
                        <path d="M7 1 V13 M1 7 H13" />
                      </svg>
                    </motion.span>
                  </button>
                  <AnimatePresence initial={false}>
                    {isOpen && (
                      <motion.div
                        key="content"
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
                      >
                        <p className="px-5 pb-5 text-[14.5px] leading-relaxed text-chalk/70">{f.a}</p>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </Reveal>
            );
          })}
        </div>
      </div>
    </section>
  );
}
