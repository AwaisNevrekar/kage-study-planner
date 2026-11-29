() => {
  // Kage Study Planner: theme toggle, pointer movement and number count-up.
  // Gradio runs this once when the page loads. Nothing here is needed to use the planner:
  // if it fails, the app still works with the plain page.
  if (window.__kageReady) { return; }
  window.__kageReady = true;

  const body = document.body;
  const THEME_KEY = "kage-theme";
  const systemDark = window.matchMedia("(prefers-color-scheme: dark)");
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)");

  // ------------------------------------------------------------ theme
  // The system setting is the default. The toggle overrides it and the choice is remembered.
  function savedTheme() {
    try { return localStorage.getItem(THEME_KEY); } catch (error) { return null; }
  }

  function setTheme(mode) {
    body.classList.toggle("dark", mode === "dark");
    const button = document.querySelector(".theme-toggle");
    if (button) {
      button.setAttribute("aria-pressed", String(mode === "dark"));
      button.setAttribute("aria-label", mode === "dark" ? "Switch to light mode" : "Switch to dark mode");
    }
  }

  function startTheme() {
    const forced = new URLSearchParams(window.location.search).get("__theme");
    if (forced === "dark" || forced === "light") { setTheme(forced); return; }
    const saved = savedTheme();
    if (saved === "dark" || saved === "light") { setTheme(saved); return; }
    setTheme(systemDark.matches ? "dark" : "light");
  }

  systemDark.addEventListener("change", () => {
    if (!savedTheme()) { setTheme(systemDark.matches ? "dark" : "light"); }
  });

  document.addEventListener("click", (event) => {
    if (!event.target.closest(".theme-toggle")) { return; }
    const next = body.classList.contains("dark") ? "light" : "dark";
    setTheme(next);
    try { localStorage.setItem(THEME_KEY, next); } catch (error) { /* private mode: not saved */ }
  });

  // ------------------------------------------- pointer movement (desktop only)
  // The wash and the headline shift a few pixels with the pointer. The summary card tilts a little.
  const movement = finePointer.matches && !calm.matches;
  let frame = 0;

  function onPointerMove(event) {
    if (frame) { return; }
    frame = requestAnimationFrame(() => {
      frame = 0;
      body.style.setProperty("--px", (event.clientX / window.innerWidth - 0.5).toFixed(3));
      body.style.setProperty("--py", (event.clientY / window.innerHeight - 0.5).toFixed(3));
      tiltSummary(event);
    });
  }

  function tiltSummary(event) {
    const card = document.getElementById("summary");
    if (!card) { return; }
    const box = card.getBoundingClientRect();
    const inside = event.clientX >= box.left && event.clientX <= box.right
      && event.clientY >= box.top && event.clientY <= box.bottom;
    const x = inside ? (event.clientX - box.left) / box.width - 0.5 : 0;
    const y = inside ? (event.clientY - box.top) / box.height - 0.5 : 0;
    card.style.setProperty("--ry", (x * 4).toFixed(2) + "deg");
    card.style.setProperty("--rx", (-y * 4).toFixed(2) + "deg");
  }

  if (movement) { window.addEventListener("pointermove", onPointerMove, {passive: true}); }

  // -------------------------------------------------------- number count-up
  // Hours in the summary (such as "11.67 h") count up from zero when a new plan appears.
  const HOURS = /(\d+\.\d{2})( h)/;
  const DURATION = 700;

  function animateNumber(span, target) {
    const start = performance.now();
    function step(now) {
      const progress = Math.min((now - start) / DURATION, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      span.textContent = (target * eased).toFixed(2);
      if (progress < 1) { requestAnimationFrame(step); }
    }
    requestAnimationFrame(step);
  }

  function wrapHours(summary) {
    const walker = document.createTreeWalker(summary, NodeFilter.SHOW_TEXT);
    const found = [];
    while (walker.nextNode()) {
      if (HOURS.test(walker.currentNode.nodeValue)) { found.push(walker.currentNode); }
    }
    found.forEach((node) => {
      const match = HOURS.exec(node.nodeValue);
      const span = document.createElement("span");
      span.className = "num";
      span.textContent = match[1];
      const after = document.createTextNode(node.nodeValue.slice(match.index + match[1].length));
      const before = document.createTextNode(node.nodeValue.slice(0, match.index));
      node.replaceWith(before, span, after);
      if (!calm.matches) { animateNumber(span, parseFloat(match[1])); }
    });
  }

  function watchSummary() {
    const summary = document.getElementById("summary");
    if (!summary) { return false; }
    const watcher = new MutationObserver(() => {
      // Stop watching while we change the text, so our own change does not trigger us again.
      watcher.disconnect();
      wrapHours(summary);
      watcher.observe(summary, {childList: true, subtree: true, characterData: true});
    });
    watcher.observe(summary, {childList: true, subtree: true, characterData: true});
    wrapHours(summary);
    return true;
  }

  // The summary is created when the page renders, so wait for it once.
  if (!watchSummary()) {
    const waiter = new MutationObserver(() => {
      if (watchSummary()) { waiter.disconnect(); }
    });
    waiter.observe(document.body, {childList: true, subtree: true});
  }

  startTheme();
  // Gradio draws the header a moment later; set the toggle label once it exists.
  setTimeout(startTheme, 400);
}
