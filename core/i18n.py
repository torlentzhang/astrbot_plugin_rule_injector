# -*- coding: utf-8 -*-
"""后端文案入口：与前端共用 .astrbot-plugin/i18n 下的同一份 JSON。"""

import json
from pathlib import Path

from astrbot.api import logger

from .constants import PLUGIN_NAME

_LOCALE = "zh-CN"
_FILE = Path(__file__).resolve().parent.parent / ".astrbot-plugin" / "i18n" / f"{_LOCALE}.json"

try:
    _DATA = json.loads(_FILE.read_text(encoding="utf-8"))["ui"]
except (OSError, KeyError, ValueError) as exc:
    logger.error(f"[{PLUGIN_NAME}] 文案文件读取失败: {exc}")
    _DATA = {}


def t(key: str, *args: object) -> str:
    """按点号路径取文案，用位置参数替换 {0}、{1}。"""
    node: object = _DATA
    for part in key.split("."):
        if not isinstance(node, dict):
            return key
        node = node.get(part)
        if node is None:
            return key
    text = node if isinstance(node, str) else key
    for i, arg in enumerate(args):
        text = text.replace("{" + str(i) + "}", str(arg))
    return text
