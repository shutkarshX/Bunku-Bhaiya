import { useEffect, useState } from "react";
import Calculator from "./components/Calculator";
import Subjects from "./components/Subjects";
import { Funde, Faq } from "./components/Funde";
import { DustField, Footer, Header, Reveal, Ticker } from "./components/Chrome";
import SetupModal from "./components/Setup";
import { DEFAULT_PROFILE, type Profile } from "./lib/bunk";
import { useLocalStorage } from "./hooks";

export default function App() {
  const [profile, setProfile] = useLocalStorage<Profile>("bunk-profile-v1", DEFAULT_PROFILE);
  const [asked, setAsked] = useLocalStorage<boolean>("bunk-setup-asked-v1", false);
  const [setupOpen, setSetupOpen] = useState(false);

  // first visit → invite them to claim the board (once only)
  useEffect(() => {
    if (!asked) {
      setSetupOpen(true);
      setAsked(true);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="board-surface grain relative min-h-screen font-body text-chalk antialiased">
      <Ticker name={profile.name} />
      <Header profile={profile} onEdit={() => setSetupOpen(true)} />
      <DustField />

      <main className="relative">
        <Calculator profile={profile} />
        <Subjects profile={profile} />
        <Funde />
        <Faq />

        {/* closing chalk note */}
        <Reveal>
          <div className="relative z-10 mx-auto mt-28 w-full max-w-6xl px-5 text-center sm:px-8">
            <p className="mx-auto max-w-2xl font-display text-2xl font-extrabold leading-snug tracking-tight sm:text-4xl">
              Hisaab kar liya? <span className="text-marigold">Toh ja,</span> lecture attend kar —
              <span className="font-hand font-semibold text-chalk/85"> ya mat kar. Par anjaam bhugatna.</span>
            </p>
            <a
              href="#register"
              className="chalk-btn mt-8 inline-block rounded-xl bg-marigold px-7 py-3 font-display text-sm font-extrabold uppercase tracking-[0.16em] text-board-950 shadow-[0_10px_30px_-10px_rgba(246,182,43,0.5)] hover:bg-saffron"
            >
              Wapas register pe
            </a>
            <p className="mt-4 font-hand text-xl text-chalk/55">— tera bhaiya, hostel room 204</p>
          </div>
        </Reveal>
      </main>

      <Footer />

      <SetupModal
        open={setupOpen}
        initial={profile}
        onSave={(p) => {
          setProfile(p);
          setSetupOpen(false);
        }}
        onClose={() => setSetupOpen(false)}
      />
    </div>
  );
}
