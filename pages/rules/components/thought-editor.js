/** 「示例与预览」视图：编辑一问一答与每段念头，并预览注入内容。 */

import { sections, state } from "../utils/model.js";
import { post } from "../utils/bridge.js";
import { status } from "../utils/dom.js";
import { t } from "../utils/i18n.js";
import { readExample } from "./rule-drawer.js";

/** 与后端拼装同口径：启用且内容非空的链才参与示例。 */
function activeChains() {
  return sections.thoughts.items.filter(
    (item) => item.enabled && (item.content || "").trim(),
  );
}

/** 按当前启用的链渲染念头输入框，keyword 直接做标签名。 */
export function renderExampleThoughts() {
  const host = sections.thoughts.exampleView.thoughtsEl;
  host.innerHTML = "";

  const chains = activeChains();
  if (!chains.length) {
    const hint = document.createElement("p");
    hint.className = "empty-hint";
    hint.textContent = t("examples.noChains");
    host.appendChild(hint);
    return;
  }

  chains.forEach((chain) => {
    const row = document.createElement("div");
    row.className = "example-thought-row";

    const head = document.createElement("div");
    head.className = "thought-row-head";

    const tag = document.createElement("span");
    tag.className = "keyword-tag";
    tag.textContent = `<${chain.keyword}>`;

    const name = document.createElement("span");
    name.className = "thought-row-name";
    name.textContent = chain.name || chain.keyword;
    head.append(tag, name);

    const inputId = `example-thought-${chain.id}`;
    const label = document.createElement("label");
    label.className = "field-label";
    label.htmlFor = inputId;
    label.textContent = t("examples.thoughtLabel");

    const input = document.createElement("textarea");
    input.id = inputId;
    input.className = "text-area text-area-short";
    input.maxLength = state.limits.max_example_thought_chars || 500;
    input.spellcheck = false;
    input.placeholder = t("examples.thoughtPlaceholder", `<${chain.keyword}>`);
    input.value = chain.example_thought || "";
    input.addEventListener("input", () => {
      chain.example_thought = input.value.trim();
      state.dirty = true;
      document.dispatchEvent(new CustomEvent("list:dirty"));
    });

    row.append(head, label, input);
    host.appendChild(row);
  });
}

function currentScene() {
  for (const radio of sections.thoughts.exampleView.scenes) {
    if (radio.checked) return radio.value;
  }
  return "group";
}

function blockSection(title, text) {
  const wrap = document.createElement("section");
  wrap.className = "preview-section";

  const heading = document.createElement("h3");
  heading.className = "preview-section-title";
  heading.textContent = title;

  const pre = document.createElement("pre");
  pre.className = "snippet";
  pre.textContent = text || t("common.emptyContent");

  wrap.append(heading, pre);
  return wrap;
}

function contextsSection(contexts) {
  const wrap = document.createElement("section");
  wrap.className = "preview-section";

  const heading = document.createElement("h3");
  heading.className = "preview-section-title";
  heading.textContent = t("preview.fewShot");

  if (!contexts || !contexts.length) {
    const empty = document.createElement("p");
    empty.className = "footnote footnote-top";
    empty.textContent = t("preview.noFewShot");
    wrap.append(heading, empty);
    return wrap;
  }

  wrap.appendChild(heading);
  contexts.forEach((msg) => {
    const role = document.createElement("div");
    role.className = "preview-role";
    role.textContent = msg.role === "user" ? t("preview.roleUser") : t("preview.roleAssistant");

    const pre = document.createElement("pre");
    pre.className = "snippet";
    pre.textContent = msg.content || "";

    wrap.append(role, pre);
  });
  return wrap;
}

/** 拉取并渲染后端拼装结果。 */
async function runPreview() {
  const view = sections.thoughts.exampleView;
  view.previewBtn.disabled = true;
  status(t("status.previewing"));
  try {
    const data = await post("preview", {
      scene: currentScene(),
      draft: {
        rules: sections.rules.items,
        thought_chains: sections.thoughts.items,
        thought_example: readExample(),
      },
    });
    view.body.innerHTML = "";
    view.body.append(
      blockSection(t("preview.rulesBlock"), data.system_prompt_block),
      contextsSection(data.contexts),
    );
    view.source.textContent =
      data.source === "draft" ? t("preview.draft") : t("preview.saved");
    status(t("status.previewDone"), "ok");
  } catch (err) {
    status(t("status.previewFailed", err && err.message ? err.message : String(err)), "err");
  } finally {
    view.previewBtn.disabled = false;
  }
}

/** 绑定预览弹窗与本页保存按钮。 */
export function initExamples(saveFn) {
  const view = sections.thoughts.exampleView;

  view.previewBtn.addEventListener("click", () => {
    view.dialog.showModal();
    runPreview();
  });
  view.saveEl.addEventListener("click", () => saveFn("thoughts", view.saveEl));

  view.close.addEventListener("click", () => view.dialog.close());
  view.done.addEventListener("click", () => view.dialog.close());
  view.scenes.forEach((radio) => {
    radio.addEventListener("change", () => {
      if (view.dialog.open) runPreview();
    });
  });
}
