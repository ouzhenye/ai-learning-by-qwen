#!/usr/bin/env python3
"""
AI 入门学习 · 同步脚本
========================
用法：
    python scripts/sync.py <导出的答题记录JSON>

流程：
    1. 读取浏览器导出的答题记录 JSON
    2. 更新 data/learning.json（分数、掌握度）
    3. 根据薄弱知识点生成次日 Markdown 文件
    4. 更新 RECORDS.md 和 README.md
    5. 提交并推送到 GitHub

依赖：Python 3.8+，无需第三方库（仅用标准库）
"""

import json
import os
import sys
import subprocess
import copy
from datetime import date, datetime
from pathlib import Path

# ─── 配置 ───────────────────────────────────────────────
REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = REPO_ROOT / "data" / "learning.json"
DAYS_DIR  = REPO_ROOT / "days"
README_FILE = REPO_ROOT / "README.md"
RECORDS_FILE = REPO_ROOT / "RECORDS.md"
INDEX_FILE = REPO_ROOT / "index.html"

# 12周路线主题库（按周次排列，sync.py 按当前天数自动选择）
ROADMAP_THEMES = {
    "1-2": [
        "AI全景与大模型基础",
        "Python最小基础与开发环境",
        "API调用：请求、响应与错误处理",
        "流式输出与多模型对比",
        "Python字符串、条件与循环",
        "Python字典、列表与文件读写",
        "API Key管理、环境变量与配置",
        "多轮对话的工程实现",
        "Token计数、成本估算与预算控制",
        "第一个AI应用：命令行问答工具",
    ],
    "3-4": [
        "Prompt工程基础：指令、角色与格式",
        "Few-shot与Chain-of-Thought提示",
        "结构化输出：JSON Mode与格式约束",
        "Function Calling / Tool Use入门",
        "上下文工程：信息筛选与优先级",
        "系统提示的设计模式与最佳实践",
        "Prompt模板化与变量注入",
        "多步推理与任务分解",
        "输出验证与错误重试策略",
        "综合练习：构建一个结构化数据提取器",
    ],
    "5-6": [
        "Embedding原理与文本向量化",
        "向量数据库概念与选型",
        "文档切分策略与Chunk设计",
        "RAG基础架构：检索→增强→生成",
        "相似度搜索与重排序",
        "知识库构建：从文档到向量索引",
        "RAG问答系统的工程实现",
        "答案溯源与引用标注",
        "RAG评测：准确率、召回率与忠实度",
        "综合练习：基于个人资料的问答应用",
    ],
    "7-8": [
        "Agent概念与ReAct框架",
        "工具定义与工具调用循环",
        "MCP协议与工具标准化",
        "多Agent协作模式",
        "规划与执行：任务分解Agent",
        "记忆系统：短期、长期与检索记忆",
        "Agent调试与可观测性",
        "安全边界与权限控制",
        "综合练习：多工具智能体",
    ],
    "9": [
        "监督学习与损失函数",
        "神经网络基础：层、激活与反向传播",
        "Transformer架构详解",
        "自注意力机制的数学原理",
        "位置编码与序列处理",
        "预训练任务：MLM、CLM与对比学习",
        "模型规模定律与Scaling Law",
    ],
    "10": [
        "开源模型生态：Llama、Qwen、Mistral",
        "模型格式与量化：GGUF、AWQ、GPTQ",
        "本地推理：Ollama与llama.cpp",
        "云端部署：vLLM与TGI",
        "LoRA与QLoRA微调入门",
        "数据集准备与训练配置",
        "微调效果评估与模型对比",
    ],
    "11": [
        "评测框架：人工评测与自动评测",
        "幻觉检测与缓解策略",
        "安全对齐：RLHF与DPO",
        "内容安全与过滤机制",
        "成本优化：缓存、批处理与路由",
        "延迟优化：流式、并行与推测解码",
        "可观测性：日志、追踪与告警",
    ],
    "12": [
        "应用架构设计：前后端分离与API网关",
        "部署方案：Serverless、容器与VPS",
        "用户认证与访问控制",
        "监控与运维基础",
        "综合项目：完整AI应用交付",
    ],
}


def load_data():
    """读取 learning.json"""
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    """写入 learning.json"""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_quiz_state(path):
    """读取导出的答题记录"""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_weeks_for_day(day_num):
    """根据天数计算所属周次"""
    week = (day_num - 1) // 7 + 1
    if week <= 2: return "1-2"
    if week <= 4: return "3-4"
    if week <= 6: return "5-6"
    if week <= 8: return "7-8"
    if week == 9: return "9"
    if week == 10: return "10"
    if week == 11: return "11"
    return "12"


