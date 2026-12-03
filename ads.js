// Joke "ads" for the human rating game (rating/). Owner: Jaden. See AGENTS.md.
// COORD(jaden): loaded by one <script> line at the end of browser.html and
// index.html. Everything here is an overlay or a block before <header>; it
// reads and changes nothing in the lab. Delete that one line to switch it off.
// None of these are real ads: every one links to rating/ in this repo.
const GAME = new URL("rating/", import.meta.url).href;
const seen = k => sessionStorage.getItem("candy-ad-" + k);
const dismiss = k => sessionStorage.setItem("candy-ad-" + k, "1");

const css = `
.cad,.cad *{box-sizing:border-box}
.cad a{color:inherit;text-decoration:none}
.cad-x{position:absolute;top:2px;right:4px;border:0;background:none;font:700 15px Arial,sans-serif;cursor:pointer;color:inherit;opacity:.7;padding:2px 5px;line-height:1}
.cad-x:hover{opacity:1}
.cad-tag{position:absolute;bottom:1px;right:5px;font:9px Arial,sans-serif;opacity:.65;letter-spacing:.3px}
@keyframes cad-blink{50%{opacity:.15}}
@keyframes cad-stripes{to{background-position:56.57px 0}}
@keyframes cad-wiggle{0%,100%{transform:rotate(-2deg)}50%{transform:rotate(2deg)}}
@keyframes cad-pop{from{transform:translate(-50%,-50%) scale(.3);opacity:0}}
@keyframes cad-up{from{transform:translateY(120%)}}
@keyframes cad-pulse{50%{transform:scale(1.07)}}

/* 1. leaderboard banner: WORK FOR SANTA */
#cad-banner{position:relative;display:block;margin:0;padding:10px 46px 12px 16px;text-align:center;color:#fff;font:700 19px "Arial Black",Impact,sans-serif;
 background:repeating-linear-gradient(45deg,#c8102e 0 20px,#a30d25 20px 40px);background-size:56.57px 100%;animation:cad-stripes 1.2s linear infinite;border-bottom:4px solid #ffe14d;text-shadow:2px 2px 0 #0007}
#cad-banner .big{font-size:27px;color:#ffe14d;letter-spacing:1px}
#cad-banner .blink{animation:cad-blink 1s steps(1) infinite;color:#7dffb0}
#cad-banner .btn{display:inline-block;margin-left:12px;padding:3px 14px;background:#ffe14d;color:#a30d25;border:3px outset #fff3a0;text-shadow:none;animation:cad-pulse .9s ease-in-out infinite}
#cad-banner small{display:block;font:12px Arial,sans-serif;font-weight:400;text-shadow:none;opacity:.9;margin-top:2px}

/* 2. Windows-95 popup: YOU ARE THE 1,000,000th VISITOR */
#cad-pop{position:fixed;left:50%;top:44%;transform:translate(-50%,-50%);z-index:9999;width:min(430px,92vw);background:#c0c0c0;color:#000;border:2px solid;border-color:#fff #404040 #404040 #fff;box-shadow:6px 6px 0 #0006;font:13px Tahoma,"MS Sans Serif",Arial,sans-serif;animation:cad-pop .25s cubic-bezier(.2,1.5,.4,1)}
#cad-pop .bar{background:linear-gradient(90deg,#000080,#1084d0);color:#fff;font-weight:700;padding:4px 6px;display:flex;justify-content:space-between;align-items:center}
#cad-pop .bar button{width:20px;height:18px;border:2px solid;border-color:#fff #404040 #404040 #fff;background:#c0c0c0;font:700 11px Arial;line-height:1;cursor:pointer;padding:0;transition:transform .12s}
#cad-pop .body{display:flex;gap:14px;padding:16px 16px 6px;align-items:flex-start}
#cad-pop .icon{font-size:40px;animation:cad-wiggle .5s infinite}
#cad-pop h4{margin:0 0 6px;font:700 17px Tahoma,Arial,sans-serif;color:#c8102e}
#cad-pop p{margin:0 0 6px;line-height:1.35}
#cad-pop .row{display:flex;gap:10px;justify-content:center;padding:8px 0 14px}
#cad-pop .row a,#cad-pop .row button{min-width:92px;padding:5px 12px;text-align:center;background:#c0c0c0;border:2px solid;border-color:#fff #404040 #404040 #fff;font:13px Tahoma,Arial,sans-serif;color:#000;cursor:pointer}
#cad-pop .row a{font-weight:700;outline:1px dotted #000;outline-offset:-5px}
#cad-pop .fine{font-size:10px;color:#444;text-align:center;padding-bottom:6px}

/* 3. lonely-hearts box: BEAUTIFUL ELVES NEAR YOU */
#cad-elves{position:fixed;right:14px;bottom:64px;z-index:9990;width:214px;background:#fff0f6;border:3px solid #ff4fa3;color:#7a0044;font:13px "Comic Sans MS","Comic Sans",cursive;box-shadow:0 6px 18px #0005;padding:8px 8px 14px;animation:cad-up .5s .2s both}
#cad-elves h5{margin:0 14px 6px 0;font:700 16px "Comic Sans MS",cursive;color:#e6007a;line-height:1.15}
#cad-elves .elf{display:flex;gap:8px;align-items:center;background:#fff;border:1px solid #ffb3d6;margin:5px 0;padding:4px 6px}
#cad-elves .elf span{font-size:27px}
#cad-elves .elf b{display:block;font-size:13px}
#cad-elves .elf i{font-style:normal;font-size:11px;color:#b3005f}
#cad-elves .dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#19c552;animation:cad-blink 1.2s infinite;margin-right:3px}
#cad-elves .go{display:block;margin-top:7px;background:linear-gradient(#ff6fb7,#e6007a);color:#fff;font-weight:700;text-align:center;padding:6px;border-radius:14px;animation:cad-pulse 1.1s infinite}

/* 4. sticky footer: ONE WEIRD TRICK */
#cad-foot{position:fixed;left:0;right:0;bottom:0;z-index:9989;background:#fffbe0;border-top:3px solid #ffb300;color:#222;font:15px Georgia,serif;padding:8px 44px 12px 14px;display:flex;gap:12px;align-items:center;justify-content:center;animation:cad-up .5s .6s both}
#cad-foot .pic{font-size:30px}
#cad-foot b{color:#c8102e}
#cad-foot u{color:#1a0dab}

/* 5. scareware toast: (3) UNRATED SCULPTURES */
#cad-warn{position:fixed;left:14px;bottom:64px;z-index:9990;width:268px;background:#fff;border:1px solid #999;border-top:22px solid #d40000;color:#111;font:12.5px Arial,sans-serif;padding:8px 10px 14px;box-shadow:0 6px 18px #0005;animation:cad-up .5s 9s both}
#cad-warn::before{content:"⚠ SleighGuard Security Alert";position:absolute;top:-19px;left:8px;color:#fff;font-weight:700;font-size:12px}
#cad-warn .cad-x{top:-21px;color:#fff}
#cad-warn b{color:#d40000}
#cad-warn .scan{height:10px;background:#eee;border:1px solid #bbb;margin:6px 0}
#cad-warn .scan i{display:block;height:100%;width:83%;background:repeating-linear-gradient(45deg,#d40000 0 8px,#ff7a7a 8px 16px);background-size:22.6px 100%;animation:cad-stripes .6s linear infinite}
#cad-warn .go{display:inline-block;background:#1a8f3c;color:#fff;font-weight:700;padding:5px 12px;border-radius:3px}
@media (max-width:900px){#cad-elves,#cad-warn{display:none}#cad-banner{font-size:14px}#cad-banner .big{font-size:19px}}
@media (prefers-reduced-motion:reduce){.cad,.cad *{animation:none!important}}
`;

