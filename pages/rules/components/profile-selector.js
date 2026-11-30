/** 配置文件下拉：加载配置文件列表，并在切换前确认丢弃未保存的草稿。 */

import { get, setProfile, getProfile } from "../utils/bridge.js";
import { state } from "../utils/model.js";
import { askConfirm } from "./confirm-dialog.js";
import { t } from "../utils/i18n.js";

const els = {
  profileSelect: document.getElementById("profile-select"),
};

/** 由入口注入的重新加载回调。 */
let loadFn = async () => {};

/** 绑定下拉事件；load 为配置文件切换后重新加载配置的回调。 */
export function initProfileSelector(load) {
  loadFn = load;
  els.profileSelect.addEventListener("change", (e) => {
    switchProfile(e.target.value);
  });
}

/** 拉取配置文件列表并填充下拉框，默认选中第一个。 */
export async function loadProfiles() {
  const data = await get("profiles");
  const list = Array.isArray(data.profiles) ? data.profiles : [];
  els.profileSelect.innerHTML = "";

  list.forEach((item) => {
    const option = document.createElement("option");
    option.value = item.key;
    option.textContent = item.name;
    els.profileSelect.appendChild(option);
  });

  if (!list.length) {
    const option = document.createElement("option");
    option.textContent = t("app.noProfile");
    option.disabled = true;
    els.profileSelect.appendChild(option);
    return false;
  }

  const initial = list[0].key;
  els.profileSelect.value = initial;
  setProfile(initial);
  return true;
}

/** 切换配置文件：先确认丢弃未保存的草稿，再加载新配置文件的配置。 */
async function switchProfile(next) {
  if (next === getProfile()) return;
  if (state.dirty) {
    const ok = await askConfirm(
      t("confirm.switchProfile"),
      t("confirm.switch"),
    );
    if (!ok) {
      els.profileSelect.value = getProfile();
      return;
    }
  }
  setProfile(next);
  state.dirty = false;
  await loadFn();
}
