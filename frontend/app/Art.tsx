const PATHS = {
  chat: "M4 5h16v11H9l-5 4z",
  orders: "M3 4h2l2.5 11h10L20 7H6M9 20h.01M17 20h.01",
  user: "M12 4a4 4 0 100 8 4 4 0 000-8zM4 21c1-8 15-8 16 0",
  logout: "M10 4H4v16h6M9 12h11m-4-4l4 4-4 4",
  mic: "M9 6a3 3 0 016 0v5a3 3 0 01-6 0zM5 11c0 9 14 9 14 0M12 18v3",
  stop: "M7 7h10v10H7z",
  sound: "M4 9h4l5-4v14l-5-4H4zM16 9c2 2 2 4 0 6",
  mute: "M4 9h4l5-4v14l-5-4H4zM16 9l5 6m0-6l-5 6",
  send: "M3 11l18-8-8 18-2-8z",
  mail: "M3 6h18v12H3zM3 7l9 7 9-7",
  lock: "M6 11h12v9H6zM9 11V8a3 3 0 016 0v3",
};

export function Icon({ name }: { name: keyof typeof PATHS }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}

export function Genie() {
  return (
    <svg className="genie-art" viewBox="0 0 64 64" aria-hidden="true">
      <path d="M32 20C32 10 40 6 48 7c-1 9-8 13-16 13zM32 20c0-7-6-11-13-10 1 7 6 10 13 10z" fill="#6aa83a" />
      <rect x="10" y="20" width="44" height="36" rx="17" fill="#14502a" stroke="#f4faef" strokeWidth="2" />
      <rect x="17" y="28" width="30" height="21" rx="10" fill="#f4faef" />
      <circle cx="26" cy="36" r="3" fill="#10301c" />
      <path d="M35 37q3-4 6 0M27 42q5 4 10 0" fill="none" stroke="#10301c" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  );
}