const TAG = '<span class="cad-tag" title="Not a real ad. It links to this project\'s human rating game (rating/).">Ad* · *not a real ad</span>';
function add(id, html, where = "end") {
  if (seen(id)) return null;
  const el = document.createElement("div");
  el.id = "cad-" + id;
  el.className = "cad";
  el.innerHTML = html + (id === "pop" ? "" : '<button class="cad-x" title="Close">×</button>' + TAG);
  where === "start" ? document.body.prepend(el) : document.body.append(el);
  el.querySelector(".cad-x")?.addEventListener("click", e => { e.preventDefault(); e.stopPropagation(); dismiss(id); el.remove(); });
  return el;
}

document.head.append(Object.assign(document.createElement("style"), { textContent: css }));

add("banner", `<a href="${GAME}"><span class="big">🎅 WORK FOR SANTA 🎅</span> <span class="blink">★ NOW HIRING ★</span><br>
 Earn up to <span class="big">400</span> candy canes/day judging candy sculptures FROM HOME <span class="btn">APPLY NOW ▶</span>
 <small>No experience needed · Must own at least one (1) arrow key · Elves in your area are already earning</small></a>`, "start");

add("elves", `<h5>💘 Beautiful elves near you</h5>want to show you their <b>candy sculptures</b>
 <div class="elf"><span>🧝‍♀️</span><div><b>Peppermint, 247</b><i><span class="dot"></span>0.3 mi from the North Pole</i></div></div>
 <div class="elf"><span>🧝</span><div><b>Jingles, 312</b><i><span class="dot"></span>"swipe right on my locomotive"</i></div></div>
 <div class="elf"><span>🧝‍♂️</span><div><b>Buddy, 30</b><i><span class="dot"></span>online · 4 main food groups</i></div></div>
 <a class="go" href="${GAME}">SEE THEIR SCULPTURES ➜</a>`);

