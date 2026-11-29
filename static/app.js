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
  const RING_MS = 350;
  document.addEventListener("pointerdown", (event) => {
    const button = event.target.closest("button.primary, button.secondary, a.cta");
    if (!button || calm.matches) { return; }
    button.classList.remove("clicked");
    // Reading a size makes the browser notice the class was removed, so the ring can restart.
    void button.offsetWidth;
    button.classList.add("clicked");
    setTimeout(() => { button.classList.remove("clicked"); }, RING_MS);
  });

  // ------------------------------------------------ interactive background
  // A grid of dots, like squared timetable paper. Dots near the pointer grow and take the
  // highlighter colour, with a soft glow, then settle back when the pointer leaves.
  // The same engine draws two grids: one behind the whole page and one inside the green hero.
  // Each is drawn on a canvas and only redraws while something is changing.
  const DOT_GAP = 28;
  const DOT_REACH = 170;
  // The pointer is followed unless the user asked for reduced motion. Asking the browser
  // whether it has a mouse is not reliable, so each movement is checked instead: a finger
  // on a touch screen is ignored, a mouse or a pen is followed.
  const tracksPointer = !calm.matches;
  function isTouch(event) { return event.pointerType === "touch"; }

  // Inputs: the canvas, a function that gives its size, a function that gives its two colours
  // ({dot, hot}) and how strong the resting dots are (0 to 1).
  function createGrid(canvas, getSize, getColours, restAlpha) {
    const pen = canvas.getContext("2d");
    let pointer = null;
    let glow = 0;
    let frame = 0;
    let colours = getColours();

    function drawGlow() {
      const light = pen.createRadialGradient(pointer.x, pointer.y, 0, pointer.x, pointer.y, DOT_REACH);
      light.addColorStop(0, colours.hot);
      // Fade to the same colour with no strength ("00"), not to transparent black,
      // which would leave a grey ring.
      light.addColorStop(1, colours.hot + "00");
      pen.globalAlpha = 0.14 * glow;
      pen.fillStyle = light;
      pen.fillRect(pointer.x - DOT_REACH, pointer.y - DOT_REACH, DOT_REACH * 2, DOT_REACH * 2);
    }

    function draw() {
      const width = canvas.clientWidth;
      const height = canvas.clientHeight;
      pen.clearRect(0, 0, width, height);
      if (pointer) { drawGlow(); }
      for (let y = DOT_GAP / 2; y < height; y += DOT_GAP) {
        for (let x = DOT_GAP / 2; x < width; x += DOT_GAP) {
          // "near" is 1 right under the pointer and 0 at the edge of its reach.
          let near = 0;
          if (pointer) {
            const distance = Math.hypot(x - pointer.x, y - pointer.y);
            near = Math.max(0, 1 - distance / DOT_REACH) * glow;
          }
          pen.globalAlpha = restAlpha + near * (0.9 - restAlpha);
          pen.fillStyle = near > 0.05 ? colours.hot : colours.dot;
          pen.beginPath();
          pen.arc(x, y, 1.2 + near * 2.6, 0, Math.PI * 2);
          pen.fill();
        }
      }
    }

    function resize() {
      const size = getSize();
      if (!size.width) { return; }
      // Sharper on dense screens, but never more than twice the pixels.
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(size.width * ratio);
      canvas.height = Math.round(size.height * ratio);
      pen.setTransform(ratio, 0, 0, ratio, 0, 0);
      colours = getColours();
      draw();
    }

    // After the pointer leaves, the glow fades over a few frames and then drawing stops.
    function fade() {
      glow = glow * 0.82;
      if (glow < 0.02) { glow = 0; pointer = null; frame = 0; draw(); return; }
      draw();
      frame = requestAnimationFrame(fade);
    }

    function moveTo(x, y) {
      pointer = {x: x, y: y};
      glow = 1;
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => { frame = 0; draw(); });
    }

    function leave() {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(fade);
    }

    return {resize: resize, moveTo: moveTo, leave: leave};
  }

  function tokens(element, dotToken) {
    const style = getComputedStyle(element);
    return {dot: style.getPropertyValue(dotToken).trim(), hot: style.getPropertyValue("--accent").trim()};
  }

  // The dots take new colours when the theme is switched.
  function redrawOnThemeChange(grid) {
    new MutationObserver(grid.resize).observe(body, {attributes: true, attributeFilter: ["class"]});
  }

  // The grid inside the green hero of the home page.
  function startHeroGrid() {
    const canvas = document.querySelector(".hero-canvas");
    if (!canvas || !canvas.getContext) { return; }
    const hero = canvas.parentElement;
    const grid = createGrid(canvas, () => hero.getBoundingClientRect(),
                            () => tokens(hero, "--green-ink-2"), 0.2);
    new ResizeObserver(grid.resize).observe(hero);
    redrawOnThemeChange(grid);
    // With reduced motion the grid is just still.
    if (tracksPointer) {
      hero.addEventListener("pointermove", (event) => {
        if (isTouch(event)) { return; }
        const box = hero.getBoundingClientRect();
        grid.moveTo(event.clientX - box.left, event.clientY - box.top);
      }, {passive: true});
      hero.addEventListener("pointerleave", grid.leave, {passive: true});
    }
    grid.resize();
  }

  // The grid behind the whole page. Its canvas is fixed to the screen, behind everything,
  // and is styled here because it sits outside the part of the page Gradio styles.
  function startPageGrid() {
    const canvas = document.createElement("canvas");
    if (!canvas.getContext) { return; }
    canvas.setAttribute("aria-hidden", "true");
    canvas.className = "page-canvas";
    canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;z-index:0;pointer-events:none;";
    body.prepend(canvas);
    const grid = createGrid(canvas, () => ({width: window.innerWidth, height: window.innerHeight}),
                            () => tokens(body, "--ink-2"), 0.16);
    window.addEventListener("resize", grid.resize);
    redrawOnThemeChange(grid);
    if (tracksPointer) {
      window.addEventListener("pointermove", (event) => {
        if (isTouch(event)) { return; }
        grid.moveTo(event.clientX, event.clientY);
      }, {passive: true});
      document.documentElement.addEventListener("pointerleave", grid.leave, {passive: true});
    }
    grid.resize();
  }

  // ------------------------------------------------------ the glass top bar
  // A light inside the glass follows the pointer along the bar.
  function lightTheBar(event) {
    const bar = document.querySelector(".tab-wrapper");
    if (!bar || isTouch(event)) { return; }
    const box = bar.getBoundingClientRect();
    document.documentElement.style.setProperty("--bar-x", Math.round(event.clientX - box.left) + "px");
  }
  if (tracksPointer) { window.addEventListener("pointermove", lightTheBar, {passive: true}); }

  // The highlighter under the open tab is one piece that slides from tab to tab.
  function startTabMarker() {
    const strip = document.querySelector(".tab-container:not(.visually-hidden)");
    if (!strip) { return false; }
    const marker = document.createElement("span");
    marker.className = "tab-indicator";
    marker.setAttribute("aria-hidden", "true");

    function place() {
      // Gradio redraws the strip when the screen changes size, so put the marker back if needed.
      if (marker.parentElement !== strip) { strip.prepend(marker); }
      const open = strip.querySelector('button[role="tab"][aria-selected="true"]');
      // When the open tab is inside the "more" menu there is nothing to sit under.
      if (!open) { marker.style.opacity = "0"; return; }
      marker.style.opacity = "1";
      marker.style.width = open.offsetWidth + "px";
      marker.style.transform = "translateX(" + open.offsetLeft + "px)";
    }

    new MutationObserver(place).observe(strip, {
      attributes: true, childList: true, subtree: true, attributeFilter: ["aria-selected", "class"],
    });
    new ResizeObserver(place).observe(strip);
    place();
    return true;
  }

  if (!startTabMarker()) {
    const markerWaiter = new MutationObserver(() => {
      if (startTabMarker()) { markerWaiter.disconnect(); }
    });
    markerWaiter.observe(document.body, {childList: true, subtree: true});
  }

  // ------------------------------------------------- home page scroll motion
  // Each section of the home page plays its entrance when it scrolls into view.
  // The class "reveal-on" switches the hidden starting states on; without this script
  // (or with reduced motion) everything is simply visible.
  function watchLanding() {
    const sections = document.querySelectorAll(".landing section");
    if (sections.length === 0) { return false; }
    startHeroGrid();
    if (calm.matches || !("IntersectionObserver" in window)) { return true; }
    // The class goes on the landing page itself: Gradio applies the stylesheet inside its
    // own container, so a class on the body would not be seen by it.
    document.querySelector(".landing").classList.add("reveal-on");
    // Scroll-linked effects are switched on only where the browser can run them.
    if (window.CSS && CSS.supports("animation-timeline: view()")) {
      document.querySelector(".landing").classList.add("scroll-linked");
      const bar = document.querySelector(".topbar");
      if (bar) { bar.classList.add("scroll-linked"); }
    }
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
  const DURATION = 450;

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

  startPageGrid();
  startTheme();
  // Gradio draws the header a moment later; set the toggle label once it exists.
  setTimeout(startTheme, 400);
}
