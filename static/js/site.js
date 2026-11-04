// Small behaviours shared by every page.

// Copy buttons next to commands
document.querySelectorAll("[data-copy]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(btn.dataset.copy);
      btn.textContent = "Copied";
    } catch {
      btn.textContent = "Select and copy";
    }
    setTimeout(() => (btn.textContent = "Copy"), 1800);
  });
});

// YouTube videos load only when someone presses play (faster pages, no tracking until then)
document.querySelectorAll(".video[data-yt]").forEach((box) => {
  const btn = box.querySelector(".video__play");
  if (!btn) return;
  btn.addEventListener("click", () => {
    const frame = document.createElement("iframe");
    frame.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(box.dataset.yt)}?autoplay=1`;
    frame.title = btn.textContent.trim();
    frame.allow = "autoplay; encrypted-media; picture-in-picture";
    frame.allowFullscreen = true;
    box.replaceChildren(frame);
  });
});
