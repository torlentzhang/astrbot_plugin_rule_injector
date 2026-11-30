/** 与业务无关的通用工具。 */

import { t } from "./i18n.js";

/** 生成 8 位随机 id，仅用于前端临时标识。 */
export function newId() {
  return Math.random().toString(16).slice(2, 10);
}

/** 派发顶部状态条消息。 */
export function status(text, kind) {
  document.dispatchEvent(
    new CustomEvent("ui:status", { detail: { text, kind } }),
  );
}

/** 把正文压成单行摘要，供列表预览。 */
export function preview(content) {
  const flat = (content || "").replace(/\s+/g, " ").trim();
  return flat || t("common.emptyContent");
}

/** 生成「N 字」的小标签节点。 */
export function sizeNode(content) {
  const span = document.createElement("span");
  span.textContent = t("common.chars", (content || "").length);
  return span;
}
