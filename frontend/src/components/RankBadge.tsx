import { useId } from "react";

interface RankBadgeProps {
  rank: 1 | 2 | 3;
  size?: number;
}

const RankBadge = ({ rank, size = 80 }: RankBadgeProps) => {
  const uid = useId().replace(/:/g, "");

  if (rank === 1) return <ChampionBadge size={size} uid={uid} />;
  if (rank === 2) return <EliteBadge size={size} uid={uid} />;
  return <VeteranBadge size={size} uid={uid} />;
};

/* ====== TOP 1 - CHAMPION - Gold energy storm ====== */
const ChampionBadge = ({ size, uid }: { size: number; uid: string }) => (
  <div className="relative" style={{ width: size, height: size }}>
    {/* Multi-layer aura */}
    <div className="absolute inset-[-30%] rounded-full" style={{
      background: "radial-gradient(circle, hsla(43,74%,49%,0.25) 0%, hsla(43,74%,45%,0.08) 40%, transparent 70%)",
      animation: "aura-breathe 2s ease-in-out infinite",
    }} />

    <svg viewBox="0 0 120 120" className="relative z-10 w-full h-full" style={{
      filter: "drop-shadow(0 0 8px hsla(43,74%,49%,0.5)) drop-shadow(0 0 16px hsla(43,74%,49%,0.2))",
    }}>
      <defs>
        <linearGradient id={`g1-${uid}`} x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#b8860b" />
          <stop offset="50%" stopColor="#daa520" />
          <stop offset="100%" stopColor="#8b6914" />
        </linearGradient>
        <radialGradient id={`gc-${uid}`} cx="50%" cy="50%">
          <stop offset="0%" stopColor="#f0e68c" />
          <stop offset="50%" stopColor="#daa520" />
          <stop offset="100%" stopColor="#b8860b" />
        </radialGradient>
      </defs>

      {/* Outer rotating ring */}
      <circle cx="60" cy="60" r="52" fill="none" stroke="#b8860b" strokeWidth="1.5" strokeDasharray="8 12 3 15" opacity="0.4">
        <animateTransform attributeName="transform" type="rotate" from="0 60 60" to="360 60 60" dur="6s" repeatCount="indefinite" />
      </circle>
      {/* Inner counter-rotating ring */}
      <circle cx="60" cy="60" r="48" fill="none" stroke="#8b6914" strokeWidth="1" strokeDasharray="4 8 16 6" opacity="0.3">
        <animateTransform attributeName="transform" type="rotate" from="360 60 60" to="0 60 60" dur="4.5s" repeatCount="indefinite" />
      </circle>

      {/* Energy particles */}
      <g opacity="0.8">
        <circle r="1.5" fill="#fff">
          <animateMotion dur="4s" repeatCount="indefinite" path="M60,20 Q30,40 60,60 Q90,40 60,20" />
          <animate attributeName="opacity" values="0;1;0" dur="2s" repeatCount="indefinite" />
        </circle>
        <circle r="1.5" fill="#d4a944">
          <animateMotion dur="4s" repeatCount="indefinite" begin="1s" path="M60,20 Q90,40 60,60 Q30,40 60,20" />
          <animate attributeName="opacity" values="0;0.8;0" dur="2s" repeatCount="indefinite" begin="1s" />
        </circle>
        <circle r="1.5" fill="#b8860b">
          <animateMotion dur="4s" repeatCount="indefinite" begin="2s" path="M40,30 Q60,50 80,30 Q60,10 40,30" />
          <animate attributeName="opacity" values="0;0.8;0" dur="2s" repeatCount="indefinite" begin="2s" />
        </circle>
      </g>

      {/* Shield body */}
      <path d="M60 18 L95 34 L95 62 Q95 88 60 104 Q25 88 25 62 L25 34 Z" fill={`url(#g1-${uid})`} stroke="#5c4600" strokeWidth="2">
        <animate attributeName="stroke" values="#5c4600;#b8860b;#5c4600" dur="3s" repeatCount="indefinite" />
      </path>
      <path d="M60 24 L89 38 L89 62 Q89 82 60 96 Q31 82 31 62 L31 38 Z" fill="none" stroke="#daa520" strokeWidth="0.8" opacity="0.3" />

      {/* Central gem */}
      <circle cx="60" cy="55" r="16" fill={`url(#gc-${uid})`}>
        <animate attributeName="r" values="14;17;14" dur="1.2s" repeatCount="indefinite" />
      </circle>
      <circle cx="60" cy="55" r="10" fill="none" stroke="#fff" strokeWidth="0.8" opacity="0.6">
        <animateTransform attributeName="transform" type="rotate" from="0 60 55" to="360 60 55" dur="3s" repeatCount="indefinite" />
        <animate attributeName="r" values="10;12;10" dur="1.2s" repeatCount="indefinite" />
      </circle>

      {/* Crown rays */}
      <g>
        <animateTransform attributeName="transform" type="rotate" from="0 60 55" to="360 60 55" dur="8s" repeatCount="indefinite" />
        <line x1="60" y1="35" x2="60" y2="25" stroke="#fff" strokeWidth="2" opacity="0.7" />
        <line x1="42" y1="39" x2="35" y2="32" stroke="#fff" strokeWidth="2" opacity="0.7" />
        <line x1="78" y1="39" x2="85" y2="32" stroke="#fff" strokeWidth="2" opacity="0.7" />
      </g>

      {/* Orbiting particles */}
      <circle r="2.5" fill="#fff">
        <animateMotion dur="3s" repeatCount="indefinite" path="M60,55 m-22,0 a22,22 0 1,1 44,0 a22,22 0 1,1 -44,0" />
        <animate attributeName="opacity" values="0.3;1;0.3" dur="1s" repeatCount="indefinite" />
      </circle>
      <circle r="2" fill="#ffe066">
        <animateMotion dur="3s" repeatCount="indefinite" begin="1.5s" path="M60,55 m-22,0 a22,22 0 1,1 44,0 a22,22 0 1,1 -44,0" />
        <animate attributeName="opacity" values="1;0.3;1" dur="1s" repeatCount="indefinite" />
      </circle>

      {/* Rank number */}
      <circle cx="60" cy="82" r="10" fill="rgba(0,0,0,0.5)" stroke="#a0674a" strokeWidth="1" />
      <text x="60" y="86" textAnchor="middle" fill="#c89872" fontFamily="'Exo 2', 'Roboto', sans-serif" fontSize="12" fontWeight="900">3</text>

      {/* Sweep light effect */}
      <rect x="25" y="18" width="8" height="86" fill="url(#sweep-light)" opacity="0.18" rx="4">
        <animateTransform attributeName="transform" type="translate" values="0,0;60,0;0,0" dur="3s" repeatCount="indefinite" />
        <animate attributeName="opacity" values="0;0.3;0" dur="3s" repeatCount="indefinite" />
      </rect>
      <defs>
        <linearGradient id="sweep-light" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="transparent" />
          <stop offset="50%" stopColor="#fff" />
          <stop offset="100%" stopColor="transparent" />
        </linearGradient>
      </defs>
    </svg>

    {/* Title tag */}
    <div className="absolute -top-3 left-1/2 -translate-x-1/2 whitespace-nowrap">
      <span className="px-2 py-0.5 text-[7px] font-display font-black tracking-[0.15em] rounded-sm border"
        style={{
          background: "linear-gradient(135deg, #daa520, #b8860b)",
          color: "#1a1208",
          borderColor: "#b8860b",
          textShadow: "0 0 3px rgba(218,165,32,0.4)",
          animation: "title-glow-gold 2s ease-in-out infinite",
        }}>
        CHAMPION
      </span>
    </div>
  </div>
);

