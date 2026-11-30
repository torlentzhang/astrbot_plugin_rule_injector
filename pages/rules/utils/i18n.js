/** 文案入口：转发框架 i18n，并替换页面静态文案。 */

export function t(key, ...args) {
  const api = window.AstrBotPluginView || window.AstrBotPluginPage;
  if (!api || typeof api.t !== "function") return "";
  const text = api.t("ui." + key, "");
  return args.reduce(
    (out, arg, i) => out.replace(new RegExp("\\{" + i + "\\}", "g"), String(arg ?? "")),
    text,
  );
}

function applyAttr(selector, attr, set) {
  document.querySelectorAll(selector).forEach((el) => {
    const key = el.getAttribute(attr);
    const arg = el.getAttribute("data-i18n-arg");
    const text = arg === null ? t(key) : t(key, arg);
    if (text) set(el, text);
  });
}

export function applyStaticI18n() {
  applyAttr("[data-i18n]", "data-i18n", (el, text) => { el.textContent = text; });
  applyAttr("[data-i18n-placeholder]", "data-i18n-placeholder",
    (el, text) => { el.setAttribute("placeholder", text); });
  applyAttr("[data-i18n-aria]", "data-i18n-aria",
    (el, text) => { el.setAttribute("aria-label", text); });
}