add("foot", `<span class="pic">🧓🍬</span><a href="${GAME}"><b>Mrs. Claus HATES him!</b> Local gnome ranks 100 candy sculptures using
 <b>one weird trick</b> (the ← and → keys). Dentists are furious. <u>Learn the truth »</u></a>`);

add("warn", `<b>WARNING:</b> your computer has <b>(3) unrated candy sculptures!</b> Unrated sculptures may slow down your sleigh.
 <div class="scan"><i></i></div><a class="go" href="${GAME}">Rate them now (free)</a>`);

if (!seen("pop")) setTimeout(() => {
  const el = add("pop", `<div class="bar"><span>🎁 Congratulations!!!</span><button title="Close">✕</button></div>
   <div class="body"><div class="icon">🎉</div><div><h4>You are the 1,000,000th visitor!</h4>
   <p>You have been <b>specially selected</b> to judge candy sculptures for the North Pole. This offer expires in <b id="cad-count">0:59</b>.</p>
   <p>Click OK to claim your <b>FREE</b> seat on the judging panel.</p></div></div>
   <div class="row"><a href="${GAME}">OK</a><button class="no">Cancel</button></div>
   <div class="fine">*Not a real ad. Opens this project's human rating game. No prize exists. Santa is not liable.</div>`);
  if (!el) return;
  const close = () => { dismiss("pop"); el.remove(); clearInterval(tick); };
  const x = el.querySelector(".bar button");
  let dodges = 2;  // the close button runs away twice, as tradition demands, then gives up
  x.addEventListener("mouseenter", () => { if (dodges-- > 0) x.style.transform = `translate(${-40 - Math.random() * 120}px,${20 + Math.random() * 30}px)`; });
  x.addEventListener("click", close);
  el.querySelector(".no").addEventListener("click", e => {
    const b = e.currentTarget;
    if (b.dataset.asked) return close();
    b.dataset.asked = "1"; b.textContent = "Really cancel?";
  });
  let s = 59;
  const tick = setInterval(() => { s = s > 1 ? s - 1 : 59; const c = document.getElementById("cad-count"); if (c) c.textContent = "0:" + String(s).padStart(2, "0"); }, 1000);
}, 3500);
