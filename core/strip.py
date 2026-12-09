# -*- coding: utf-8 -*-
"""发送前剥离思考区的正则逻辑。"""

import re


class StripMixin:
    """负责从模型输出中剥离思考区的 mixin。"""

    @staticmethod
    def _clean_body(body: str) -> str:
        """清理正文：去消息 id 前缀，把残留的 <回复/> 换成换行。"""
        body = re.sub(r"^\s*<qq_message_id[^>]*>\s*", "", body)
        body = re.sub(r"\s*<\s*回复\s*/?\s*>\s*", "\n", body, flags=re.IGNORECASE)
        return body.strip()

    def _strip_thought_text(
        self, text: str, chains: list[dict]
    ) -> tuple[str, str | None]:
        """剥掉一段文本里的思考区，返回 (正文, 命中方式)。

        命中方式：reply（<回复/> 自闭合标记）、reply_only（无思考段的孤立
        <回复/>）、marker（回复：标记）、closing（旧闭标签）、fallback（末段
        边界）、drop（无边界，整段丢弃）、None（没有思考区，原文返回）。
        """
        keywords = [c["keyword"] for c in chains]

        # 工具调用后的那一轮可能只输出 <回复/>正文，没有思考段。
        lone = re.match(r"\s*<\s*回复\s*/?\s*>", text, re.IGNORECASE)
        if lone:
            return self._clean_body(text[lone.end() :]), "reply_only"

        # 扫描全部标签，允许漏写部分标签或打乱顺序；长词优先避免子串误匹配
        ordered = sorted(set(keywords), key=len, reverse=True)
        pattern = re.compile(
            r"<\s*(?:" + "|".join(re.escape(k) for k in ordered) + r")\s*/?\s*>",
            re.IGNORECASE,
        )
        tags = list(pattern.finditer(text))
        if not tags:
            return text, None
        first = tags[0]
        if text[: first.start()].strip():
            return text, None

        tail = text[tags[-1].end() :]

        # 主路径：<回复/> 之后就是正文；从最靠前的标签后找，容忍漏写中间标签
        reply = re.search(r"<\s*回复\s*/?\s*>", text[first.end() :], re.IGNORECASE)
        if reply:
            return self._clean_body(text[first.end() + reply.end() :]), "reply"

        # 兼容上一版：最后一个标签之后的「回复：」是正文起点
        marker = re.search(r"(?m)^\s*回复\s*[：:]\s*", tail) or re.search(
            r"回复\s*[：:]\s*", tail
        )
        if marker:
            return self._clean_body(tail[marker.end() :]), "marker"

        # 兼容旧格式：成对或畸形闭标签仍能命中时直接剥掉
        out = text
        for kw in keywords:
            out = re.sub(
                rf"<\s*{re.escape(kw)}\s*>.*?<?\s*/?\s*{re.escape(kw)}\s*>",
                "",
                out,
                flags=re.DOTALL | re.IGNORECASE,
            )
        if out != text:
            out = re.sub(r"^\s*回复\s*[：:]\s*", "", out)
            return self._clean_body(out), "closing"

        # 兜底：末段第一个「其后不是换行」的换行符当边界
        boundary = re.search(r"\n(?=[^\n])", tail)
        if boundary is None:
            return "", "drop"
        return self._clean_body(tail[boundary.end() :]), "fallback"
