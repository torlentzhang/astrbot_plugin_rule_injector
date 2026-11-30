# -*- coding: utf-8 -*-
"""Web API handler 集合。

所有 handler 只做参数校验与调用 core 提供的读写/拼装能力，业务逻辑不在此处重复实现。
"""

from astrbot.api import logger
from astrbot.api.web import request as web_request

from ..core.i18n import t
from ..core.constants import (
    DEFAULT_THOUGHT_RULE,
    MAX_CONTENT_CHARS,
    MAX_EXAMPLE_REPLY_CHARS,
    MAX_EXAMPLE_THOUGHT_CHARS,
    MAX_EXAMPLE_USER_CHARS,
    MAX_KEYWORD_CHARS,
    MAX_NAME_CHARS,
    MAX_RULES,
    MAX_THOUGHT_CHAINS,
    PLUGIN_NAME,
    RESERVED_KEYWORDS,
    SCOPES,
)


class ApiHandlersMixin:
    """9 个 Web API handler 的 mixin，self 即插件实例。"""

    # ---------------------------------------------------------------- Web API

    async def api_get_profiles(self):
        """列出配置文件，供前端切换。"""
        return {"ok": True, "profiles": self._profile_list()}

    async def api_get_config(self):
        """读取指定配置文件的配置。"""
        profile_key = self._profile_from_query()
        if not profile_key:
            return {"ok": False, "error": t("error.missingProfile")}
        key, err = self._resolve_profile(profile_key)
        if err:
            return {"ok": False, "error": err}

        snapshot = self._snapshot(key)
        return {
            "ok": True,
            "profile": key,
            "rules": snapshot["rules"],
            "thought_chains": snapshot["thought_chains"],
            "thought_example": snapshot["thought_example"],
            "limits": {
                "max_rules": MAX_RULES,
                "max_thought_chains": MAX_THOUGHT_CHAINS,
                "max_name_chars": MAX_NAME_CHARS,
                "max_keyword_chars": MAX_KEYWORD_CHARS,
                "max_content_chars": MAX_CONTENT_CHARS,
                "max_example_thought_chars": MAX_EXAMPLE_THOUGHT_CHARS,
                "max_example_user_chars": MAX_EXAMPLE_USER_CHARS,
                "max_example_reply_chars": MAX_EXAMPLE_REPLY_CHARS,
            },
            "default_thought_rule": DEFAULT_THOUGHT_RULE,
        }

    async def api_preview(self):
        """预览指定配置文件实际注入的两部分；只读，不改变已保存的配置。

        前端可传入未保存的草稿，预览按草稿渲染，source 标明内容来源。
        """
        payload = await web_request.json(default={})
        if not isinstance(payload, dict):
            return {"ok": False, "error": t("error.bodyNotObject")}

        key, err = self._resolve_profile(payload.get("profile"))
        if err:
            return {"ok": False, "error": err}

        scene = payload.get("scene")
        if scene not in ("group", "private"):
            return {"ok": False, "error": t("error.badScene")}

        snapshot = self._snapshot(key)
        source = "saved"
        draft = payload.get("draft")
        if draft is not None:
            if not isinstance(draft, dict):
                return {"ok": False, "error": t("error.badDraft")}
            source = "draft"
            if "rules" in draft:
                snapshot["rules"] = self._normalize_rules(draft["rules"])
            if "thought_chains" in draft:
                snapshot["thought_chains"] = self._normalize_chains(
                    draft["thought_chains"]
                )
            if "thought_example" in draft:
                snapshot["thought_example"] = self._normalize_thought_example(
                    draft["thought_example"]
                )

        result = self._assemble(snapshot, scene)
        return {
            "ok": True,
            "profile": key,
            "scene": scene,
            "source": source,
            "system_prompt_block": result["system_prompt_block"],
            "contexts": result["contexts"],
        }

    async def api_save_config(self):
        """保存指定配置文件的规则配置，立即生效。"""
        payload = await web_request.json(default={})
        if not isinstance(payload, dict):
            return {"ok": False, "error": t("error.bodyNotObject")}

        key, err = self._resolve_profile(payload.get("profile"))
        if err:
            return {"ok": False, "error": err}

        raw_rules = payload.get("rules")
        if not isinstance(raw_rules, list):
            return {"ok": False, "error": t("error.rulesNotArray")}

        if len(raw_rules) > MAX_RULES:
            return {"ok": False, "error": t("error.rulesMax", MAX_RULES)}

        cleaned: list[dict] = []
        seen_ids: set[str] = set()
        for index, item in enumerate(raw_rules):
            if not isinstance(item, dict):
                return {"ok": False, "error": t("error.ruleBadFormat", index + 1)}

            content = item.get("content")
            if not isinstance(content, str):
                return {"ok": False, "error": t("error.ruleContentNotString", index + 1)}
            if len(content) > MAX_CONTENT_CHARS:
                return {
                    "ok": False,
                    "error": t("error.ruleContentTooLong", index + 1, MAX_CONTENT_CHARS),
                }
            name = item.get("name")
            name = str(name).strip()[:MAX_NAME_CHARS] if name else ""
            if not name:
                name = t("rule.defaultName", index + 1)

            scope = item.get("scope")
            if scope not in SCOPES:
                scope = "all"

            rule_id = str(item.get("id") or "").strip()
            if not rule_id or rule_id in seen_ids:
                rule_id = self._new_id()
            seen_ids.add(rule_id)

            cleaned.append(
                {
                    "id": rule_id,
                    "name": name,
                    "enabled": bool(item.get("enabled", True)),
                    "scope": scope,
                    "content": content,
                }
            )

        ok, err = self._write_bucket(key, {"rules": cleaned})
        if not ok:
            return {"ok": False, "error": t("error.saveFailed", err)}

        total = sum(len(r["content"]) for r in cleaned)
        logger.info(
            f"[{PLUGIN_NAME}] 配置已保存（配置文件 {key}，{len(cleaned)} 条规则，"
            f"共 {total} 字符）"
        )
        return {
            "ok": True,
            "profile": key,
            "count": len(cleaned),
            "total_chars": total,
            "rules": cleaned,
        }

    async def api_save_thoughts(self):
        """整体保存指定配置文件的思维链列表及示例场景（原子写入）。"""
        payload = await web_request.json(default={})
        if not isinstance(payload, dict):
            return {"ok": False, "error": t("error.bodyNotObject")}

        key, err = self._resolve_profile(payload.get("profile"))
        if err:
            return {"ok": False, "error": err}

        raw = payload.get("thought_chains")
        if not isinstance(raw, list):
            return {"ok": False, "error": t("error.chainsNotArray")}

        if len(raw) > MAX_THOUGHT_CHAINS:
            return {"ok": False, "error": t("error.chainsMax", MAX_THOUGHT_CHAINS)}

        cleaned: list[dict] = []
        seen_ids: set[str] = set()
        seen_keywords: set[str] = set()
        for index, item in enumerate(raw):
            chain, reason = self._chain_item(item)
            if reason:
                return {"ok": False, "error": t("error.chainBadIndex", index + 1, reason)}

            keyword = chain["keyword"]
            if keyword.lower() in RESERVED_KEYWORDS:
                return {
                    "ok": False,
                    "error": t("error.reservedKeyword"),
                }
            if keyword.lower() in seen_keywords:
                return {"ok": False, "error": t("error.duplicateKeyword", keyword)}
            seen_keywords.add(keyword.lower())

            if chain["id"] in seen_ids:
                chain["id"] = self._new_id()
            seen_ids.add(chain["id"])
            cleaned.append(chain)

        updates: dict = {"thought_chains": cleaned}
        if "thought_example" in payload:
            raw_example = payload["thought_example"]
            if not isinstance(raw_example, dict):
                return {"ok": False, "error": t("error.badExample")}
            updates["thought_example"] = self._normalize_thought_example(raw_example)

        ok, err = self._write_bucket(key, updates)
        if not ok:
            return {"ok": False, "error": t("error.saveFailed", err)}

        logger.info(
            f"[{PLUGIN_NAME}] 思维链已保存（配置文件 {key}，{len(cleaned)} 条）"
        )
        return {
            "ok": True,
            "profile": key,
            "count": len(cleaned),
            "thought_chains": cleaned,
        }

    # ---------------------------------------------------------------- 单条操作

    async def api_save_rule(self):
        """保存单条规则（新增或更新）。"""
        payload = await web_request.json(default={})
        if not isinstance(payload, dict):
            return {"ok": False, "error": t("error.bodyNotObject")}

        key, err = self._resolve_profile(payload.get("profile"))
        if err:
            return {"ok": False, "error": err}

        content = payload.get("content")
        if not isinstance(content, str):
            return {"ok": False, "error": t("error.contentNotString")}
        if len(content) > MAX_CONTENT_CHARS:
            return {"ok": False, "error": t("error.contentTooLong", MAX_CONTENT_CHARS)}
        name = str(payload.get("name") or "").strip()[:MAX_NAME_CHARS] or t("rule.unnamed")
        scope = payload.get("scope")
        if scope not in SCOPES:
            scope = "all"

        rules = self._load_rules(key)
        rule_id = str(payload.get("id") or "").strip()

        existing = None
        if rule_id:
            for rule in rules:
                if rule["id"] == rule_id:
                    existing = rule
                    break

        if existing is not None:
            existing["name"] = name
            existing["scope"] = scope
            existing["content"] = content
        else:
            if len(rules) >= MAX_RULES:
                return {"ok": False, "error": t("error.rulesMaxAlt", MAX_RULES)}
            rule_id = rule_id or self._new_id()
            rules.append(
                {
                    "id": rule_id,
                    "name": name,
                    "enabled": True,
                    "scope": scope,
                    "content": content,
                }
            )

        ok, err = self._write_rules(key, rules)
        if not ok:
            return {"ok": False, "error": t("error.saveFailed", err)}

        logger.info(f"[{PLUGIN_NAME}] 已保存规则「{name}」（配置文件 {key}）")
        return {"ok": True, "profile": key, "id": rule_id, "rules": rules}

    async def api_delete_rule(self):
        """删除单条规则。幂等：id 不存在时也算删除成功。"""
        payload = await web_request.json(default={})
        if not isinstance(payload, dict):
            return {"ok": False, "error": t("error.bodyNotObject")}

        key, err = self._resolve_profile(payload.get("profile"))
        if err:
            return {"ok": False, "error": err}

        rule_id = str(payload.get("id") or "").strip()
        if not rule_id:
            return {"ok": False, "error": t("error.missingId")}

        rules = self._load_rules(key)
        remaining = [r for r in rules if r["id"] != rule_id]

        if len(remaining) == len(rules):
            return {"ok": True, "profile": key, "rules": rules}

        ok, err = self._write_rules(key, remaining)
        if not ok:
            return {"ok": False, "error": t("error.deleteFailed", err)}

        logger.info(f"[{PLUGIN_NAME}] 已删除规则 {rule_id}（配置文件 {key}）")
        return {"ok": True, "profile": key, "rules": remaining}

    # ---------------------------------------------------------------- 思维链

    async def api_save_thought(self):
        """保存单条思维链（新增或更新）。"""
        payload = await web_request.json(default={})
        if not isinstance(payload, dict):
            return {"ok": False, "error": t("error.bodyNotObject")}

        key, err = self._resolve_profile(payload.get("profile"))
        if err:
            return {"ok": False, "error": err}

        chain, reason = self._chain_item(payload)
        if reason:
            return {"ok": False, "error": reason}
        keyword = chain["keyword"]
        if keyword.lower() in RESERVED_KEYWORDS:
            return {
                "ok": False,
                "error": t("error.reservedKeyword"),
            }

        chains = self._normalize_chains(self._bucket(key).get("thought_chains"))
        chain_id = chain["id"]

        existing = None
        if chain_id:
            for item in chains:
                if item["id"] == chain_id:
                    existing = item
                    break

        if existing is not None:
            existing["name"] = chain["name"]
            existing["keyword"] = keyword
            existing["content"] = chain["content"]
            existing["example_thought"] = chain["example_thought"]
        else:
            if len(chains) >= MAX_THOUGHT_CHAINS:
                return {"ok": False, "error": t("error.chainsMax", MAX_THOUGHT_CHAINS)}
            if any(c["keyword"].lower() == keyword.lower() for c in chains):
                return {"ok": False, "error": t("error.keywordExists", keyword)}
            chains.append(chain)

        ok, err = self._write_thought_chains(key, chains)
        if not ok:
            return {"ok": False, "error": t("error.saveFailed", err)}

        logger.info(
            f"[{PLUGIN_NAME}] 已保存思维链「{chain['name']}」（配置文件 {key}，关键词 {keyword}）"
        )
        return {"ok": True, "profile": key, "id": chain_id, "thought_chains": chains}

    async def api_delete_thought(self):
        """删除单条思维链。幂等：id 不存在时也返回成功。"""
        payload = await web_request.json(default={})
        if not isinstance(payload, dict):
            return {"ok": False, "error": t("error.bodyNotObject")}

        key, err = self._resolve_profile(payload.get("profile"))
        if err:
            return {"ok": False, "error": err}

        chain_id = str(payload.get("id") or "").strip()
        if not chain_id:
            return {"ok": False, "error": t("error.missingId")}

        chains = self._normalize_chains(self._bucket(key).get("thought_chains"))
        remaining = [c for c in chains if c["id"] != chain_id]

        if len(remaining) == len(chains):
            return {"ok": True, "profile": key, "thought_chains": chains}

        ok, err = self._write_thought_chains(key, remaining)
        if not ok:
            return {"ok": False, "error": t("error.deleteFailed", err)}

        logger.info(f"[{PLUGIN_NAME}] 已删除思维链 {chain_id}（配置文件 {key}）")
        return {"ok": True, "profile": key, "thought_chains": remaining}
