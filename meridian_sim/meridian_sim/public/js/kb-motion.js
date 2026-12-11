/* Scroll reveals, count-up numbers and the mobile apply bar. Everything degrades to a normal static page. */
(function () {
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var root = document.documentElement;
  if (!("IntersectionObserver" in window) || reduce) { document.querySelectorAll("[data-count]").forEach(function (n) { n.textContent = n.getAttribute("data-count"); }); }
  else {
    root.classList.add("kb-js");
    var targets = document.querySelectorAll(".ms-sec, .ms-card, .ms-photo-card, .kb-step, .kb-cta, .ms-pdf-card, table.ms");
    var seen = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); seen.unobserve(e.target); } });
    }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
    targets.forEach(function (t, i) { t.classList.add("kb-reveal"); t.style.transitionDelay = (i % 3) * 70 + "ms"; seen.observe(t); });
    // fail-safe: never leave anything hidden if the observer misbehaves
    setTimeout(function () { targets.forEach(function (t) { t.classList.add("in"); }); }, 4000);

    var counted = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) { return; }
        counted.unobserve(e.target);
        var n = e.target, end = parseInt(n.getAttribute("data-count"), 10) || 0, t0 = performance.now(), dur = 1400;
        (function tick(t) {
          var p = Math.min(1, (t - t0) / dur), eased = 1 - Math.pow(1 - p, 3);
          n.textContent = Math.round(end * eased);
          if (p < 1) { requestAnimationFrame(tick); }
        })(t0);
      });
    }, { threshold: 0.6 });
    document.querySelectorAll("[data-count]").forEach(function (n) { n.textContent = "0"; counted.observe(n); });
  }

  // Sticky "Apply" bar on phones, for visitors who are not signed in and not already applying.
  var signedIn = /(^|;\s*)user_id=(?!Guest)/.test(document.cookie);
  var path = location.pathname;
  if (!signedIn && !/^\/(students\/apply|app|login|mytasks|mydesk|go)/.test(path)) {
    var bar = document.createElement("div");
    bar.className = "kb-sticky";
    bar.innerHTML = '<span>Start your 12-week accounting job</span><a href="/students/apply">Apply now</a>';
    document.body.appendChild(bar);
    var update = function () { bar.classList.toggle("show", window.scrollY > 380); };
    window.addEventListener("scroll", update, { passive: true }); update();
  }
})();
