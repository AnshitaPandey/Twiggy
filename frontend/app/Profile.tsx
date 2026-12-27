"use client";
import { FormEvent, useEffect, useState } from "react";
import { request } from "../lib/api";

const ALLERGENS = ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"];
const CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];
type User = { email: string; diet: string; city: string | null; allergens: string[]; default_budget: number | null; address: { line1?: string } | null };

export default function Profile({ token }: { token: string }) {
  const [user, setUser] = useState<User | null>(null);
  const [note, setNote] = useState("");

  useEffect(() => {
    request("/api/auth/me", token).then((r) => r.json()).then(setUser).catch((e) => setNote(e.message));
  }, [token]);

  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const line1 = String(f.get("line1") ?? "").trim();
    try {
      await request("/api/auth/me", token, "PATCH", {
        diet: f.get("diet"), city: f.get("city"), allergens: f.getAll("allergens"), default_budget: Number(f.get("budget")) || null,
        address: { line1 },
      });
      setNote("Saved");
    } catch (err) {
      setNote((err as Error).message);
    }
  }

  if (!user) return <section className="page">{note || "Loading…"}</section>;
  return (
    <form className="page card" onSubmit={save}>
      <h2>{user.email}</h2>
      <label>Diet
        <select name="diet" defaultValue={user.diet}>
          <option value="nonveg">Everything</option>
          <option value="veg">Vegetarian</option>
          <option value="eggetarian">Eggetarian</option>
          <option value="jain">Jain</option>
        </select>
      </label>
      <label>City
        <select name="city" defaultValue={user.city ?? "Bengaluru"}>{CITIES.map((c) => <option key={c}>{c}</option>)}</select>
      </label>
      <label>Delivery address<input name="line1" defaultValue={user.address?.line1 ?? ""} maxLength={200} pattern=".*\S.*" required /></label>
      <label>Default budget in ₹ (optional)<input name="budget" type="number" min={1} defaultValue={user.default_budget ?? ""} /></label>
      <fieldset>
        <legend>Allergies</legend>
        {ALLERGENS.map((a) => (
          <label key={a} className="check">
            <input type="checkbox" name="allergens" value={a} defaultChecked={user.allergens.includes(a)} />{a.replace("_", " ")}
          </label>
        ))}
      </fieldset>
      <button>Save</button>
      {note && <p role="status">{note}</p>}
    </form>
  );
}