def get_stage_for_weeks(weeks):
    """根据周次获取阶段名"""
    stage_map = {
        "1-2": "AI全景、Python基础与大模型API",
        "3-4": "Prompt、上下文工程、结构化输出与Tool Calling",
        "5-6": "Embedding、向量数据库与RAG知识库",
        "7-8": "Agent、MCP与多工具工作流",
        "9": "机器学习、深度学习与Transformer核心原理",
        "10": "开源模型、本地部署与LoRA微调入门",
        "11": "评测、幻觉控制、安全、成本与延迟优化",
        "12": "部署上线与综合项目",
    }
    return stage_map.get(weeks, "综合")


def update_learning_json(data, quiz_state):
    """根据答题记录更新 learning.json 中的分数和掌握度"""
    for day_info in quiz_state["days"]:
        day_num = day_info["day"]
        # 找到对应的 day
        target_day = None
        for d in data["days"]:
            if d["day"] == day_num:
                target_day = d
                break
        if not target_day:
            continue

        # 更新分数
        answered = sum(1 for a in day_info["answers"] if a.get("user_answer"))
        correct = sum(1 for a in day_info["answers"] if a.get("is_correct"))
        target_day["score"]["answered"] = answered
        target_day["score"]["correct"] = correct

        # 更新掌握度
        for ans in day_info["answers"]:
            if ans.get("user_answer"):
                point_id = ans["point_id"]
                mastery = "已懂" if ans.get("is_correct") else "需复习"
                for p in target_day["points"]:
                    if p["id"] == point_id:
                        p["mastery"] = mastery
                        break
                # 同步 quiz
                qi = ans.get("question_index", 0)
                if qi < len(target_day["quiz"]):
                    target_day["quiz"][qi]["user_answer"] = ans["user_answer"]
                    target_day["quiz"][qi]["correct"] = ans.get("is_correct")

    return data


def get_weak_points(data):
    """收集所有标记为"需复习"的知识点"""
    weak = []
    for day in data["days"]:
        for p in day["points"]:
            if p.get("mastery") == "需复习":
                weak.append({
                    "id": p["id"],
                    "title": p["title"],
                    "summary": p["summary"],
                    "concept_tags": p.get("concept_tags", []),
                    "day": day["day"],
                    "theme": day["theme"],
                })
    return weak


def generate_day_markdown(data, new_day_num, new_date, new_theme, weak_points):
    """生成次日的 Markdown 文件内容"""
    weeks = get_weeks_for_day(new_day_num)
    stage = get_stage_for_weeks(weeks)
    day_str = f"{new_day_num:03d}"

    lines = []
    lines.append(f"# Day {new_day_num} · {new_date} · {new_theme}")
    lines.append("")
    lines.append("> 由千问Go生成并同步 · Generated by QwenGo")
    lines.append("")
    lines.append(f"- 所属阶段：第{weeks}周：{stage}")
    lines.append("- 知识点：10 条 · 选择题：10 道")
    lines.append("- 作答记录：已答 0/10，答对 0 题")

    if weak_points:
        weak_titles = "、".join(p["title"] for p in weak_points[:3])
        lines.append(f"- 巩固提醒：基于前日作答，以下知识点需复习 → {weak_titles}")

    lines.append("")
    lines.append("## 知识点")
    lines.append("")

    # 这里放置由千问Go生成的10条知识点
    # 实际使用时，由外部调用千问Go生成后填入
    lines.append("<!-- 以下知识点由千问Go在同步时生成，请运行千问Go获取新内容 -->")
    lines.append("")
    for i in range(1, 11):
        lines.append(f"### {i}. [待生成] 第{i}条知识点")
        lines.append("")
        lines.append("本条知识点将在下次运行千问Go时生成。")
        lines.append("")
        lines.append("- **标签**：pending")
        lines.append("- **掌握度**：未学")
        lines.append("")

    lines.append("## 选择题")
    lines.append("")
    lines.append("<!-- 以下选择题由千问Go在同步时生成 -->")
    lines.append("")
    for i in range(1, 11):
        lines.append(f"### {i}. 第{i}题（待生成）")
        lines.append("")
        lines.append("本题将在下次运行千问Go时生成。")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("*由千问Go生成并同步 · Generated by QwenGo*")

    return "\n".join(lines)


def add_new_day_to_data(data, new_day_num, new_date, new_theme):
    """在 learning.json 中添加新天的骨架数据"""
    weeks = get_weeks_for_day(new_day_num)
    stage = f"第{weeks}周：{get_stage_for_weeks(weeks)}"

    new_day = {
        "day": new_day_num,
        "date": new_date,
        "theme": new_theme,
        "stage": stage,
        "score": {"answered": 0, "correct": 0, "total": 10},
        "points": [],
        "quiz": [],
    }

    data["days"].append(new_day)
    return data


