// The code rain behind the home page hero.
// Draws one still frame when the visitor prefers reduced motion, and pauses while off-screen.
(() => {
  const canvas = document.querySelector(".hero__rain");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const glyphs = "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワ0123456789".split("");
  const size = 16;
  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let cols = [], w = 0, h = 0, visible = true, last = 0;

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = canvas.clientWidth; h = canvas.clientHeight;
    canvas.width = w * dpr; canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const n = Math.ceil(w / size);
    cols = Array.from({ length: n }, () => ({ y: Math.random() * h, speed: 0.35 + Math.random() * 0.9 }));
    ctx.fillStyle = "#000"; ctx.fillRect(0, 0, w, h);
    if (still) for (let i = 0; i < 60; i++) step(1);
  }

  function step(dt) {
    ctx.fillStyle = "rgba(0, 0, 0, 0.065)";
    ctx.fillRect(0, 0, w, h);
    ctx.font = `${size}px "JetBrains Mono", monospace`;
    cols.forEach((c, i) => {
      const ch = glyphs[(Math.random() * glyphs.length) | 0];
      ctx.fillStyle = Math.random() < 0.04 ? "#d8ffe4" : "#2bf06c";
      ctx.fillText(ch, i * size, c.y);
      c.y += size * c.speed * dt;
      if (c.y > h + Math.random() * 400) c.y = -size * Math.random() * 20;
    });
  }

  function frame(t) {
    if (visible && t - last > 45) { step(1); last = t; }
    requestAnimationFrame(frame);
  }

  resize();
  window.addEventListener("resize", resize);
  if (!still) {
    new IntersectionObserver(([e]) => (visible = e.isIntersecting)).observe(canvas);
    requestAnimationFrame(frame);
  }
})();
