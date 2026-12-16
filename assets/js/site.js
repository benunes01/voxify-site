// Voxify site: language hint, language menu, the memes and share videos. Nothing here is needed to read the page.
(function () {
  "use strict";

  var html = document.documentElement;
  var pageLang = (html.getAttribute("lang") || "en").toLowerCase();

  function store(key, value) {
    try {
      if (value === undefined) return localStorage.getItem(key);
      localStorage.setItem(key, value);
    } catch (e) { return null; }
    return null;
  }

  // Remember a language the visitor picked, so the hint never argues with it.
  document.querySelectorAll("a[data-lang]").forEach(function (a) {
    a.addEventListener("click", function () { store("voxify-lang", a.getAttribute("data-lang")); });
  });

  // Offer the visitor's own language once, without redirecting.
  var hints = window.VOXIFY_HINTS || {};
  var hint = document.getElementById("hint");
  var chosen = store("voxify-lang");
  if (hint && !chosen && !store("voxify-hint-closed")) {
    var prefs = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || ""]);
    var match = null;
    for (var i = 0; i < prefs.length && !match; i++) {
      var p = String(prefs[i]).toLowerCase();
      var base = p.split("-")[0];
      if (pageLang.indexOf(base) === 0) break; // the page is already in a language they read
      if (p.indexOf("pt") === 0) match = hints["pt-br"];
      else if (hints[base]) match = hints[base];
    }
    if (match) {
      var link = document.createElement("a");
      link.href = match.href;
      link.textContent = match.text;
      link.setAttribute("lang", match.lang);
      link.addEventListener("click", function () { store("voxify-lang", match.code); });
      var close = document.createElement("button");
      close.type = "button";
      close.textContent = "✕";
      close.setAttribute("aria-label", match.close);
      close.addEventListener("click", function () { hint.hidden = true; store("voxify-hint-closed", "1"); });
      hint.appendChild(link);
      hint.appendChild(close);
      hint.hidden = false;
    }
  }

  // Close the language menu on Escape or a click elsewhere.
  var menu = document.querySelector("details.lang");
  if (menu) {
    document.addEventListener("click", function (e) { if (menu.open && !menu.contains(e.target)) menu.open = false; });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && menu.open) { menu.open = false; menu.querySelector("summary").focus(); }
    });
  }

  // The videos (memes, share) play only while visible, and not at all for reduced motion.
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  Array.prototype.forEach.call(document.querySelectorAll("#memes video, #share video"), function (video) {
    if (still) {
      video.removeAttribute("autoplay");
      video.pause();
      video.setAttribute("controls", "");
    } else if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) { var p = video.play(); if (p && p.catch) p.catch(function () {}); }
          else video.pause();
        });
      }, { threshold: 0.25 }).observe(video);
    }
  });
})();
