/* Depo Yonetimi — user guide interactions */
(function () {
  "use strict";

  var root = document.documentElement;
  var body = document.body;
  var EN = (root.lang || "").toLowerCase().indexOf("en") === 0;
  var TXT = EN
    ? { toLight: "Switch to light theme", toDark: "Switch to dark theme", menuOpen: "Open menu", menuClose: "Close menu" }
    : { toLight: "Açık temaya geç", toDark: "Koyu temaya geç", menuOpen: "Menüyü aç", menuClose: "Menüyü kapat" };

  /* ---- Theme ------------------------------------------------------------ */
  /* Unless the user picked one with the button, the Windows / browser light-dark setting is followed. */

  var themeBtn = document.getElementById("theme-btn");
  var systemDark = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function savedTheme() {
    try {
      var t = localStorage.getItem("wms-guide-theme");
      return t === "dark" || t === "light" ? t : null;
    } catch (error) {
      return null;
    }
  }

  function currentTheme() {
    return root.dataset.theme === "dark" ? "dark" : "light";
  }

  function applyTheme(theme, persist) {
    root.dataset.theme = theme;
    if (themeBtn) {
      var label = theme === "dark" ? TXT.toLight : TXT.toDark;
      themeBtn.setAttribute("aria-label", label);
      themeBtn.title = label;
    }
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "dark" ? "#070B16" : "#0E1526");
    if (persist) {
      try {
        localStorage.setItem("wms-guide-theme", theme);
      } catch (error) {
        /* fine if storage is disabled on file:// */
      }
    }
  }

  applyTheme(savedTheme() || (systemDark && systemDark.matches ? "dark" : "light"), false);
  if (systemDark) {
    var onSystem = function (event) {
      if (!savedTheme()) applyTheme(event.matches ? "dark" : "light", false);
    };
    if (systemDark.addEventListener) systemDark.addEventListener("change", onSystem);
    else if (systemDark.addListener) systemDark.addListener(onSystem);
  }
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      applyTheme(currentTheme() === "dark" ? "light" : "dark", true);
    });
  }

  /* ---- Printing --------------------------------------------------------- */

  var printBtn = document.getElementById("print-btn");
  if (printBtn) printBtn.addEventListener("click", function () { window.print(); });

  /* ---- Mobile menu ------------------------------------------------------ */

  var navToggle = document.getElementById("nav-toggle");
  var overlay = document.getElementById("sidebar-overlay");
  var sidebar = document.getElementById("sidebar");

  function setNav(open) {
    body.classList.toggle("nav-open", open);
    body.style.overflow = open ? "hidden" : "";
    if (navToggle) {
      navToggle.setAttribute("aria-expanded", String(open));
      navToggle.setAttribute("aria-label", open ? TXT.menuClose : TXT.menuOpen);
    }
    if (overlay) overlay.setAttribute("aria-hidden", String(!open));
  }

  if (navToggle) {
    navToggle.addEventListener("click", function () {
      setNav(!body.classList.contains("nav-open"));
    });
  }
  if (overlay) overlay.addEventListener("click", function () { setNav(false); });
  if (sidebar) {
    sidebar.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        if (window.innerWidth <= 960) setNav(false);
      });
    });
  }
  window.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && body.classList.contains("nav-open")) setNav(false);
  });
  window.addEventListener("resize", function () {
    if (window.innerWidth > 960 && body.classList.contains("nav-open")) setNav(false);
  });

  /* ---- Section search --------------------------------------------------- */

  var search = document.getElementById("nav-search");
  var empty = document.getElementById("nav-empty");
  var groups = Array.prototype.slice.call(document.querySelectorAll(".nav-group"));

  function fold(value) {
    return value
      .normalize("NFC")
      .toLocaleLowerCase(EN ? "en-US" : "tr-TR")
      .replace(/ı/g, "i")
      .replace(/ş/g, "s")
      .replace(/ğ/g, "g")
      .replace(/ü/g, "u")
      .replace(/ö/g, "o")
      .replace(/ç/g, "c")
      .replace(/â/g, "a")
      .replace(/î/g, "i");
  }

  function filterNav() {
    if (!search) return;
    var query = fold(search.value.trim());
    var total = 0;
    groups.forEach(function (group) {
      var visible = 0;
      group.querySelectorAll(".nav-link").forEach(function (link) {
        var show = !query || fold(link.textContent || "").indexOf(query) !== -1;
        link.hidden = !show;
        if (show) visible += 1;
      });
      group.hidden = visible === 0;
      total += visible;
    });
    if (empty) empty.hidden = total !== 0;
  }

  if (search) {
    search.addEventListener("input", filterNav);
    search.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") return;
      if (search.value) {
        search.value = "";
        filterNav();
        event.stopPropagation();
      } else {
        search.blur();
      }
    });
  }

  window.addEventListener("keydown", function (event) {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
    var target = event.target;
    if (
      target instanceof HTMLElement &&
      (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.isContentEditable)
    ) {
      return;
    }
    if (search) {
      event.preventDefault();
      search.focus();
    }
  });

  /* ---- Scroll progress and active section ------------------------------- */

  var sections = Array.prototype.slice.call(document.querySelectorAll(".doc-section[id]"));
  var sectionLinks = {};
  document.querySelectorAll(".nav-link").forEach(function (link) {
    var href = link.getAttribute("href") || "";
    if (href.charAt(0) !== "#") return;
    var id = href.slice(1);
    try {
      id = decodeURIComponent(id);
    } catch (error) {
      /* may already be decoded */
    }
    sectionLinks[id] = link;
  });

  var progress = document.getElementById("progress");
  var toTop = document.getElementById("to-top");
  var activeId = "";
  var headerHeight =
    parseFloat(getComputedStyle(root).getPropertyValue("--header-h")) || 66;
  var ticking = false;

  function setActive(id) {
    if (id === activeId) return;
    activeId = id;
    Object.keys(sectionLinks).forEach(function (key) {
      var link = sectionLinks[key];
      var active = key === id;
      link.classList.toggle("is-active", active);
      if (active) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    });
  }

  function updateScroll() {
    var scrollY = window.scrollY || window.pageYOffset;
    var marker = scrollY + headerHeight + 28;
    var current = sections.length ? sections[0].id : "";

    for (var i = 0; i < sections.length; i += 1) {
      var top = sections[i].getBoundingClientRect().top + scrollY;
      if (top <= marker) current = sections[i].id;
      else break;
    }
    if (
      sections.length &&
      window.innerHeight + scrollY >= document.documentElement.scrollHeight - 4
    ) {
      current = sections[sections.length - 1].id;
    }
    setActive(current);

    if (progress) {
      var max = document.documentElement.scrollHeight - window.innerHeight;
      var percent = max > 0 ? Math.min(100, Math.max(0, (scrollY / max) * 100)) : 0;
      progress.style.width = percent.toFixed(2) + "%";
    }
    if (toTop) toTop.classList.toggle("is-visible", scrollY > 520);
    ticking = false;
  }

  function requestUpdate() {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(updateScroll);
  }

  window.addEventListener("scroll", requestUpdate, { passive: true });
  window.addEventListener("resize", requestUpdate);

  if (toTop) {
    toTop.addEventListener("click", function () {
      var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
    });
  }

  updateScroll();
})();