/* ====== TOP 2 - ELITE - Silver ice storm ====== */
const EliteBadge = ({ size, uid }: { size: number; uid: string }) => (
  <div className="relative" style={{ width: size, height: size }}>
    <div className="absolute inset-[-25%] rounded-full" style={{
      background: "radial-gradient(circle, hsla(215,28%,55%,0.22) 0%, transparent 65%)",
      animation: "aura-breathe 2.4s ease-in-out infinite",
    }} />

    <svg viewBox="0 0 120 120" className="relative z-10 w-full h-full" style={{
      filter: "drop-shadow(0 0 6px hsla(215,28%,55%,0.4)) drop-shadow(0 0 14px hsla(215,28%,55%,0.15))",
    }}>
      <defs>
        <linearGradient id={`s1-${uid}`} x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#8b9dc3" />
          <stop offset="50%" stopColor="#a8b8d8" />
          <stop offset="100%" stopColor="#6b7b9b" />
        </linearGradient>
        <radialGradient id={`sc-${uid}`} cx="50%" cy="50%">
          <stop offset="0%" stopColor="#c8d4e8" />
          <stop offset="50%" stopColor="#95a5c5" />
          <stop offset="100%" stopColor="#6b7b9b" />
        </radialGradient>
      </defs>

      {/* Rotating rings */}
      <circle cx="60" cy="60" r="50" fill="none" stroke="#b8c6e0" strokeWidth="1.2" strokeDasharray="6 14 4 10" opacity="0.45">
        <animateTransform attributeName="transform" type="rotate" from="0 60 60" to="360 60 60" dur="7s" repeatCount="indefinite" />
      </circle>
      <circle cx="60" cy="60" r="46" fill="none" stroke="#8899bb" strokeWidth="0.8" strokeDasharray="3 10 8 12" opacity="0.35">
        <animateTransform attributeName="transform" type="rotate" from="360 60 60" to="0 60 60" dur="5s" repeatCount="indefinite" />
      </circle>

      {/* Ice lightning */}
      <path d="M60 10 L57 22 L64 25 L58 35" fill="none" stroke="#b8d4ff" strokeWidth="1.5" strokeLinecap="round">
        <animate attributeName="opacity" values="0;0;0.8;0;0;0;0.5;0" dur="2.2s" repeatCount="indefinite" />
      </path>
      <path d="M110 60 L98 57 L95 64 L85 58" fill="none" stroke="#b8d4ff" strokeWidth="1.5" strokeLinecap="round">
        <animate attributeName="opacity" values="0;0.6;0;0;0;0.9;0;0" dur="2.6s" repeatCount="indefinite" />
      </path>
      <path d="M10 58 L22 62 L24 55 L35 63" fill="none" stroke="#b8d4ff" strokeWidth="1.5" strokeLinecap="round">
        <animate attributeName="opacity" values="0;0;0;0.7;0;0;0;0.4" dur="2s" repeatCount="indefinite" />
      </path>

      {/* Shield body */}
      <path d="M60 18 L95 34 L95 62 Q95 88 60 104 Q25 88 25 62 L25 34 Z" fill={`url(#s1-${uid})`} stroke="#556677" strokeWidth="2">
        <animate attributeName="stroke" values="#556677;#8b9dc3;#556677" dur="3.5s" repeatCount="indefinite" />
      </path>
      <path d="M60 24 L89 38 L89 62 Q89 82 60 96 Q31 82 31 62 L31 38 Z" fill="none" stroke="#a8b8d8" strokeWidth="0.7" opacity="0.3" />

      {/* Central gem */}
      <circle cx="60" cy="55" r="15" fill={`url(#sc-${uid})`}>
        <animate attributeName="r" values="13;16;13" dur="1.6s" repeatCount="indefinite" />
      </circle>

      {/* Star points */}
      <g>
        <animateTransform attributeName="transform" type="rotate" from="0 60 55" to="360 60 55" dur="10s" repeatCount="indefinite" />
        <polygon points="60,38 62,45 70,45 63,50 66,58 60,53 54,58 57,50 50,45 58,45" fill="#fff" opacity="0.6" />
        <polygon points="60,38 62,45 70,45 63,50 66,58 60,53 54,58 57,50 50,45 58,45" fill="none" stroke="#c8dcff" strokeWidth="0.5" />
      </g>

      {/* Orbiting ice crystal */}
      <circle r="2" fill="#c8dcff">
        <animateMotion dur="3.5s" repeatCount="indefinite" path="M60,55 m-20,0 a20,20 0 1,1 40,0 a20,20 0 1,1 -40,0" />
        <animate attributeName="opacity" values="0.2;1;0.2" dur="1.2s" repeatCount="indefinite" />
      </circle>

      {/* Rank number */}
      <circle cx="60" cy="82" r="10" fill="rgba(0,0,0,0.5)" stroke="#8b9dc3" strokeWidth="1" />
      <text x="60" y="86" textAnchor="middle" fill="#c8d4e8" fontFamily="'Exo 2', 'Roboto', sans-serif" fontSize="12" fontWeight="900">2</text>
    </svg>

    <div className="absolute -top-3 left-1/2 -translate-x-1/2 whitespace-nowrap">
      <span className="px-2 py-0.5 text-[7px] font-display font-black tracking-[0.15em] rounded-sm border"
        style={{
          background: "linear-gradient(135deg, #8b9dc3, #5a6a8a)",
          color: "#0f1419",
          borderColor: "#8b9dc3",
          textShadow: "0 0 3px rgba(139,157,195,0.4)",
          animation: "title-glow-silver 2.4s ease-in-out infinite",
        }}>
        ELITE
      </span>
    </div>
  </div>
);

