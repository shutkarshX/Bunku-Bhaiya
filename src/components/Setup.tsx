import { useEffect, useRef, useState, type ChangeEvent } from "react";
import type { Profile } from "../lib/bunk";
import { CapMark } from "./Chrome";

const SEMESTERS = ["Sem 1", "Sem 2", "Sem 3", "Sem 4", "Sem 5", "Sem 6", "Sem 7", "Sem 8"];

export default function SetupModal({
  open,
  initial,
  onSave,
  onClose,
}: {
  open: boolean;
  initial: Profile;
  onSave: (p: Profile) => void;
  onClose: () => void;
}) {
  const [draft, setDraft] = useState<Profile>(initial);
  const nameRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (open) {
      setDraft(initial);
      const t = setTimeout(() => nameRef.current?.focus(), 120);
      return () => clearTimeout(t);
    }
  }, [open, initial]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  const hasProfile = initial.name.trim().length > 0;
  const canSave = draft.name.trim().length > 0;
  const set = (k: keyof Profile) => (e: ChangeEvent<HTMLInputElement>) =>
    setDraft((d) => ({ ...d, [k]: e.target.value }));

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto p-4 sm:p-6"
      role="dialog"
      aria-modal="true"
      aria-label="Apna board setup karo"
    >
      <div className="overlay-in absolute inset-0 bg-board-950/85 backdrop-blur-[3px]" onClick={onClose} />

      <div className="chalk-frame modal-in relative w-full max-w-lg bg-board-900/95 p-6 sm:p-9">
        {/* corner screws */}
        {["left-3 top-3", "right-3 top-3", "left-3 bottom-3", "right-3 bottom-3"].map((pos) => (
          <span
            key={pos}
            className={`absolute ${pos} h-2 w-2 rounded-full bg-chalk/15 shadow-[inset_0_1px_1px_rgba(243,238,224,0.35)]`}
            aria-hidden
          />
        ))}

        <div className="mb-5 flex items-center gap-3">
          <CapMark className="h-10 w-10" />
          <div>
            <p className="font-display text-[11px] font-bold uppercase tracking-[0.3em] text-chalk-faint">
              Bhaiya ka sawaal
            </p>
            <h3 className="font-hand text-4xl leading-tight text-marigold sm:text-[2.6rem]">
              Board tera hai — pehle naam likh.
            </h3>
          </div>
        </div>

        <p className="mb-6 max-w-md text-sm leading-relaxed text-chalk/75">
          Yeh calculator tera personal bunk dashboard hai. Naam likh de, toh poora board, har verdict
          aur subject hisaab — sab teri identity ke saath chalega. Sab kuch sirf tere device pe
          save hota hai.
        </p>

        <div className="space-y-5">
          <label className="block">
            <span className="mb-1 block font-display text-[11px] font-bold uppercase tracking-[0.22em] text-chalk-faint">
              Tera naam <span className="text-brick">*</span>
            </span>
            <input
              ref={nameRef}
              className="chalk-input"
              placeholder="jaise: Shubham"
              value={draft.name}
              onChange={set("name")}
              maxLength={24}
              onKeyDown={(e) => {
                if (e.key === "Enter" && canSave) onSave(draft);
              }}
            />
          </label>

          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <label className="block">
              <span className="mb-1 block font-display text-[11px] font-bold uppercase tracking-[0.22em] text-chalk-faint">
                College
              </span>
              <input
                className="chalk-input"
                placeholder="jaise: GEC Ajmer"
                value={draft.college}
                onChange={set("college")}
                maxLength={36}
              />
            </label>
            <label className="block">
              <span className="mb-1 block font-display text-[11px] font-bold uppercase tracking-[0.22em] text-chalk-faint">
                Branch
              </span>
              <input
                className="chalk-input"
                placeholder="jaise: CSE"
                value={draft.branch}
                onChange={set("branch")}
                maxLength={16}
              />
            </label>
          </div>

          <div>
            <span className="mb-2 block font-display text-[11px] font-bold uppercase tracking-[0.22em] text-chalk-faint">
              Semester
            </span>
            <div className="flex flex-wrap gap-2">
              {SEMESTERS.map((s) => {
                const active = draft.semester === s;
                return (
                  <button
                    key={s}
                    type="button"
                    onClick={() =>
                      setDraft((d) => ({ ...d, semester: active ? "" : s }))
                    }
                    className={`chalk-btn chalk-frame-soft px-3 py-1 font-body text-xs font-bold tracking-wide transition-colors ${
                      active
                        ? "bg-marigold text-board-950 shadow-[0_0_0_1.5px_var(--color-marigold)]"
                        : "bg-transparent text-chalk/80 hover:bg-chalk/10"
                    }`}
                  >
                    {s}
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        <div className="mt-8 flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={onClose}
            className="chalk-btn font-body text-sm font-semibold text-chalk-faint underline decoration-dashed underline-offset-4 hover:text-chalk"
          >
            {hasProfile ? "Band karo" : "Baad mein, Bhaiya"}
          </button>
          <button
            type="button"
            disabled={!canSave}
            onClick={() => canSave && onSave(draft)}
            className={`chalk-btn rounded-full px-6 py-2.5 font-display text-sm font-bold uppercase tracking-[0.14em] ${
              canSave
                ? "bg-marigold text-board-950 shadow-[0_10px_24px_-10px_var(--color-marigold)]"
                : "cursor-not-allowed bg-chalk/10 text-chalk/40"
            }`}
          >
            {hasProfile ? "Update karo" : "Naam likho"}
          </button>
        </div>

        {!canSave && (
          <p className="mt-3 text-right font-hand text-xl text-chalk-faint">
            ^ naam toh likh, tabhi board tera hoga
          </p>
        )}
      </div>
    </div>
  );
}
