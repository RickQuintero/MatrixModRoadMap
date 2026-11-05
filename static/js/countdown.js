// Countdown to the public release on the home page. The date in the page is UTC; visitors see their own time.
(() => {
  const box = document.querySelector(".count[data-release]");
  if (!box) return;
  const target = Date.parse(box.dataset.release);
  const num = (u) => box.querySelector(`[data-unit="${u}"]`);
  const time = box.querySelector("time");
  try {
    time.textContent = new Date(target).toLocaleString(undefined, {
      day: "numeric", month: "long", year: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short",
    });
  } catch { /* keep the plain date */ }
  const pad = (n) => String(n).padStart(2, "0");
  const tick = () => {
    const left = target - Date.now();
    if (left <= 0) {
      box.querySelector(".count__units").replaceChildren();
      box.querySelector(".count__title").textContent = box.dataset.after;
      box.classList.add("count--done");
      return false;
    }
    const s = Math.floor(left / 1000);
    num("days").textContent = Math.floor(s / 86400);
    num("hours").textContent = pad(Math.floor(s / 3600) % 24);
    num("minutes").textContent = pad(Math.floor(s / 60) % 60);
    num("seconds").textContent = pad(s % 60);
    return true;
  };
  if (tick()) {
    const id = setInterval(() => { if (!tick()) clearInterval(id); }, 1000);
  }
})();