/* ====== TOP 3 - VETERAN - Bronze fire ====== */
const VeteranBadge = ({ size, uid }: { size: number; uid: string }) => (
  <div className="relative" style={{ width: size, height: size }}>
    <div className="absolute inset-[-22%] rounded-full" style={{
      background: "radial-gradient(circle, hsla(25,55%,45%,0.22) 0%, transparent 60%)",
      animation: "aura-breathe 2.8s ease-in-out infinite",
    }} />

    <svg viewBox="0 0 120 120" className="relative z-10 w-full h-full" style={{
      filter: "drop-shadow(0 0 5px hsla(25,55%,45%,0.4)) drop-shadow(0 0 12px hsla(25,55%,45%,0.15))",
    }}>
      <defs>
        <linearGradient id={`b1-${uid}`} x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#a0674a" />
          <stop offset="50%" stopColor="#b8814a" />
          <stop offset="100%" stopColor="#7a5230" />
        </linearGradient>
        <radialGradient id={`bc-${uid}`} cx="50%" cy="50%">
          <stop offset="0%" stopColor="#c89872" />
          <stop offset="50%" stopColor="#a0674a" />
          <stop offset="100%" stopColor="#7a5230" />
        </radialGradient>
      </defs>

      {/* Rotating ring */}
      <circle cx="60" cy="60" r="50" fill="none" stroke="#a0674a" strokeWidth="1" strokeDasharray="5 16 8 10" opacity="0.35">
        <animateTransform attributeName="transform" type="rotate" from="0 60 60" to="360 60 60" dur="8s" repeatCount="indefinite" />
      </circle>

      {/* Fire sparks */}
      <path d="M58 12 L56 22 L62 24 L57 32" fill="none" stroke="#c89872" strokeWidth="1.4" strokeLinecap="round">
        <animate attributeName="opacity" values="0;0;0.6;0;0;0.35;0;0" dur="2.4s" repeatCount="indefinite" />
      </path>
      <path d="M108 58 L98 56 L96 62 L88 57" fill="none" stroke="#c89872" strokeWidth="1.4" strokeLinecap="round">
        <animate attributeName="opacity" values="0;0.45;0;0;0;0;0.7;0" dur="2.8s" repeatCount="indefinite" />
      </path>

      {/* Shield body */}
      <path d="M60 18 L95 34 L95 62 Q95 88 60 104 Q25 88 25 62 L25 34 Z" fill={`url(#g3-${uid})`} stroke="#664422" strokeWidth="2">
        <animate attributeName="stroke" values="#664422;#a0674a;#664422" dur="3s" repeatCount="indefinite" />
      </path>
      <path d="M60 24 L89 38 L89 62 Q89 82 60 96 Q31 82 31 62 L31 38 Z" fill="none" stroke="#b8814a" strokeWidth="0.8" opacity="0.3" />

      {/* Central gem */}
      <circle cx="60" cy="55" r="14" fill={`url(#bc-${uid})`}>
        <animate attributeName="r" values="12;15;12" dur="1.8s" repeatCount="indefinite" />
      </circle>

      {/* Flame emblem */}
      <g>
        <animateTransform attributeName="transform" type="rotate" from="0 60 55" to="360 60 55" dur="12s" repeatCount="indefinite" />
        <path d="M60 40 Q55 48 60 55 Q65 48 60 40" fill="#c89872" opacity="0.6" />
        <path d="M54 48 Q52 53 54 58" fill="none" stroke="#b8814a" strokeWidth="1.5" strokeLinecap="round" opacity="0.5" />
        <path d="M66 48 Q68 53 66 58" fill="none" stroke="#b8814a" strokeWidth="1.5" strokeLinecap="round" opacity="0.5" />
      </g>

      {/* Orbiting ember */}
      <circle r="1.8" fill="#c89872">
        <animateMotion dur="4s" repeatCount="indefinite" path="M60,55 m-18,0 a18,18 0 1,1 36,0 a18,18 0 1,1 -36,0" />
        <animate attributeName="opacity" values="0.3;0.8;0.3" dur="1.3s" repeatCount="indefinite" />
      </circle>

      {/* Rank number */}
      <circle cx="60" cy="82" r="10" fill="rgba(0,0,0,0.5)" stroke="#a0674a" strokeWidth="1" />
      <text x="60" y="86" textAnchor="middle" fill="#c89872" fontFamily="'Exo 2', 'Roboto', sans-serif" fontSize="12" fontWeight="900">3</text>
    </svg>

    <div className="absolute -top-3 left-1/2 -translate-x-1/2 whitespace-nowrap">
      <span className="px-2 py-0.5 text-[7px] font-display font-black tracking-[0.15em] rounded-sm border"
        style={{
          background: "linear-gradient(135deg, #b8814a, #7a5230)",
          color: "#1a0f08",
          borderColor: "#a0674a",
          textShadow: "0 0 3px rgba(160,103,74,0.4)",
          animation: "title-glow-bronze 2.8s ease-in-out infinite",
        }}>
        ◆ VETERAN ◆
      </span>
    </div>
  </div>
);

export default RankBadge;
