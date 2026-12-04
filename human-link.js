// Live link from the browser lab to the human rating server. Owner: Jaden. See AGENTS.md.
//
// When the lab is opened from the rating server (python rating/server.py, then
// http://localhost:8765/browser.html), every candidate is sent there as it is
// made, so people can rate a run while it evolves. The server answers with the
// learned judge's opinion of the candidate, and once that judge has proved
// itself on held-out human picks, its score is blended into the candidate's
// score. Opened any other way (GitHub Pages, python -m http.server) no rating
// server answers and none of this does anything.
//
// To point a lab hosted elsewhere at a rating server: browser.html?ratings=http://localhost:8765
const asked = new URLSearchParams(location.search).get("ratings");
const run = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
let base = null;      // null = no rating server found
export let judge = null;

/** Call once at the start of a run. Resolves to the judge's status, or null if there is no rating server. */
export async function connect() {
  base = null; judge = null;
  const candidate = asked ? asked.replace(/\/$/, "") : "";
  try {
    const r = await fetch(candidate + "/api/judge", { signal: AbortSignal.timeout(2000) });
    if (r.ok && (r.headers.get("content-type") || "").includes("json")) { judge = await r.json(); base = candidate; }
  } catch { /* no server: stay off */ }
  return judge;
}

/** H3: how much the learned judge decides, 0.3 to 1. Grows with held-out accuracy above the bar
 *  it had to beat (0.55 or the lab's own accuracy) and with vote count (full at 200 votes).
 *  Pure function of the /api/judge status; E.human, when set, overrides it. */
export function judgeWeight(j, E) {
  if (E?.human != null) return Math.max(0, Math.min(1, E.human));
  if (!j?.active || j.accuracy == null) return 0.3;
  const bar = Math.max(0.55, j.baseline ?? 0);
  const evidence = Math.max(0, Math.min(1, (j.accuracy - bar) / (0.9 - bar)));
  const votes = Math.max(0, Math.min(1, (j.votes || 0) / 200));
  return 0.3 + 0.7 * evidence * votes;
}

/** Send one candidate; when the learned judge is trusted, blend its score into x.score.
 *  E.human (0..1), if set, fixes the weight; otherwise judgeWeight() (H3) chooses it. It is the weight given to the human-preference score. */
export async function submit(x, E) {
  if (base === null) return;
  try {
    const { image, silhouette, human, ...rest } = x;  // the server needs geometry and the embedding, not the pictures
    const r = await fetch(base + "/api/candidates", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ run, candidates: [rest] }) });
    if (!r.ok) throw new Error(await r.text());
    const d = await r.json();
    judge = d.judge;
    x.human = d.results[0].human;       // {score: 0..1 or null, active: bool}; exported with the run
    x.ratingId = d.results[0].id;
    if (x.human.active && x.score != null) {
      // Recognizability still gates: below the floor (the blind guess missed the intended family) the judge keeps 0.3.
      const w = x.visual && x.visual.fidelity === 0 ? Math.min(0.3, judgeWeight(judge, E)) : judgeWeight(judge, E);
      x.machineScore = x.score;         // the lab's own score, kept for comparison
      x.score = (1 - w) * x.score + w * x.human.score;
    }
  } catch (e) {
    console.warn("human-link: could not reach the rating server, carrying on without it:", e.message);
    base = null;
  }
}

/** One line for the lab's status bar. */
export function describe() {
  if (base === null) return "";
  return " · human ratings: " + (judge?.reason || "connected");
}
