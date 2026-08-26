/* ---------------------------------- types ---------------------------------- */

export type StatusKey = "detained" | "risky" | "safe" | "solid";

export interface Subject {
  id: string;
  name: string;
  attended: number;
  held: number;
}

export interface Verdict {
  label: string;
  tone: "brick" | "marigold" | "mint";
  lines: string[];
}

/* ---------------------------------- maths ---------------------------------- */

export const clamp = (n: number, min: number, max: number) =>
  Math.min(max, Math.max(min, n));

export function percent(attended: number, held: number): number | null {
  if (held <= 0) return null;
  return (attended / held) * 100;
}

/** Max extra classes you can bunk while staying >= req%. */
export function canBunk(attended: number, held: number, req: number): number {
  if (held <= 0) return 0;
  const x = Math.floor((attended * 100) / req - held);
  return Math.max(0, x);
}

/** Min consecutive classes you must attend to climb back to >= req%. */
export function mustAttend(attended: number, held: number, req: number): number {
  const p = percent(attended, held);
  if (p === null || p >= req) return 0;
  if (req >= 100) return Infinity;
  const x = (req * held - 100 * attended) / (100 - req);
  return Math.max(0, Math.ceil(x - 1e-9));
}

export function statusFor(pct: number | null, req: number): StatusKey {
  if (pct === null) return "risky";
  if (pct >= req + 10) return "solid";
  if (pct >= req) return "safe";
  if (pct >= req - 5) return "risky";
  return "detained";
}

export const STATUS_RANK: Record<StatusKey, number> = {
  detained: 0,
  risky: 1,
  safe: 2,
  solid: 3,
};

export const VERDICTS: Record<StatusKey, Verdict> = {
  solid: {
    label: "SOLID HAI",
    tone: "mint",
    lines: [
      "Attendance ekdum tight hai boss — aaram se 2-3 aur bunk maar.",
      "Itna buffer? Bhaiya toh kehte hain chhutti pe chhutti le le.",
      "Topper wala zone. Ab tera bunk bhi 'strategic break' lagta hai.",
    ],
  },
  safe: {
    label: "SAFE ZONE",
    tone: "mint",
    lines: [
      "Safe hai, par zyada mat ud. Buffer chhota hai.",
      "Chal jayega... ek-do bunk aur chalega, phir seedha college.",
      "Bhaiya bole: ab har bunk ke baad ek attendance pakka.",
    ],
  },
  risky: {
    label: "KHATARA HAI",
    tone: "marigold",
    lines: [
      "Edge pe khada hai tu. Agli class pakka ja, bahana mat bana.",
      "Ek aur bunk aur HOD ke cabin se awaaz aayegi.",
      "Line ke bilkul paas hai. Ab sirf attend, sirf attend.",
    ],
  },
  detained: {
    label: "DETAIN PAKKA",
    tone: "brick",
    lines: [
      "Beta, naam detention list mein likha ja chuka hai. Roz ja ab.",
      "Bahane ka budget khatam. Ab ek hi raasta — har lecture, har din.",
      "Bhaiya bhi nahi bacha sakta. Attend kar, warna semester gaya.",
    ],
  },
};

export function verdictLine(status: StatusKey, seed: number): string {
  const lines = VERDICTS[status].lines;
  return lines[seed % lines.length];
}

/* ------------------------------ ticker + copy ------------------------------ */

export const TICKER_PHRASES = [
  "75% ATTENDANCE COMPULSORY",
  "SURPRISE TEST MONDAY 9 AM",
  "MASS BUNK FRIDAY — CANTTEEN 10:30",
  "HOD ON PATROL · SECOND FLOOR",
  "DETENTION LIST OUT ON NOTICE BOARD",
  "SAMOSA ₹12 · CHAI ₹10",
  "PROXY = DIRECT SUSPENSION RISK",
  "BACKLOG SE BACHO, BUNK SE NAHI",
  "LIBRARY MEIN AC FREE HAI",
];

export const EXCUSES = [
  "Sir, kal raat train 3 ghante late thi — station pe hi atka raha.",
  "Dadi ki tabiyat thodi kharab thi... (classic hai, overuse mat karna)",
  "Bus mein itna traffic tha ki Google Maps ne bhi haar maan li.",
  "Hostel ka gate subah khula hi nahi, warden uncle so rahe the.",
  "Wifi down tha sir, online join karne ki poori koshish ki thi.",
  "Medical certificate kal pakka launga, doctor uncle busy the.",
  "Sir wo... aane ki prakriya mein tha, bas pahunch nahi paya.",
  "Mummy ka urgent phone aa gaya tha, ghar wala scene tha.",
  "Rasta band tha sir — VIP movement, police ne rok liya tha.",
  "Dusre department mein group project ki emergency meeting thi.",
  "Cycle ka chain utar gaya, phir puncture — double disaster.",
  "Sir, alarm ne dhokha de diya. Phone silent pe tha galti se.",
];

