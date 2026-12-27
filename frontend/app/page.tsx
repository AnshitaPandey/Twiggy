"use client";
import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { Genie, Icon } from "./Art";
import Login from "./Login";
import Profile from "./Profile";
import { speak, useVoice } from "./useVoice";
import { ApiError, Cart, ChatEvent, Order, request, streamChat } from "../lib/api";

type Entry = { kind: "you" | "genie" | "tool" | "error"; text: string };
const STEPS = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];
const label = (s: string) => s.replaceAll("_", " ").toLowerCase();

type Chat = { id: string | null; title: string; log: Entry[] };
const DIETS = [["veg", "Vegetarian"], ["eggetarian", "Eggetarian"], ["jain", "Jain"], ["nonveg", "Non-veg"]];
const rich = (t: string) => t.split("**").map((x, i) => (i % 2 ? <b key={i}>{x}</b> : x));

export default function Home() {
  const [token, setToken] = useState<string | null>(null);
  const [log, setLog] = useState<Entry[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState(false);
  const [cartOpen, setCartOpen] = useState(false);
  const [cart, setCart] = useState<Cart | null>(null);
  const cartKey = cart?.items.map((i) => `${i.dish_id}:${i.quantity}`).join() ?? "";
  useEffect(() => setCartOpen(!!cartKey), [cartKey]); // show the cart whenever it changes
  const [orders, setOrders] = useState<Order[]>([]);
  const [tab, setTab] = useState<"chat" | "orders" | "profile">("chat");
  const [me, setMe] = useState<{ id: string; diet: string } | null>(null);
  const [chats, setChats] = useState<Chat[]>([]);
  const [current, setCurrent] = useState(0);
  const session = useRef<string | null>(null);
  const [readAloud, setReadAloud] = useState(false);
  const aloud = useRef(false); // read inside a stream that started earlier
  const voice = useVoice((heard) => setText(heard.slice(0, 500)));
  const end = useRef<HTMLDivElement>(null);

  const logout = useCallback(() => {
    localStorage.removeItem("token");
    session.current = null;
    setToken(null);
    setLog([]);
    setCart(null);
    setOrders([]);
    setPending(false);
    setMe(null);
    setChats([]);
    setTab("chat");
  }, []);

  const refresh = useCallback(async () => {
    if (!token) return;
    try {
      const [c, o] = await Promise.all([request("/api/cart", token), request("/api/orders", token)]);
      setCart(await c.json());
      setOrders((await o.json()).orders);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) logout();
    }
  }, [token, logout]);

  useEffect(() => {
    setToken(localStorage.getItem("token"));
  }, []);
  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 10000); // order status moves on the server
    return () => clearInterval(timer);
  }, [refresh]);
  useEffect(() => {
    // Braces matter: newer browsers return a Promise here, and an effect must not return it.
    end.current?.scrollIntoView({ block: "nearest" });
  }, [log, pending]);

  // Chat history is saved in this browser, separately for each user.
  useEffect(() => {
    if (!token) return;
    request("/api/auth/me", token).then((r) => r.json()).then((user) => {
      let saved: Chat[] = [];
      try { saved = JSON.parse(localStorage.getItem(`chats:${user.id}`) ?? "[]"); } catch {}
      setChats(saved);
      setCurrent(saved.length);
      setMe(user);
    }).catch(logout);
  }, [token, logout]);
  useEffect(() => {
    if (!me || !log.length) return;
    const title = log.find((m) => m.kind === "you")?.text.slice(0, 30) ?? "Chat";
    setChats((all) => {
      const next = [...all];
      next[current] = { id: session.current, title, log };
      try { localStorage.setItem(`chats:${me.id}`, JSON.stringify(next)); } catch {}
      return next;
    });
  }, [log, current, me]);
  useEffect(() => { // the diet may have been changed on the profile page
    if (token && tab === "chat") request("/api/auth/me", token).then((r) => r.json()).then(setMe).catch(() => {});
  }, [tab, token]);

  const add = (kind: Entry["kind"], value: string) => setLog((l) => [...l, { kind, text: value }]);

  function onEvent(e: ChatEvent) {
    if (e.type === "session") session.current = e.session_id!;
    else if (e.type === "tool_call") add("tool", label(e.name!));
    else if (e.type === "tool_result") {
      if (!e.ok) add("tool", e.summary!);
      refresh();
    } else if (e.type === "preview") setPending(true);
    else if (e.type === "order") setPending(false);
    else if (e.type === "message") {
      add("genie", e.text!);
      if (aloud.current) speak(e.text!);
    }
    else if (e.type === "error") add("error", e.message!);
  }

  async function send(message: string) {
    if (!token || busy || !message.trim()) return;
    voice.stop();
    setBusy(true);
    setText("");
    add("you", message);
    if (message !== "yes") setPending(false); // the server also drops the old preview
    try {
      await streamChat(token, message, session.current, false, onEvent);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) logout();
      else add("error", (err as Error).message);
    } finally {
      setBusy(false);
      refresh();
    }
  }

  async function act(path: string, method: string) {
    try {
      await request(path, token, method);
      setPending(false);
    } catch (err) {
      add("error", (err as Error).message);
    }
    refresh();
  }

  function openChat(index: number) {
    session.current = chats[index]?.id ?? null;
    setCurrent(index);
    setLog(chats[index]?.log ?? []);
    setPending(false);
    setTab("chat");
  }

  async function chooseDiet(diet: string) {
    try {
      setMe(await (await request("/api/auth/me", token, "PATCH", { diet })).json());
      openChat(chats.length); // a new chat, so earlier filters do not carry over
      refresh();
    } catch (err) {
      add("error", (err as Error).message);
    }
  }

  if (!token) return <Login onToken={(t) => { localStorage.setItem("token", t); setToken(t); }} />;

  return (
    <div className="app">
      <nav>
        <Genie />
        <h1 className="brand">Twiggy <span>Genie</span></h1>
        <button className="new" onClick={() => openChat(chats.length)} disabled={busy}>+ New Chat</button>
        {([["chat", "Chat"], ["orders", "My Orders"], ["profile", "Profile"]] as const).map(([t, name]) => (
          <button key={t} className={tab === t ? "nav on" : "nav"} onClick={() => setTab(t)}>
            <Icon name={t === "profile" ? "user" : t} />{name}
          </button>
        ))}
        {chats.length > 0 && <h2>✦ Recent chats</h2>}
        <div className="history">
          {chats.map((c, i) => (
            <button key={i} disabled={busy} className={i === current ? "recent on" : "recent"} onClick={() => openChat(i)}>
              <span>{c?.title}</span>›
            </button>
          )).reverse()}
        </div>
        <button className="nav out" onClick={logout}><Icon name="logout" />Log out</button>
      </nav>
      {tab === "profile" && <Profile token={token} />}
      {tab === "orders" && (
        <section className="page">
          <h2>My orders</h2>
          {!orders.length && <p className="hint">No orders yet.</p>}
          {orders.map((o) => (
            <div className="card" key={o.order_id}>
              <h2>{o.restaurant_name}, ₹{o.total}</h2>
              {o.status === "CANCELLED" ? <p className="warn">Cancelled</p> : (
                <ol>{STEPS.map((x, n) => <li key={x} className={n <= STEPS.indexOf(o.status) ? "done" : ""}>{label(x)}</li>)}</ol>
              )}
              {o.can_cancel && <button className="quiet" onClick={() => act(`/api/orders/${o.order_id}/cancel`, "POST")}>Cancel order</button>}
            </div>
          ))}
        </section>
      )}
      <main className="shop" hidden={tab !== "chat"}>
      <section className="chat">
        <div className="diets">
          {DIETS.map(([value, name]) => (
            <button key={value} disabled={busy} className={me?.diet === value ? "on" : "quiet"} onClick={() => chooseDiet(value)}>{name}</button>
          ))}
          <button className="quiet cartbtn" aria-expanded={cartOpen} onClick={() => setCartOpen(!cartOpen)}>
            <Icon name="orders" />
            {cart?.items.length ? `${cart.items.reduce((n, i) => n + i.quantity, 0)} · ₹${cart.total}` : "Cart"}
          </button>
          <button className="avatar me" aria-label="Open profile" onClick={() => setTab("profile")}><Icon name="user" /></button>
        </div>
        {cartOpen && (
        <div className="bill">
          <h2>{cart?.restaurant_name ?? "Your cart"}</h2>
          {!cart?.items.length && <p className="hint">Ask Genie to add a dish.</p>}
          {cart?.items.map((i) => (
            <div className="line" key={i.dish_id}>
              <span>{i.quantity} × {i.name}{i.blocked_reason && <em className="error"> not safe for you</em>}</span>
              <span>₹{i.line_total}</span>
              <button className="link" disabled={busy} onClick={() => act(`/api/cart/items/${i.dish_id}`, "DELETE")}>Remove</button>
            </div>
          ))}
          {!!cart?.items.length && <p className="total"><span>Total, about {cart.eta_minutes} min</span><span>₹{cart.total}</span></p>}
          {cart?.warnings.map((w) => <p key={w} className="warn">{w.replace(/^[A-Z_]+: /, "")}</p>)}
        </div>
        )}
        <div className="log" aria-live="polite">
          {log.length === 0 && <p className="hint">Hungry? Try “something spicy under ₹300”.</p>}
          {log.map((m, i) => (
            <div key={i} className={`row ${m.kind}`}>
              {m.kind === "genie" && <span className="avatar"><Genie /></span>}
              <p>{rich(m.text)}</p>
              {m.kind === "you" && <span className="avatar"><Icon name="user" /></span>}
            </div>
          ))}
          {pending && !busy && (
            <div className="confirm">
              <button onClick={() => send("yes")}>Yes, place order</button>
              <button className="quiet" onClick={() => send("no")}>No</button>
            </div>
          )}
          {busy && <p className="hint">Working…</p>}
          <div ref={end} />
        </div>
        <form onSubmit={(e: FormEvent) => { e.preventDefault(); send(text); }}>
          <input value={text} onChange={(e) => setText(e.target.value)} maxLength={500} placeholder="What would you like to eat?" aria-label="Message" />
          {voice.supported && (
            <button type="button" className={voice.listening ? "" : "quiet"} onClick={voice.toggle}
              aria-label={voice.listening ? "Stop listening" : "Speak your message"}>
              <Icon name={voice.listening ? "stop" : "mic"} />
            </button>
          )}
          <button type="button" className="quiet" aria-pressed={readAloud} aria-label="Read replies aloud"
            onClick={() => { aloud.current = !readAloud; setReadAloud(!readAloud); window.speechSynthesis?.cancel(); }}>
            <Icon name={readAloud ? "sound" : "mute"} />
          </button>
          <button disabled={busy}><Icon name="send" />Send</button>
        </form>
        {voice.problem && <p className="warn">{voice.problem}</p>}
      </section>

    </main>
    </div>
  );
}