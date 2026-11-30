/** 单条保存、删除，以及整体保存（顺序 + 启用状态）。 */

import { sections, state } from "./model.js";
import { post } from "./bridge.js";
import { renderList } from "../components/rule-list.js";
import { closeDrawer, readDrawer, readExample } from "../components/rule-drawer.js";
import { status } from "./dom.js";
import { t } from "./i18n.js";

/** 抽屉里的「保存」。 */
export async function saveItem(key) {
  const sec = sections[key];
  const index = state.editing[key];
  if (index < 0 || !sec.items[index]) return;

  const draft = readDrawer(key);
  if (sec.drawer.keyword && !draft.keyword) {
    status(t("error.keywordRequired"), "err");
    return;
  }

  const payload = {
    id: sec.items[index].id,
    name: draft.name,
    content: draft.content,
  };
  if (draft.scope) payload.scope = draft.scope;
  if (draft.keyword) payload.keyword = draft.keyword;
  // 补回抽屉不编辑的示例念头，避免保存时被清空
  if (key === "thoughts") {
    payload.example_thought = sec.items[index].example_thought || "";
  }

  sec.drawer.done.disabled = true;
  status(t("status.saving"));
  try {
    const data = await post(sec.api.save, payload);
    if (Array.isArray(data[sec.api.bulkKey])) {
      sec.items = data[sec.api.bulkKey];
    }
    renderList(key);
    status(t("status.saved"), "ok");
    closeDrawer(key);
  } catch (err) {
    status(t("status.saveFailed", err && err.message ? err.message : String(err)), "err");
  } finally {
    sec.drawer.done.disabled = false;
  }
}

/** 抽屉里的「删除」。 */
export async function deleteItem(key, confirmFn) {
  const sec = sections[key];
  const index = state.editing[key];
  if (index < 0) return;

  const item = sec.items[index];
  const ok = await confirmFn(t("confirm.deleteItem", sec.rowName(item)));
  if (!ok) return;

  try {
    const data = await post(sec.api.remove, { id: item.id });
    if (Array.isArray(data[sec.api.bulkKey])) sec.items = data[sec.api.bulkKey];
    closeDrawer(key);
    renderList(key);
    status(t("status.deleted"), "ok");
  } catch (err) {
    status(t("status.deleteFailed", err && err.message ? err.message : String(err)), "err");
  }
}

/** 工具栏的「保存」：提交顺序与启用状态。btn 可指定被点击的按钮。 */
export async function saveAll(key, btn = null) {
  const sec = sections[key];
  const target = btn || sec.saveEl;
  const payload = sec.items.map((item) => {
    const out = {
      id: item.id,
      name: (item.name || "").trim(),
      enabled: !!item.enabled,
      content: item.content || "",
    };
    if (item.scope !== undefined) out.scope = item.scope || "all";
    if (item.keyword !== undefined) out.keyword = item.keyword || "";
    if (item.example_thought !== undefined) {
      out.example_thought = item.example_thought || "";
    }
    return out;
  });

  const body = { [sec.api.bulkKey]: payload };
  if (key === "thoughts") body.thought_example = readExample();

  target.disabled = true;
  status(t("status.saving"));
  try {
    const data = await post(sec.api.bulk, body);
    state.dirty = false;
    if (key === "thoughts") state.thoughtExample = body.thought_example;
    const count = typeof data.count === "number" ? data.count : payload.length;
    status(t("status.savedCount", count), "ok");
    if (Array.isArray(data[sec.api.bulkKey])) {
      sec.items = data[sec.api.bulkKey];
      renderList(key);
    }
  } catch (err) {
    status(t("status.saveFailed", err && err.message ? err.message : String(err)), "err");
  } finally {
    target.disabled = false;
  }
}