def update_index_html(data):
    """更新 index.html 中嵌入的 DATA 常量"""
    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # 找到 const DATA={...}; 并替换
    import re
    json_str = json.dumps(data, ensure_ascii=False)
    pattern = r'const DATA=\{.*?\};'
    replacement = f'const DATA={json_str};'
    new_content = re.sub(pattern, replacement, content, count=1, flags=re.DOTALL)

    # 更新日期
    latest_date = data["days"][-1]["date"] if data["days"] else ""
    new_content = re.sub(
        r'内容最新日期 \d{4}-\d{2}-\d{2}',
        f'内容最新日期 {latest_date}',
        new_content
    )

    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        f.write(new_content)


def update_records_md(data):
    """更新 RECORDS.md"""
    lines = [
        "# 作答记录 · ai-learning-by-qwen",
        "",
        "> **由千问Go生成并同步 · Generated by QwenGo**",
        ">",
        "> 每天的选择题作答、得分与掌握度汇总，经用户确认公开发布。",
        "> 作答在网页内完成，本页在每次同步时更新。",
        "",
        "| Day | 日期 | 主题 | 得分 | 已答 | 错题 | 需复习 |",
        "|---|---|---|---|---|---|---|",
    ]

    for day in data["days"]:
        wrong_ids = []
        review_ids = []
        for qi, q in enumerate(day.get("quiz", [])):
            if q.get("user_answer") and not q.get("correct"):
                wrong_ids.append(q.get("point_id", ""))
        for p in day.get("points", []):
            if p.get("mastery") == "需复习":
                review_ids.append(p["id"])
        wrong_str = ", ".join(wrong_ids) if wrong_ids else "无"
        review_str = ", ".join(review_ids) if review_ids else "无"
        lines.append(
            f"| {day['day']} | {day['date']} | {day['theme']} "
            f"| {day['score']['correct']}/{day['score']['total']} "
            f"| {day['score']['answered']} | {wrong_str} | {review_str} |"
        )

    lines.append("")
    lines.append("*由千问Go生成并同步 · Generated by QwenGo*")
    lines.append("")

    with open(RECORDS_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def update_readme_md(data):
    """更新 README.md 的进度与每日记录"""
    total_days = len(data["days"])
    total_points = sum(len(d.get("points", [])) for d in data["days"])
    total_quiz = sum(len(d.get("quiz", [])) for d in data["days"])
    latest = data["days"][-1] if data["days"] else None

    latest_info = ""
    if latest:
        weeks = get_weeks_for_day(latest["day"])
        answered = latest["score"]["answered"]
        correct = latest["score"]["correct"]
        total = latest["score"]["total"]
        latest_info = f"- 最新一天：Day {latest['day']}（{latest['date']}）· {latest['theme']}"

    daily_records = []
    for day in reversed(data["days"]):
        weeks = get_weeks_for_day(day["day"])
        stage = get_stage_for_weeks(weeks)
        s = day["score"]
        day_file = f"days/day-{day['day']:03d}-{day['date']}.md"
        daily_records.append(
            f"- [Day {day['day']} · {day['date']} · {day['theme']}]({day_file})"
            f"（第{weeks}周：{stage}） · 作答 {s['correct']}/{s['total']}（已答 {s['answered']}）"
        )

    readme = f"""# AI 入门学习 · ai-learning-by-qwen

> **由千问Go生成并同步 · Generated by QwenGo**
>
> 这是千问Go为用户规划的 AI 应用型入门学习记录：约 12 周，每天 10 条知识点 + 10 道选择题，
> 每天由千问Go生成后自动同步到本仓库。内容标注来源为千问Go。

## 当前进度

- 路线：A 应用型 AI 工程师路线（约12周）
- 开始日期：{data['started_at']}
- 已同步：{total_days} 天 · {total_points} 条知识点 · {total_quiz} 道选择题
{latest_info}

## 怎么看

- 网页版：https://ouzhenye.github.io/ai-learning-by-qwen/ （GitHub Pages 已启用，可直接在线浏览）。
- 文字版：`days/` 目录下每天一个 Markdown 文件。
- 数据版：`data/learning.json` 是全部已同步内容的机器可读数据。

## 12 周路线

| 周次 | 阶段 | 目标 |
|---|---|---|
| 第 1-2 周 | AI全景、Python基础与大模型API | 能用Python调用大模型API并处理返回结果 |
| 第 3-4 周 | Prompt、上下文工程、结构化输出与Tool Calling | 能让模型稳定输出指定格式并调用工具 |
| 第 5-6 周 | Embedding、向量数据库与RAG知识库 | 能做一个基于自己资料的问答应用 |
| 第 7-8 周 | Agent、MCP与多工具工作流 | 能做一个可执行多步任务的智能体 |
| 第 9 周 | 机器学习、深度学习与Transformer核心原理 | 能讲清模型训练、推理与注意力机制 |
| 第 10 周 | 开源模型、本地部署与LoRA微调入门 | 能在本地或云端跑开源模型 |
| 第 11 周 | 评测、幻觉控制、安全、成本与延迟优化 | 能用评测集衡量应用质量 |
| 第 12 周 | 部署上线与综合项目 | 交付一个可访问的完整AI应用 |

## 每日记录

{chr(10).join(daily_records)}

## 同步工作流

1. 在网页上完成当日选择题作答
2. 点击"导出答题记录"按钮，下载 `quiz-state-YYYY-MM-DD.json`
3. 将文件发给千问Go，让它生成次日知识点
4. 运行 `python scripts/sync.py quiz-state-YYYY-MM-DD.json` 完成同步与推送

## 说明

- 本仓库同步学习内容与**作答记录（得分、错题、掌握度）**，经用户确认公开发布；作答汇总见 [RECORDS.md](RECORDS.md)。
- 作答在网页内完成并保存到浏览器本地存储，GitHub 上的记录在每次同步时更新；作答结果会用于调整次日内容。
- 来源标注：由千问Go生成并同步 · Generated by QwenGo。
"""

    with open(README_FILE, "w", encoding="utf-8") as f:
        f.write(readme)


def git_commit_and_push(message):
    """Git 提交并推送"""
    os.chdir(REPO_ROOT)
    try:
        subprocess.run(["git", "add", "-A"], check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", message], check=True, capture_output=True)
        subprocess.run(["git", "push", "origin", "main"], check=True, capture_output=True)
        print("✅ Git 提交并推送成功")
    except subprocess.CalledProcessError as e:
        print(f"⚠️ Git 操作失败: {e.stderr.decode('utf-8', errors='replace')}")
        print("  请手动执行: git add -A && git commit -m '...' && git push origin main")


def main():
    if len(sys.argv) < 2:
        print("用法: python scripts/sync.py <导出的答题记录JSON>")
        print("示例: python scripts/sync.py quiz-state-2026-12-30.json")
        sys.exit(1)

    quiz_file = Path(sys.argv[1])
    if not quiz_file.exists():
        print(f"❌ 文件不存在: {quiz_file}")
        sys.exit(1)

    print("📖 读取答题记录...")
    quiz_state = load_quiz_state(quiz_file)

    print("📊 读取 learning.json...")
    data = load_data()

    print("✏️ 更新分数和掌握度...")
    data = update_learning_json(data, quiz_state)

    # 收集薄弱知识点
    weak_points = get_weak_points(data)
    if weak_points:
        print(f"📝 发现 {len(weak_points)} 个需复习的知识点:")
        for wp in weak_points:
            print(f"   - {wp['title']} (Day {wp['day']})")

    # 计算新一天
    new_day_num = len(data["days"]) + 1
    new_date = date.today().isoformat()
    weeks = get_weeks_for_day(new_day_num)
    themes = ROADMAP_THEMES.get(weeks, ["综合复习"])
    theme_idx = (new_day_num - 1) % len(themes)
    new_theme = themes[theme_idx]

    print(f"📅 生成 Day {new_day_num} ({new_date}) · {new_theme}")

    # 添加新天骨架
    data = add_new_day_to_data(data, new_day_num, new_date, new_theme)

    # 生成 Markdown
    day_str = f"{new_day_num:03d}"
    md_path = DAYS_DIR / f"day-{day_str}-{new_date}.md"
    md_content = generate_day_markdown(data, new_day_num, new_date, new_theme, weak_points)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)
    print(f"📄 已生成: {md_path}")

    # 保存 learning.json
    save_data(data)
    print("💾 已更新: data/learning.json")

    # 更新 index.html
    update_index_html(data)
    print("🌐 已更新: index.html")

    # 更新 RECORDS.md 和 README.md
    update_records_md(data)
    print("📋 已更新: RECORDS.md")
    update_readme_md(data)
    print("📋 已更新: README.md")

    # Git 提交推送
    commit_msg = (
        f"Day {new_day_num}: {new_theme}\n\n"
        f"- 更新答题记录（基于用户作答）\n"
        f"- 生成次日内容骨架\n"
        f"- 薄弱知识点: {len(weak_points)} 个需复习\n\n"
        f"由千问Go生成并同步 · Generated by QwenGo"
    )
    print("🚀 提交并推送到 GitHub...")
    git_commit_and_push(commit_msg)

    print("\n✅ 同步完成！")
    print(f"   网页地址: https://ouzhenye.github.io/ai-learning-by-qwen/")
    if weak_points:
        print(f"\n💡 提示: 有 {len(weak_points)} 个知识点需复习，下次让千问Go生成内容时会针对性巩固。")


if __name__ == "__main__":
    main()
