() => {
  // Kage Study Planner: theme toggle, landing-page links and number count-up.
  // Gradio runs this once when the page loads. Nothing here is needed to use the planner:
  // if it fails, the tabs and buttons still work.
  if (window.__kageReady) { return; }
  window.__kageReady = true;

  const body = document.body;
  const THEME_KEY = "kage-theme";
  const systemDark = window.matchMedia("(prefers-color-scheme: dark)");
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)");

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

  // ------------------------------------------------------- landing links
  // A link with data-go-tab="Planner" opens the tab of that name.
  function openTab(name) {
    const tabs = document.querySelectorAll('button[role="tab"]');
    for (const tab of tabs) {
      if (tab.textContent.trim() === name) {
        tab.click();
        window.scrollTo({top: 0, behavior: calm.matches ? "auto" : "smooth"});
        return true;
      }
    }
    return false;
  }

  document.addEventListener("click", (event) => {
    const link = event.target.closest("[data-go-tab]");
    if (link && openTab(link.getAttribute("data-go-tab"))) {
      event.preventDefault();
      return;
    }
    if (event.target.closest(".theme-toggle")) {
      const next = body.classList.contains("dark") ? "light" : "dark";
      setTheme(next);
      try { localStorage.setItem(THEME_KEY, next); } catch (error) { /* private mode: not saved */ }
    }
  });

  // ------------------------------------------------------- click feedback
  // A ring spreads out from a button when it is pressed (styled in static/app.css).
  const RING_MS = 450;
  document.addEventListener("pointerdown", (event) => {
    const button = event.target.closest("button.primary, button.secondary, a.cta");
    if (!button || calm.matches) { return; }
    button.classList.remove("clicked");
    // Reading a size makes the browser notice the class was removed, so the ring can restart.
    void button.offsetWidth;
    button.classList.add("clicked");
    setTimeout(() => { button.classList.remove("clicked"); }, RING_MS);
  });

  // ------------------------------------------------- home page scroll motion
  // Each section of the home page plays its entrance when it scrolls into view.
  // The class "reveal-on" switches the hidden starting states on; without this script
  // (or with reduced motion) everything is simply visible.
  function watchLanding() {
    const sections = document.querySelectorAll(".landing section");
    if (sections.length === 0) { return false; }
    if (calm.matches || !("IntersectionObserver" in window)) { return true; }
    // The class goes on the landing page itself: Gradio applies the stylesheet inside its
    // own container, so a class on the body would not be seen by it.
    document.querySelector(".landing").classList.add("reveal-on");
    const seen = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("in-view");
          seen.unobserve(entry.target);
        }
      });
    }, {threshold: 0.15});
    sections.forEach((section) => { seen.observe(section); });
    return true;
  }

  // The home page is drawn a moment after the page loads, so wait for it once.
  if (!watchLanding()) {
    const landingWaiter = new MutationObserver(() => {
      if (watchLanding()) { landingWaiter.disconnect(); }
    });
    landingWaiter.observe(document.body, {childList: true, subtree: true});
  }

  // -------------------------------------------------------- number count-up
  // Hours in the summary (such as "11.67 h") count up from zero when a new plan appears,
  // to show that the plan was just calculated.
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
