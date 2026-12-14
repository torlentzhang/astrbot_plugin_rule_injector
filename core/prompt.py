# -*- coding: utf-8 -*-
"""规则块与少样本示例的统一拼装，注入与 Web 预览共用。"""

class PromptMixin:
    """负责把配置快照拼成注入内容的 mixin。"""

    def _assemble(self, snapshot: dict, scene: str) -> dict:
        """把配置快照拼成实际注入的两部分。

        系统提示词块与少样本示例都在这里生成，注入钩子与预览接口共用，
        保证「预览所见」就是「实际所发」。标签与格式按关键词动态生成，
        数量随启用的思维链变化。
        """
        chains = [
            c
            for c in snapshot.get("thought_chains", [])
            if c.get("enabled") and c["content"].strip()
        ]
        is_group = scene == "group"
        rules = [
            r
            for r in snapshot.get("rules", [])
            if r.get("enabled")
            and r["content"].strip()
            and (
                r["scope"] == "all"
                or (r["scope"] == "group") == is_group
            )
        ]

        blocks: list[str] = []
        if not chains:
            # 没有思维链时，规则原样拼上去即可
            blocks.extend(rule["content"].strip() for rule in rules)
        else:
            # 有思维链时：规则自成一个标题，「输出格式」另起一个标题，两者不混排
            if rules:
                blocks.append("# 行为规则")
                blocks.extend(rule["content"].strip() for rule in rules)

            # 写死的部分只规定结构，各段具体怎么写交给思维链内容
            lines = [
                "# 输出格式",
                "",
                "每次回复都按下面的结构输出，各段都要写，顺序不变：",
                "",
            ]
            for chain in chains:
                lines.append(f"<{chain['keyword']}/>…")
            lines.extend(["<回复/>…", "", "各段写什么："])
            for chain in chains:
                lines.append(f"- <{chain['keyword']}/>：{chain['content'].strip()}")
            lines.append("")
            lines.append(
                "只有 <回复/> 后面的话会发送给对方。它只出现一次，放在所有思考段之后。"
            )
            blocks.append("\n".join(lines))

        block = "\n\n".join(blocks)

        example = snapshot.get("thought_example") or {}
        lines = []
        for chain in chains:
            lines.append(f"<{chain['keyword']}/>{chain['example_thought'].strip()}")
        lines.append(f"<回复/>{str(example.get('reply') or '').strip()}")
        contexts = [
            {
                "role": "user",
                "content": str(example.get("user") or "").strip(),
                "_no_save": True,
            },
            {"role": "assistant", "content": "\n".join(lines), "_no_save": True},
        ]

        return {"system_prompt_block": block, "contexts": contexts}
