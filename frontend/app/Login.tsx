"use client";
import { FormEvent, useState } from "react";
import { request } from "../lib/api";

const ALLERGENS = ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"];
export default function Login({ onToken }: { onToken: (t: string) => void }) {
  const [signup, setSignup] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const body: Record<string, unknown> = { email: f.get("email"), password: f.get("password") };
    if (signup) {
      Object.assign(body, {
        diet: "veg", city: "Bengaluru", allergens: f.getAll("allergens"),
      });
    }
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
    <form className="login" onSubmit={submit}>
      <h1>Twiggy Genie</h1>
      <label>Email<input name="email" type="email" required /></label>
      <label>Password<input name="password" type="password" minLength={6} required /></label>
      {signup && (
        <>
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
      <button type="button" className="link" onClick={() => setSignup(!signup)}>
        {signup ? "I already have an account" : "Create a new account"}
      </button>
    </form>
  );
}