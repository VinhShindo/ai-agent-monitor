import RankBadge from "./RankBadge";

interface PodiumCardProps {
  rank: 1 | 2 | 3;
  name: string;
  gpa: number;
  avatar: string;
}

const rankConfig = {
  1: {
    height: "h-44",
    color: "text-gold",
    delay: "0.4s",
    label: "1ST",
    avatarRing: "ring-4 ring-gold/40",
    glow: "glow-gold",
    podiumColor: "from-yellow-700/60 to-yellow-900/40",
    border: "border-gold/30",
  },
  2: {
    height: "h-32",
    color: "text-silver",
    delay: "0.6s",
    label: "2ND",
    avatarRing: "ring-4 ring-silver/40",
    glow: "glow-silver",
    podiumColor: "from-slate-600/50 to-slate-800/40",
    border: "border-silver/25",
  },
  3: {
    height: "h-24",
    color: "text-bronze",
    delay: "0.8s",
    label: "3RD",
    avatarRing: "ring-4 ring-bronze/40",
    glow: "glow-bronze",
    podiumColor: "from-orange-800/50 to-orange-950/40",
    border: "border-bronze/25",
  },
};

const PodiumCard = ({ rank, name, gpa, avatar }: PodiumCardProps) => {
  const config = rankConfig[rank];

  return (
    <div
      className="flex flex-col items-center"
      style={{
        animation: `podium-rise 0.8s cubic-bezier(0.34, 1.56, 0.64, 1) ${config.delay} both`,
      }}
    >
      {/* Badge */}
      <div style={{ animation: "float 3s ease-in-out infinite" }}>
        <RankBadge rank={rank} size={rank === 1 ? 90 : 76} />
      </div>

      {/* Avatar */}
      <div className="relative mb-3 mt-1">
        <div className={`w-20 h-20 rounded-full overflow-hidden ${config.avatarRing} ${config.glow}`}>
          <img src={avatar} alt={name} className="w-full h-full object-cover" />
        </div>
        <div className="absolute inset-0 rounded-full overflow-hidden pointer-events-none">
          <div
            className="absolute inset-0 bg-gradient-to-r from-transparent via-white/20 to-transparent"
            style={{ animation: "sparkle 3s linear infinite" }}
          />
        </div>
      </div>

      {/* Name & GPA */}
      <p className={`font-display text-sm font-bold ${config.color} text-center max-w-[120px] leading-tight`}>
        {name}
      </p>
      <p className={`font-display text-lg font-black ${config.color} mt-1`}>
        {gpa.toFixed(2)}
      </p>

      {/* Podium block */}
      <div
        className={`${config.height} w-28 mt-3 rounded-t-xl bg-gradient-to-b ${config.podiumColor} border-t-2 ${config.border} flex items-start justify-center pt-3 relative overflow-hidden`}
      >
        <span className={`font-display text-2xl font-black ${config.color} opacity-80`}>
          {config.label}
        </span>
        <div className="absolute inset-0 pointer-events-none">
          <div
            className="absolute inset-0 bg-gradient-to-r from-transparent via-white/5 to-transparent"
            style={{ animation: "sparkle 4s linear infinite 1s" }}
          />
        </div>
      </div>
    </div>
  );
};

export default PodiumCard;
