// Copyright (c) 2026 Selim Birincioğlu. MIT License.
// Start: theme, texts in the UI language (the app's dictionary: UI texts, page titles / help, data words), then the
// session or the sign-in page.
"use strict";
async function boot() {
  const root = $("app");
  root.replaceChildren(loadingState(t("connecting")));
  const pageTexts = Object.values(META.pages).flatMap(p => [p.title, p.menu, p.subtitle, ...p.help.flat()]);
  const [locale, session] = await Promise.allSettled([
    api("i18n", { texts: [...new Set([...Object.values(L), ...pageTexts, ...META.words, "adet", "metre", "rulo", "kutu", "takım", "kg", "litre", "gram", "paket"])] }),
    api("me")
  ]);
  if (locale.status === "fulfilled") {
    LANG = locale.value.lang; TR = locale.value.map; document.documentElement.lang = LANG;
    applyTheme(document.documentElement.dataset.themePreference);
  }
  $("skip-nav").textContent = t("skipNavigation");
  $("menu-close").setAttribute("aria-label", t("closeMenu"));
  if (session.status === "fulfilled") {
    ME = session.value; buildShell(); render();
  } else if (session.reason.status === 401) showLogin();
  else root.replaceChildren(retryState(t("pageUnavailable"), session.reason.message, boot));
}
initTheme();
boot();
