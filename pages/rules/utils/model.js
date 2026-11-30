/** 规则与思维链两个列表的配置差异。 */

import { newId, sizeNode } from "./dom.js";
import { t } from "./i18n.js";

function scopeLabel(scope) {
  return scope === "group" ? t("common.scopeGroup")
    : scope === "private" ? t("common.scopePrivate")
    : t("common.scopeAll");
}

function el(id) {
  return document.getElementById(id);
}

export const sections = {
  rules: {
    items: [],
    listEl: el("rule-list"),
    counterEl: el("counter"),
    addEl: el("add"),
    saveEl: el("save"),
    api: { save: "rule", remove: "rule/delete", bulk: "config", bulkKey: "rules" },
    maxKey: "max_rules",
    defaultMax: 10,
    emptyHint: () => t("rule.emptyHint"),
    drawerTitle: () => t("rule.drawerTitle"),
    drawer: {
      root: el("drawer"),
      overlay: el("drawer-overlay"),
      title: el("drawer-title"),
      name: el("d-name"),
      scope: el("d-scope"),
      keyword: null,
      content: el("d-content"),
      chars: el("d-chars"),
      done: el("d-done"),
      del: el("d-delete"),
      close: el("drawer-close"),
      deleteLabel: () => t("rule.deleteLabel"),
    },
    rowName: (r) => r.name || t("rule.unnamed"),
    renderMeta(meta, item) {
      const tag = document.createElement("span");
      tag.className = "scope-tag " + (item.scope || "all");
      tag.textContent = scopeLabel(item.scope);
      meta.append(tag, sizeNode(item.content));
    },
    newItem: () => ({
      id: newId(),
      name: "",
      enabled: true,
      scope: "all",
      content: "",
    }),
  },

  thoughts: {
    items: [],
    listEl: el("thought-list"),
    counterEl: el("thought-counter"),
    addEl: el("add-thought"),
    saveEl: el("save-thoughts"),
    example: {
      user: el("example-user"),
      reply: el("example-reply"),
    },
    exampleView: {
      thoughtsEl: el("example-thoughts"),
      previewBtn: el("preview-btn"),
      saveEl: el("save-examples"),
      dialog: el("preview-dialog"),
      body: el("preview-body"),
      source: el("preview-source"),
      close: el("preview-close"),
      done: el("preview-done"),
      scenes: document.querySelectorAll('input[name="preview-scene"]'),
    },
    api: {
      save: "thought",
      remove: "thought/delete",
      bulk: "thoughts",
      bulkKey: "thought_chains",
    },
    maxKey: "max_thought_chains",
    defaultMax: 5,
    emptyHint: () => t("thought.emptyHint"),
    drawerTitle: () => t("thought.drawerTitle"),
    drawer: {
      root: el("tdrawer"),
      overlay: el("tdrawer-overlay"),
      title: el("tdrawer-title"),
      name: el("t-name"),
      scope: null,
      keyword: el("t-keyword"),
      content: el("t-content"),
      chars: el("t-chars"),
      done: el("t-done"),
      del: el("t-delete"),
      close: el("tdrawer-close"),
      deleteLabel: () => t("thought.deleteLabel"),
    },
    rowName: (r) => r.name || r.keyword || t("thought.unnamed"),
    renderMeta(meta, item) {
      const tag = document.createElement("span");
      tag.className = "scope-tag all";
      tag.textContent = t("thought.keywordTag", item.keyword);
      meta.append(tag, sizeNode(item.content));
    },
    newItem: ({ defaultThoughtRule } = {}) => ({
      id: newId(),
      name: "",
      keyword: t("thought.defaultKeyword"),
      enabled: true,
      content: defaultThoughtRule || "",
      example_thought: "",
    }),
  },
};

/** 运行时状态，跨模块共享。 */
export const state = {
  limits: {},
  defaultThoughtRule: "",
  thoughtExample: { user: "", reply: "" },
  dirty: false,
  editing: { rules: -1, thoughts: -1 },
  drag: { rules: -1, thoughts: -1 },
};

/** 取某个列表的数量上限。 */
export function maxOf(key) {
  return state.limits[sections[key].maxKey] || sections[key].defaultMax;
}