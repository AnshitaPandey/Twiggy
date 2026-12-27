"use client";
import { FormEvent, useState } from "react";
import { Genie, Icon } from "./Art";
import { request } from "../lib/api";

const CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];
const ALLERGENS = ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"];

export default function Login({ onToken }: { onToken: (t: string) => void }) {
  const [signup, setSignup] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const body: Record<string, unknown> = { email: f.get("email"), password: f.get("password") };
    if (signup) Object.assign(body, {
      diet: "veg", city: f.get("city"), allergens: f.getAll("allergens"), address: { line1: String(f.get("line1")).trim() },
    });
    setBusy(true);
    setError("");
    try {
      const res = await request(`/api/auth/${signup ? "signup" : "login"}`, null, "POST", body);
      onToken((await res.json()).access_token);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="welcome">
      <Genie />
      <h1 className="brand">Twiggy <span>Genie</span></h1>
      <p className="tagline">Your smart companion for food, weather and more!</p>
      <form className="login" onSubmit={submit}>
        <h2>{signup ? "Create your account" : "Welcome back!"}</h2>
        <p>{signup ? "Where should we deliver?" : "Log in to continue your journey"}</p>
        <label className="field"><Icon name="mail" />
          <input name="email" type="email" placeholder="Email" aria-label="Email" required />
        </label>
        <label className="field"><Icon name="lock" />
          <input name="password" type="password" placeholder="Password" aria-label="Password" minLength={6} required />
        </label>
        {signup && (
          <>
          <input name="line1" placeholder="Delivery address" aria-label="Delivery address" maxLength={200} pattern=".*\S.*" required />
          <select name="city" aria-label="City">{CITIES.map((c) => <option key={c}>{c}</option>)}</select>
          <fieldset>
            <legend>Allergies</legend>
            {ALLERGENS.map((a) => (
              <label key={a} className="check"><input type="checkbox" name="allergens" value={a} />{a.replace("_", " ")}</label>
            ))}
          </fieldset>
          </>
        )}
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{signup ? "Create account" : "Log in"}</button>
        <div className="or">or</div>
        <button type="button" className="link" onClick={() => setSignup(!signup)}>
          {signup ? "I already have an account" : "Create a new account"}
        </button>
      </form>
    </main>
  );
}