export const FUNDE: { title: string; body: string; note: string }[] = [
  {
    title: "Pehla aur aakhri lecture kabhi mat kaat",
    body: "Professors ko pata hota hai sabko. Surprise attendance sabse pehle subah ke pehle aur shaam ke aakhri lecture mein hi hoti hai. Beech wale lectures hi asli hunting ground hain.",
    note: "golden rule #1",
  },
  {
    title: "75% rule nahi, kanoon hai",
    body: "Detention list exam se ek hafte pehle nahi, pehle din se banti hai. Shortage nikla toh forms, fees, fine — teeno ek saath. Percentage ko kabhi 'approximate' mat samajh.",
    note: "HOD confirms",
  },
  {
    title: "Akele bunk kam, mass bunk zyada",
    body: "Puri class gayab ho toh professor khud confuse ho jaata hai ki attendance leni chahiye ya nahi. Strength in numbers, mere dost. Group chat isi liye bana hai.",
    note: "unity = safety",
  },
  {
    title: "Proxy ka risk > bunk ka risk",
    body: "Bunk pakde jaao toh lecture miss. Proxy pakde jaao toh character miss. Awaaz badal ke 'present sir' bolna aasan lagta hai, jab tak professor palat ke na pooche.",
    note: "caught = done",
  },
  {
    title: "Friday bunk, Monday attendance",
    body: "Hafte ke beech ke din low-stakes hote hain — labs practical mein attendance alag chalti hai, aur koi naya topic Friday ko shuru nahi karta. Smart bunk calendar bana.",
    note: "timing is everything",
  },
  {
    title: "Professor ka mood hi weather report hai",
    body: "Kal jiske 4 sawaalon pe daant padi ho, uski class aaj bunk karna monsoon mein patang udaane jaisa hai. Seniors se intel le — yehi asli networking hai.",
    note: "read the room",
  },
  {
    title: "Backup bahana hamesha loaded rakho",
    body: "Ek bahana do baar mat chala. Bhaiya ke paas hamesha 3 bahane ready rehte hain — ghar wala, travel wala, aur 'kal pakka launga certificate' wala. Rotate karo, repeat nahi.",
    note: "plan B, C, D",
  },
];

export const FAQS: { q: string; a: string }[] = [
  {
    q: "75% attendance sach mein compulsory hai ya sirf dhamki?",
    a: "Zyada tar universities mein 75% (ya 80%) real rule hai — shortage pe exam form block hota hai. Kuch jagah medical grounds pe relaxation milti hai, par woh bhi form bharna padta hai. Isliye apna required % slider se match kar le jo teri university bolati hai.",
  },
  {
    q: "Detain ho gaya toh ab kya hoga?",
    a: "Pehla step: panic mat kar. Academic office ja, detention list check kar, aur dekh kya remedial options hain — extra assignment, fee, ya medical certificate. Kuch colleges mein 'condonation' bhi hoti hai. Aur agli baar... calculator pehle, bunk baad mein.",
  },
  {
    q: "Medical certificate kitna cover karta hai?",
    a: "Usually genuine medical leave ko attendance mein count kiya ja sakta hai — par college ke approved doctor ya submitted certificate ke through. Fake certificate ka scene mat le, woh wala funda seedha suspension tak jaata hai.",
  },
  {
    q: "Yeh calculator kitna accurate hai?",
    a: "Maths 100% accurate hai: (attended + x) / (held + x) >= required %. Har 'attend +1' tumhe required % ke paas le jaata hai, har 'bunk +1' door. Bas yaad rakh — yeh future classes ke liye hai, past ka kuch nahi ho sakta. Uska sirf bahana ho sakta hai.",
  },
  {
    q: "Bhaiya khud kitna bunk maarte the?",
    a: "Bhaiya ka record clean hai — isliye toh bhaiya hai. Sab theory practical mein aazma ke hi gyaan mila hai. Tum bas calculator chala, bunk ka faisla khud le, aur consequence ka bhagirath bhi khud ban.",
  },
];

export const DEFAULT_SUBJECTS: Subject[] = [
  { id: "s1", name: "DBMS", attended: 24, held: 30 },
  { id: "s2", name: "COA", attended: 15, held: 28 },
  { id: "s3", name: "Maths-III", attended: 20, held: 22 },
  { id: "s4", name: "PE-II", attended: 6, held: 8 },
];

export const uid = () =>
  typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `id-${Math.random().toString(36).slice(2, 10)}`;

/* --------------------------------- profile --------------------------------- */

export type Profile = {
  name: string;
  college: string;
  branch: string;
  semester: string;
};

export const DEFAULT_PROFILE: Profile = {
  name: "",
  college: "",
  branch: "",
  semester: "",
};

export const displayName = (p: Profile): string => p.name.trim() || "Dost";

export const profileTag = (p: Profile): string => {
  const courseBits = [p.branch.trim(), p.semester.trim()].filter(Boolean).join(" · ");
  return [p.college.trim(), courseBits].filter(Boolean).join(" · ");
};
