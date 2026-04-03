import React from "react";

export const ChickenMascot: React.FC<{ className?: string; mood?: "happy" | "dizzy" }> = ({ className = "", mood = "happy" }) => (
  <svg viewBox="0 0 120 120" className={className} fill="none" xmlns="http://www.w3.org/2000/svg">
    {/* Body */}
    <ellipse cx="60" cy="72" rx="35" ry="30" fill="#FFFBEB" stroke="#2D3436" strokeWidth="2.5" />
    {/* Wing */}
    <path d="M30 65 Q20 75 30 85 Q40 80 35 70Z" fill="#FB923C" stroke="#2D3436" strokeWidth="2" />
    {/* Head */}
    <circle cx="60" cy="40" r="18" fill="#FFFBEB" stroke="#2D3436" strokeWidth="2.5" />
    {/* Comb */}
    <path d="M52 24 Q55 15 60 22 Q65 15 68 24" fill="#EF4444" stroke="#2D3436" strokeWidth="2" />
    {/* Beak */}
    <path d="M70 40 L80 38 L70 44Z" fill="#FB923C" stroke="#2D3436" strokeWidth="2" />
    {/* Eyes */}
    {mood === "happy" ? (
      <>
        <circle cx="54" cy="37" r="3" fill="#2D3436" />
        <circle cx="66" cy="37" r="3" fill="#2D3436" />
        <path d="M50 47 Q60 53 70 47" stroke="#2D3436" strokeWidth="2" fill="none" strokeLinecap="round" />
      </>
    ) : (
      <>
        <path d="M51 35 L57 39 M57 35 L51 39" stroke="#2D3436" strokeWidth="2" />
        <path d="M63 35 L69 39 M69 35 L63 39" stroke="#2D3436" strokeWidth="2" />
        <circle cx="60" cy="48" r="3" fill="#2D3436" />
      </>
    )}
    {/* Legs */}
    <line x1="50" y1="100" x2="45" y2="115" stroke="#FB923C" strokeWidth="3" strokeLinecap="round" />
    <line x1="70" y1="100" x2="75" y2="115" stroke="#FB923C" strokeWidth="3" strokeLinecap="round" />
    {/* Feet */}
    <path d="M38 115 L45 115 L50 112" stroke="#FB923C" strokeWidth="2.5" fill="none" strokeLinecap="round" />
    <path d="M68 112 L75 115 L82 115" stroke="#FB923C" strokeWidth="2.5" fill="none" strokeLinecap="round" />
  </svg>
);

export const KampungHouse: React.FC<{ className?: string }> = ({ className = "" }) => (
  <svg viewBox="0 0 140 120" className={className} fill="none" xmlns="http://www.w3.org/2000/svg">
    {/* Stilts */}
    <line x1="30" y1="75" x2="30" y2="115" stroke="#8B4513" strokeWidth="3" />
    <line x1="110" y1="75" x2="110" y2="115" stroke="#8B4513" strokeWidth="3" />
    <line x1="55" y1="75" x2="55" y2="115" stroke="#8B4513" strokeWidth="3" />
    <line x1="85" y1="75" x2="85" y2="115" stroke="#8B4513" strokeWidth="3" />
    {/* House body */}
    <rect x="20" y="50" width="100" height="30" rx="3" fill="#DEB887" stroke="#2D3436" strokeWidth="2" />
    {/* Roof */}
    <path d="M10 52 L70 15 L130 52Z" fill="#8B4513" stroke="#2D3436" strokeWidth="2" />
    {/* Door */}
    <rect x="58" y="58" width="14" height="20" rx="2" fill="#654321" stroke="#2D3436" strokeWidth="1.5" />
    {/* Window */}
    <rect x="85" y="58" width="12" height="10" rx="1" fill="#BAE6FD" stroke="#2D3436" strokeWidth="1.5" />
    <line x1="91" y1="58" x2="91" y2="68" stroke="#2D3436" strokeWidth="1" />
    <line x1="85" y1="63" x2="97" y2="63" stroke="#2D3436" strokeWidth="1" />
    {/* Ground line */}
    <path d="M5 116 Q35 112 70 116 Q105 120 135 116" stroke="#4ADE80" strokeWidth="2" fill="none" />
  </svg>
);

export const CoconutTree: React.FC<{ className?: string }> = ({ className = "" }) => (
  <svg viewBox="0 0 80 140" className={className} fill="none" xmlns="http://www.w3.org/2000/svg">
    {/* Trunk */}
    <path d="M40 130 Q38 90 42 60 Q44 40 40 30" stroke="#8B4513" strokeWidth="5" fill="none" strokeLinecap="round" />
    {/* Leaves */}
    <path d="M40 30 Q20 10 5 25" stroke="#22C55E" strokeWidth="3" fill="none" strokeLinecap="round" />
    <path d="M40 30 Q60 5 75 20" stroke="#22C55E" strokeWidth="3" fill="none" strokeLinecap="round" />
    <path d="M40 30 Q30 5 40 0" stroke="#22C55E" strokeWidth="3" fill="none" strokeLinecap="round" />
    <path d="M40 30 Q55 15 65 5" stroke="#22C55E" strokeWidth="3" fill="none" strokeLinecap="round" />
    <path d="M40 30 Q25 15 15 5" stroke="#22C55E" strokeWidth="3" fill="none" strokeLinecap="round" />
    {/* Coconuts */}
    <circle cx="38" cy="33" r="4" fill="#8B4513" stroke="#2D3436" strokeWidth="1.5" />
    <circle cx="44" cy="35" r="3.5" fill="#8B4513" stroke="#2D3436" strokeWidth="1.5" />
  </svg>
);

export const SmallTruck: React.FC<{ className?: string }> = ({ className = "" }) => (
  <svg viewBox="0 0 100 60" className={className} fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="5" y="15" width="45" height="25" rx="3" fill="#BAE6FD" stroke="#2D3436" strokeWidth="2" />
    <rect x="50" y="25" width="35" height="15" rx="2" fill="#FB923C" stroke="#2D3436" strokeWidth="2" />
    <rect x="55" y="28" width="10" height="8" rx="1" fill="#BAE6FD" stroke="#2D3436" strokeWidth="1.5" />
    <circle cx="20" cy="45" r="7" fill="#2D3436" />
    <circle cx="20" cy="45" r="3" fill="#E8E0D0" />
    <circle cx="70" cy="45" r="7" fill="#2D3436" />
    <circle cx="70" cy="45" r="3" fill="#E8E0D0" />
  </svg>
);

export const PaddyField: React.FC<{ className?: string }> = ({ className = "" }) => (
  <svg viewBox="0 0 200 40" className={className} fill="none" xmlns="http://www.w3.org/2000/svg">
    {[0, 25, 50, 75, 100, 125, 150, 175].map((x) => (
      <g key={x}>
        <path d={`M${x + 10} 35 Q${x + 12} 20 ${x + 10} 10`} stroke="#4ADE80" strokeWidth="1.5" fill="none" />
        <path d={`M${x + 10} 18 Q${x + 5} 12 ${x + 2} 8`} stroke="#4ADE80" strokeWidth="1" fill="none" />
        <path d={`M${x + 10} 18 Q${x + 15} 12 ${x + 18} 8`} stroke="#4ADE80" strokeWidth="1" fill="none" />
      </g>
    ))}
  </svg>
);
