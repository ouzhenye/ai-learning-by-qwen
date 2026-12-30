#!/usr/bin/env python3
"""重建 learning.json、Day 4 markdown 和 index.html"""

import json, os, re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ── 读取并修复旧的 learning.json ─────────────────────────────
raw_path = os.path.join(REPO, "data", "learning.json")
with open(raw_path, "r") as f:
    raw = f.read()

# 用状态机把 JSON 字符串值里未转义的 " 替换为 \u201c/\u201d
def fix_json_quotes(text):
    """Fix unescaped double quotes inside JSON string values."""
    result = []
    i = 0
    in_string = False
    string_start = -1
    
    while i < len(text):
        c = text[i]
        
        if not in_string:
            result.append(c)
            if c == '"':
                in_string = True
                string_start = i
        else:
            if c == '\\':
                # Escaped character - take both
                result.append(c)
                if i + 1 < len(text):
                    result.append(text[i+1])
                    i += 2
                    continue
            elif c == '"':
                # Check if this is end of string or inner quote
                # Look ahead: if next non-whitespace is : , } ] or end, it's end of string
                rest = text[i+1:].lstrip()
                if rest and rest[0] in ':,}]':
                    result.append(c)
                    in_string = False
                elif not rest:
                    result.append(c)
                    in_string = False
                else:
                    # Check if it could be a key (followed by :)
                    # or if it's an inner quote
                    # Inner quote: replace with Chinese quote
                    # Simple heuristic: alternate left/right
                    count = sum(1 for x in result[string_start+1:] if x in '\u201c\u201d')
                    if count % 2 == 0:
                        result.append('\u201c')
                    else:
                        result.append('\u201d')
            else:
                result.append(c)
        i += 1
    
    return ''.join(result)

fixed = fix_json_quotes(raw)

try:
    old_data = json.loads(fixed)
    print(f"✓ 成功解析旧 learning.json，已有 {len(old_data['days'])} 天")
except json.JSONDecodeError as e:
    print(f"✗ JSON 解析仍然失败: {e}")
    # 尝试更激进的修复
    # 把所有内嵌引号替换
    fixed2 = re.sub(r'(?<=\w)"(?=\w)', '\u201c', fixed)
    fixed2 = re.sub(r'(?<=[\u201c])"', '\u201d', fixed2)
    try:
        old_data = json.loads(fixed2)
        print(f"✓ 第二轮修复成功，已有 {len(old_data['days'])} 天")
    except:
        print("✗ 无法修复旧文件，将使用空数据重建")
        old_data = None

# ── Day 4 数据 ──────────────────────────────────────────────

DAY4_POINTS = [
    {
        "id": "AI-D004-01",
        "type": "核心概念",
        "title": "流式输出（SSE）让用户逐字看到回答，而非等待完整结果",
        "concept_tags": ["streaming", "sse", "server-sent-events"],
        "summary": "流式输出使用 Server-Sent Events（SSE）协议，服务端逐块（chunk）发送数据，每块通常是 JSON 格式，以 data: 开头。客户端逐块解析并实时显示，不用等全部生成完。",
        "example": "设置 stream=True 后，模型每生成几个 Token 就推送一块数据；用户界面逐块拼接，实现打字机效果。",
        "pitfall": "流式请求中不能简单地用 response.json() 一次性解析，需要逐行读取并以 data: 前缀过滤。",
        "mastery": "未学",
        "favorite": False
    },
    {
        "id": "AI-D004-02",
        "type": "核心概念",
        "title": "流式数据块需逐行解析，[DONE] 标记表示结束",
        "concept_tags": ["stream-parsing", "chunk-handling", "done-marker"],
        "summary": "SSE 流中每行以 data: 开头，内容是 JSON 块；最后一行是 data: [DONE]，表示生成完毕。中间的每个 JSON 块里通常有 delta 字段携带新增文本。",
        "example": "for line in response.iter_lines(): 逐行读取，跳过空行，去掉 data: 前缀，用 json.loads 解析，拼接 delta.content 直到遇到 [DONE]。",
        "pitfall": "空行和非 data: 开头的行要跳过；[DONE] 不是合法 JSON，不能对它调用 json.loads。",
        "mastery": "未学",
        "favorite": False
    },
    {
        "id": "AI-D004-03",
        "type": "核心概念",
        "title": "流式请求中出错处理与普通请求不同",
        "concept_tags": ["stream-error-handling", "partial-response"],
        "summary": "流式传输过程中可能遇到网络中断、服务端异常或超时。由于已经收到部分数据，不能像普通请求那样整体重试，需要记录已收到的内容并决定是续写还是放弃。",
        "example": "收到一半数据后连接断开，可以选择把已收到的部分展示给用户并标注不完整，或在短时间内重试并拼接。",
        "pitfall": "流式中途断开后盲目重试可能导致内容重复；应先检查已收到的数据量，再决定处理策略。",
        "mastery": "未学",
        "favorite": False
    },
    {
        "id": "AI-D004-04",
        "type": "核心概念",
        "title": "多轮对话的实现方式——每次请求发送完整 messages 历史",
        "concept_tags": ["multi-turn-conversation", "messages-history", "stateless-model"],
        "summary": "巩固：模型本身不记住之前的对话（这是推理，不是训练）。应用层每次调用 API 时，必须把全部历史 messages（含 system、user、assistant）重新发送，模型才能理解上下文。",
        "example": "第 3 轮对话时，messages 数组包含 system + 第 1 轮 user/assistant + 第 2 轮 user/assistant + 第 3 轮 user，共 7 条消息。",
        "pitfall": "只发当前问题而不带历史，模型就像第一次见面——这是新手最常犯的多轮对话错误。模型没有记忆，每次都是全新推理。",
        "mastery": "未学",
        "favorite": False
    },
    {
        "id": "AI-D004-05",
        "type": "核心概念",
        "title": "对话历史超过 Token 上限时的截断策略",
        "concept_tags": ["history-truncation", "token-budget", "conversation-management"],
        "summary": "当对话轮次很多时，完整历史可能超出上下文窗口。常见策略是保留 system 消息和最近 N 轮，裁掉最早的轮次；更高级的做法是用摘要替代旧轮次。",
        "example": "上下文窗口 8K Token，system 占 500，每轮约 300；最多保留约 25 轮，超出后从最早的轮次开始删除。",
        "pitfall": "不要简单地把 system 消息也截掉；system 通常承载核心规则，丢了会改变模型行为。",
        "mastery": "未学",
        "favorite": False
    },
    {
        "id": "AI-D004-06",
        "type": "案例",
        "title": "system、user、assistant 三种角色的常见误用",
        "concept_tags": ["role-misuse", "system-user-assistant"],
        "summary": "巩固：system 应在 messages 开头只出现一次，定义模型行为规则；user 是用户的输入；assistant 是模型之前的回复。常见错误是在每条消息前都重复 system，或把模型回复标记成 user。",
        "example": "错误：每条 user 前都加一条 system；正确：messages = [system, user1, assistant1, user2, assistant2, user3]。",
        "pitfall": "role 写错（如写成 'bot' 或 'ai'）会被 API 拒绝或忽略；必须用标准的 system/user/assistant。",
        "mastery": "未学",
        "favorite": False
    },
    {
        "id": "AI-D004-07",
        "type": "代码",
        "title": "Python 实现流式输出的最小代码骨架",
        "concept_tags": ["python-streaming-code", "requests-stream", "iter-lines"],
        "summary": "用 requests 的 stream=True 配合 iter_lines() 逐行读取 SSE 流，解析每行 JSON 并拼接 delta.content，实现实时显示。",
        "example": "resp = requests.post(url, json={**payload, 'stream': True}, stream=True, timeout=60)\nfor line in resp.iter_lines():\n    if line and line.startswith(b'data: '):\n        chunk = line[6:].decode()\n        if chunk == '[DONE]': break\n        data = json.loads(chunk)\n        text = data['choices'][0].get('delta', {}).get('content', '')\n        print(text, end='', flush=True)",
        "pitfall": "忘记 stream=True 参数会导致收不到流式数据；忘记 flush=True 会让输出积攒后才一次性显示。",
        "mastery": "未学",
        "favorite": False
    },
    {
        "id": "AI-D004-08",
        "type": "底层原理",
        "title": "多轮对话中 Token 消耗随轮次线性增长",
        "concept_tags": ["token-cost-growth", "conversation-economics"],
        "summary": "每次 API 调用都要发送完整历史，所以第 N 轮的输入 Token 数大约是前 N-1 轮所有内容的总和。对话越长，单次调用的 Token 消耗越大，成本也随之增长。",
        "example": "10 轮对话，每轮平均 200 Token 输入+100 Token 输出；到第 10 轮时输入已经是 2000 Token，总消耗远超单轮。",
        "pitfall": "不做 Token 预算管理会让成本悄悄失控；长对话要主动截断或摘要，不能无限追加。",
        "mastery": "未学",
        "favorite": False
    },
    {
        "id": "AI-D004-09",
        "type": "常见避坑",
        "title": "别在 system 里放对话历史，也别在每条消息前重复 system",
        "concept_tags": ["system-misuse", "prompt-structure"],
        "summary": "system 只应在 messages 数组开头出现一次。把它塞进每条 user 消息前面，既浪费 Token 又可能让模型困惑。对话历史应通过 user/assistant 角色自然排列来传递。",
        "example": "正确：[system, user1, assistant1, user2]；错误：[system, user1, system, assistant1, system, user2]。",
        "pitfall": "重复 system 不仅浪费 Token，还可能让模型对规则的优先级产生混淆。",
        "mastery": "未学",
        "favorite": False
    },
    {
        "id": "AI-D004-10",
        "type": "小练习",
        "title": "实现一个支持 3 轮对话的小助手并观察 messages 增长",
        "concept_tags": ["exercise-multi-turn-assistant"],
        "summary": "写一个函数，维护一个 messages 列表，每次用户输入后追加 user 消息、调用 API、追加 assistant 回复，并打印当前 messages 的总长度。",
        "example": "运行 3 轮后，打印 messages 列表观察：应该有 1 条 system + 3 条 user + 3 条 assistant = 7 条消息。观察每轮的 Token 数是否在增长。",
        "pitfall": "练习重点是观察 messages 列表的增长规律和 Token 消耗的变化，而不是模型回答的内容本身。",
        "mastery": "未学",
        "favorite": False
    }
]

# 根据前3天错题，针对性设计 quiz 巩固
DAY4_QUIZ = [
    {
        "point_id": "AI-D004-01",
        "question": "用流式输出调用 API 时，用户看到文字逐字出现。这背后的机制是？",
        "options": [
            "A. 模型先完整生成再一次性发送，前端模拟打字效果",
            "B. 模型边生成边通过 SSE 逐块推送数据，客户端逐块拼接显示",
            "C. 客户端不断轮询服务器获取新内容",
            "D. 模型把回答拆成多条独立短信依次发送"
        ],
        "answer": "B",
        "explanation": "SSE 让服务端逐块推送生成的 Token，客户端实时拼接显示，不是先完整生成再发。"
    },
    {
        "point_id": "AI-D004-02",
        "question": "处理 SSE 流时，最后一行的 data: [DONE] 应该怎么处理？",
        "options": [
            "A. 直接 json.loads('[DONE]') 解析",
            "B. 跳过它，因为 [DONE] 不是合法 JSON，对它解析会报错",
            "C. 把它当作一个普通的数据块拼接到结果中",
            "D. 它表示出错，需要立刻重试整个请求"
        ],
        "answer": "B",
        "explanation": "[DONE] 是结束标记，不是 JSON 数据，不能对它调用 json.loads，应单独判断并跳出循环。"
    },
    {
        "point_id": "AI-D004-03",
        "question": "流式传输到一半网络断开，已收到部分回答。与普通请求超时相比，处理策略的关键区别是？",
        "options": [
            "A. 完全一样，直接整体重试即可",
            "B. 流式中途断开后不能简单整体重试，需要记录已收到的内容并决定续写或放弃",
            "C. 流式不会中途断开，这种情况不可能发生",
            "D. 应该把已收到的内容丢弃并换用非流式模式"
        ],
        "answer": "B",
        "explanation": "流式已收到部分数据，简单重试会丢失已有内容并可能重复计费；需要更精细的处理策略。"
    },
    {
        "point_id": "AI-D004-04",
        "question": "你发现多轮对话中，模型对第 1 轮提到的偏好完全忘了。但第 1 轮的 messages 确实发了。最可能的原因是？",
        "options": [
            "A. 模型在对话中悄悄学习并覆盖旧记忆",
            "B. 模型不做事实核查所以忘了",
            "C. 第 1 轮的内容被对话历史截断策略裁掉了，不在本次请求的 messages 中",
            "D. 模型的训练参数被对话改写了"
        ],
        "answer": "C",
        "explanation": "模型无记忆（推理不改参数），'忘了'说明该信息没出现在本次请求的 messages 中——被截断了。"
    },
    {
        "point_id": "AI-D004-05",
        "question": "对话已经有 20 轮，每次请求都带上完整历史。你注意到 API 开始报错。最可能的原因是？",
        "options": [
            "A. 模型只支持 5 轮对话",
            "B. 完整历史加上 system 和新消息超过了上下文窗口的 Token 上限",
            "C. 对话轮次太多导致模型参数过载",
            "D. API Key 在多轮后被自动吊销"
        ],
        "answer": "B",
        "explanation": "每轮累积的 Token 最终超过上下文窗口上限；模型不限制轮次，限制的是总 Token 数。"
    },
    {
        "point_id": "AI-D004-06",
        "question": "在多轮对话的 messages 中，下列哪种做法是正确的？",
        "options": [
            "A. 每条 user 消息前都加一条 system 来强调规则",
            "B. 把模型的回复标记为 user 角色，方便下轮引用",
            "C. system 只在开头出现一次，之后按 user/assistant 交替排列",
            "D. 只保留最后一轮 user 消息，历史全部丢弃"
        ],
        "answer": "C",
        "explanation": "system 只放开头一次，历史通过 user/assistant 角色自然排列传递上下文。"
    },
    {
        "point_id": "AI-D004-07",
        "question": "用 Python 实现流式输出时，requests.post 必须加哪个参数才能逐块接收数据？",
        "options": [
            "A. json=True",
            "B. stream=True",
            "C. timeout=0",
            "D. headers={'stream': 'yes'}"
        ],
        "answer": "B",
        "explanation": "stream=True 让 requests 不等待完整响应，而是逐块读取数据流。"
    },
    {
        "point_id": "AI-D004-08",
        "question": "对话已经进行了 10 轮，每轮平均 200 Token。与第 1 轮相比，第 10 轮的 API 调用成本大约是？",
        "options": [
            "A. 完全一样，每次调用费用固定",
            "B. 约 10 倍，因为第 10 轮的输入包含前 9 轮全部历史加当前问题",
            "C. 约一半，因为模型已经熟悉了对话内容",
            "D. 无法比较，Token 计费与轮次无关"
        ],
        "answer": "B",
        "explanation": "每次请求发送完整历史，第 10 轮输入约为前 9 轮 + 当前问题，Token 消耗线性增长。"
    },
    {
        "point_id": "AI-D004-09",
        "question": "代码里每条 user 消息前都重复了一条 system，说\"你是简洁助手\"。这样做的后果是？",
        "options": [
            "A. 模型每次都被重新初始化，效果更好",
            "B. 浪费 Token 且可能让模型对规则优先级困惑",
            "C. 没有任何影响，system 可以重复出现",
            "D. 会导致 API 直接报错"
        ],
        "answer": "B",
        "explanation": "重复 system 浪费 Token，并可能让模型对规则的优先级和范围产生混淆。"
    },
    {
        "point_id": "AI-D004-10",
        "question": "练习中实现 3 轮对话助手后，messages 列表应该有几条消息？",
        "options": [
            "A. 3 条，每轮一条 user",
            "B. 4 条，system + 3 条 user",
            "C. 7 条，1 条 system + 3 条 user + 3 条 assistant",
            "D. 6 条，3 条 user + 3 条 assistant"
        ],
        "answer": "C",
        "explanation": "3 轮对话 = 1 system + 3 user + 3 assistant = 7 条消息。"
    }
]

# ── 构建新数据 ──────────────────────────────────────────────

if old_data:
    data = old_data
else:
    data = {
        "title": "AI 入门学习",
        "generated_by": "千问Go",
        "attribution": "由千问Go生成并同步 · Generated by QwenGo",
        "repository": "https://github.com/ouzhenye/ai-learning-by-qwen",
        "route": "A 应用型 AI 工程师路线（约12周）",
        "started_at": "2026-12-29",
        "roadmap": [],
        "days": [],
        "note": "本仓库由千问Go每日自动生成并同步，包含学习内容与作答记录（得分、错题、掌握度），经用户确认公开发布。"
    }

# 更新 attribution
data["generated_by"] = "千问Go"
data["attribution"] = "由千问Go生成并同步 · Generated by QwenGo"
data["repository"] = "https://github.com/ouzhenye/ai-learning-by-qwen"

# 更新已有 days 的 quiz 格式（确保 user_answer 和 correct 字段存在）
for day in data["days"]:
    for q in day.get("quiz", []):
        if "user_answer" not in q:
            q["user_answer"] = None
        if "correct" not in q:
            q["correct"] = None

# 检查是否已有 Day 4
existing_days = [d["day"] for d in data["days"]]
if 4 not in existing_days:
    day4 = {
        "day": 4,
        "date": "2026-12-30",
        "theme": "流式输出与多轮对话工程",
        "stage": "第1-2周：AI全景、Python基础与大模型API",
        "score": {
            "answered": 0,
            "correct": 0,
            "total": 10
        },
        "points": DAY4_POINTS,
        "quiz": DAY4_QUIZ
    }
    data["days"].append(day4)
    print("✓ 已添加 Day 4")
else:
    # 更新已有 Day 4
    for d in data["days"]:
        if d["day"] == 4:
            d["points"] = DAY4_POINTS
            d["quiz"] = DAY4_QUIZ
            d["theme"] = "流式输出与多轮对话工程"
            d["date"] = "2026-12-30"
            print("✓ 已更新 Day 4")
            break

# ── 写 learning.json ─────────────────────────────────────────

json_path = os.path.join(REPO, "data", "learning.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print(f"✓ 写入 learning.json ({os.path.getsize(json_path)} bytes)")

# ── 生成 Day 4 Markdown ──────────────────────────────────────

def generate_markdown(day_data):
    lines = []
    d = day_data
    lines.append(f"# Day {d['day']} · {d['date']} · {d['theme']}")
    lines.append("")
    lines.append(f"> {data['attribution']}")
    lines.append("")
    lines.append(f"- 所属阶段：{d['stage']}")
    lines.append(f"- 知识点：{len(d['points'])} 条 · 选择题：{len(d['quiz'])} 道")
    lines.append(f"- 作答记录：已答 {d['score']['answered']}/{d['score']['total']}，答对 {d['score']['correct']} 题")
    lines.append("")
    lines.append("## 知识点")
    lines.append("")
    
    for i, p in enumerate(d["points"], 1):
        lines.append(f"### {i}. [{p['type']}] {p['title']}")
        lines.append("")
        lines.append(p["summary"])
        lines.append("")
        lines.append(f"- **例子**：{p['example']}")
        lines.append(f"- **易错点**：{p['pitfall']}")
        tags = ", ".join(p.get("concept_tags", []))
        lines.append(f"- **标签**：{tags}")
        lines.append(f"- **掌握度**：{p.get('mastery', '未标记')}")
        lines.append("")
    
    lines.append("## 选择题")
    lines.append("")
    
    for i, q in enumerate(d["quiz"], 1):
        lines.append(f"### {i}. {q['question']}")
        lines.append("")
        for opt in q["options"]:
            lines.append(f"- {opt}")
        lines.append("")
        lines.append("<details><summary>答案与解析（先做完再看）</summary>")
        lines.append("")
        lines.append(f"**答案：{q['answer']}**。{q['explanation']}")
        lines.append("")
        lines.append("</details>")
        lines.append("")
    
    lines.append("---")
    lines.append("")
    lines.append(f"*{data['attribution']}*")
    lines.append("")
    
    return "\n".join(lines)

day4_data = [d for d in data["days"] if d["day"] == 4][0]
md_content = generate_markdown(day4_data)
md_path = os.path.join(REPO, "days", "day-004-2026-12-30.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write(md_content)
print(f"✓ 写入 {os.path.basename(md_path)}")

# ── 生成 index.html ──────────────────────────────────────────

total_days = len(data["days"])
total_points = sum(len(d["points"]) for d in data["days"])
total_quiz = sum(len(d["quiz"]) for d in data["days"])
latest_date = max(d["date"] for d in data["days"])

data_json = json.dumps(data, ensure_ascii=False)

html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI 入门学习 · 由千问Go生成</title>
<meta name="description" content="AI 应用型入门学习记录，由千问Go每日生成并同步。">
<style>
:root{{--bg:#f7f7f5;--card:#fff;--text:#1a1a1a;--muted:#666;--border:#e3e3de;--accent:#6b4fd8;--ok:#1a7f37;--bad:#c0392b}}
@media(prefers-color-scheme:dark){{:root{{--bg:#141414;--card:#1e1e1e;--text:#eee;--muted:#aaa;--border:#333;--accent:#a68fff;--ok:#3fb950;--bad:#f85149}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;line-height:1.65}}
main{{max-width:860px;margin:0 auto;padding:24px 16px 48px}}
.badge{{display:inline-block;background:var(--accent);color:#fff;border-radius:999px;padding:2px 12px;font-size:13px}}
.stats{{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}}
.stat{{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:10px 18px}}
.stat b{{font-size:22px;display:block}}
input[type=search]{{width:100%;padding:10px 14px;border:1px solid var(--border);border-radius:10px;background:var(--card);color:var(--text);font-size:15px}}
.card{{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:16px 18px;margin:12px 0}}
.type{{color:var(--accent);font-size:13px;font-weight:600}}
.tag{{color:var(--muted);font-size:12px;margin-right:6px}}
.muted{{color:var(--muted)}}
button.opt{{display:block;width:100%;text-align:left;margin:6px 0;padding:9px 12px;border:1px solid var(--border);border-radius:8px;background:transparent;color:var(--text);cursor:pointer;font-size:15px}}
button.opt.correct{{border-color:var(--ok);color:var(--ok)}}
button.opt.wrong{{border-color:var(--bad);color:var(--bad)}}
.quiz-result{{margin:8px 0;padding:8px 12px;border-radius:8px;font-size:14px}}
.quiz-result.pass{{background:rgba(26,127,55,0.1);color:var(--ok)}}
.quiz-result.fail{{background:rgba(192,57,43,0.1);color:var(--bad)}}
footer{{margin-top:40px;color:var(--muted);font-size:14px;border-top:1px solid var(--border);padding-top:16px}}
a{{color:var(--accent)}}
.day-nav{{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}}
.day-btn{{padding:6px 14px;border:1px solid var(--border);border-radius:8px;background:var(--card);color:var(--text);cursor:pointer;font-size:14px}}
.day-btn.active{{background:var(--accent);color:#fff;border-color:var(--accent)}}
.progress-bar{{height:6px;background:var(--border);border-radius:3px;margin:4px 0 12px}}
.progress-fill{{height:100%;border-radius:3px;background:var(--ok)}}
</style>
</head>
<body>
<main>
<p><span class="badge">由千问Go生成并同步 · Generated by QwenGo</span></p>
<h1>AI 入门学习</h1>
<p class="muted">A 应用型 AI 工程师路线（约12周） · 每天 10 条知识点 + 10 道选择题 · 内容最新日期 {latest_date}</p>
<div class="stats">
<div class="stat"><b>{total_days}</b>已学天数</div>
<div class="stat"><b>{total_points}</b>知识点</div>
<div class="stat"><b>{total_quiz}</b>选择题</div>
</div>
<input type="search" id="q" placeholder="搜索知识点关键词…">
<div class="day-nav" id="day-nav"></div>
<div id="app"></div>
<footer>
<p>由千问Go生成并同步 · Generated by QwenGo。本页包含作答记录（得分、错题、掌握度），经用户确认公开发布。</p>
<p>仓库：<a href="https://github.com/ouzhenye/ai-learning-by-qwen">https://github.com/ouzhenye/ai-learning-by-qwen</a></p>
</footer>
</main>
<script>
const DATA={data_json};
const app=document.getElementById('app');
const navEl=document.getElementById('day-nav');
let activeDay=null;

function esc(s){{const d=document.createElement('div');d.textContent=s??'';return d.innerHTML}}

// 从 localStorage 恢复作答记录
function loadAnswers(dayNum){{
  const saved={{}};
  for(let i=0;i<10;i++){{
    try{{
      const v=localStorage.getItem('qwen-ai-quiz-'+dayNum+'-'+i);
      if(v) saved[i]=v;
    }}catch(e){{}}
  }}
  return saved;
}}

function saveAnswer(dayNum,qIdx,answer){{
  try{{localStorage.setItem('qwen-ai-quiz-'+dayNum+'-'+qIdx,answer)}}catch(e){{}}
}}

function renderNav(){{
  let h='';
  h+='<button class="day-btn'+(activeDay===null?' active':'')+'" data-day="all">全部</button>';
  for(const day of DATA.days){{
    const saved=loadAnswers(day.day);
    const answered=Object.keys(saved).length;
    h+='<button class="day-btn'+(activeDay===day.day?' active':'')+'" data-day="'+day.day+'">Day '+day.day+' ('+answered+'/10)</button>';
  }}
  navEl.innerHTML=h;
  navEl.querySelectorAll('.day-btn').forEach(btn=>btn.addEventListener('click',()=>{{
    const v=btn.dataset.day;
    activeDay=v==='all'?null:+v;
    renderNav();
    render(document.getElementById('q').value);
  }}));
}}

function render(filter){{
  const f=(filter||'').trim().toLowerCase();
  let h='';
  const days=activeDay?DATA.days.filter(d=>d.day===activeDay):[...DATA.days].reverse();

  for(const day of days){{
    const pts=day.points.filter(p=>!f||JSON.stringify(p).toLowerCase().includes(f));
    if(f&&!pts.length) continue;
    const saved=loadAnswers(day.day);
    const answered=Object.keys(saved).length;
    let correct=0;
    for(const [idx,ans] of Object.entries(saved)){{
      if(day.quiz[+idx]&&ans===day.quiz[+idx].answer) correct++;
    }}

    h+='<h2>Day '+day.day+' · '+esc(day.date)+' · '+esc(day.theme)+'</h2>';
    h+='<p class="muted">'+esc(day.stage)+' · 作答 '+correct+'/'+answered+'（已答 '+answered+'/10）</p>';
    if(answered>0){{
      h+='<div class="progress-bar"><div class="progress-fill" style="width:'+(answered*10)+'%"></div></div>';
    }}

    pts.forEach((p,i)=>{{
      h+='<div class="card"><div class="type">'+esc(p.type)+'</div><h3>'+esc(p.title)+'</h3><p>'+esc(p.summary)+'</p><p><b>例子：</b>'+esc(p.example)+'</p><p><b>易错点：</b>'+esc(p.pitfall)+'</p><p>'+(p.concept_tags||[]).map(t=>'<span class="tag">#'+esc(t)+'</span>').join('')+'<span class="tag">掌握度：'+esc(p.mastery||'未标记')+'</span></p></div>';
    }});

    if(!f){{
      h+='<h3>今日选择题</h3>';
      day.quiz.forEach((q,qi)=>{{
        const userAns=saved[qi]||null;
        h+='<div class="card"><p><b>'+(qi+1)+'.</b> '+esc(q.question)+'</p>';
        q.options.forEach((o,oi)=>{{
          const letter='ABCD'[oi];
          let cls='';
          if(userAns){{
            if(letter===q.answer) cls=' correct';
            else if(letter===userAns) cls=' wrong';
          }}
          h+='<button class="opt'+cls+'" data-day="'+day.day+'" data-q="'+qi+'" data-o="'+letter+'">'+esc(o)+(letter===userAns?' ← 你的作答':'')+'</button>';
        }});
        if(userAns){{
          const ok=userAns===q.answer;
          h+='<div class="quiz-result '+(ok?'pass':'fail')+'">'+(ok?'✅ 答对。':'❌ 答错，正确答案是 '+q.answer+'。')+esc(q.explanation)+'</div>';
        }}
        h+='</div>';
      }});
    }}
  }}
  app.innerHTML=h||'<p class="muted">没有匹配的知识点。</p>';

  // 绑定选择题点击
  app.querySelectorAll('button.opt').forEach(btn=>{{
    if(btn.classList.contains('correct')||btn.classList.contains('wrong')) return; // 已作答
    btn.addEventListener('click',()=>{{
      const day=DATA.days.find(d=>d.day==btn.dataset.day);
      const q=day.quiz[+btn.dataset.q];
      const card=btn.parentElement;
      const isCorrect=btn.dataset.o===q.answer;

      // 标记所有选项
      card.querySelectorAll('button.opt').forEach(b=>{{
        b.classList.toggle('correct',b.dataset.o===q.answer);
        b.classList.toggle('wrong',b===btn&&!isCorrect);
        // 移除未作答状态的点击
        if(!b.classList.contains('correct')&&!b.classList.contains('wrong')){{
          b.style.pointerEvents='none';
        }}
      }});

      // 显示解析
      let exp=card.querySelector('.quiz-result');
      if(!exp){{
        exp=document.createElement('div');
        exp.className='quiz-result';
        card.appendChild(exp);
      }}
      exp.className='quiz-result '+(isCorrect?'pass':'fail');
      exp.textContent=(isCorrect?'✅ 答对。':'❌ 答错，正确答案是 '+q.answer+'。')+q.explanation;

      // 保存作答
      saveAnswer(day.day,btn.dataset.q,btn.dataset.o);

      // 更新导航
      renderNav();
    }});
  }});
}}

renderNav();
render('');
document.getElementById('q').addEventListener('input',e=>render(e.target.value));
</script>
</body>
</html>'''

html_path = os.path.join(REPO, "index.html")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"✓ 写入 index.html ({os.path.getsize(html_path)} bytes)")

print("\n=== 生成完成 ===")
print(f"  learning.json: {total_days} 天, {total_points} 知识点, {total_quiz} 选择题")
print(f"  day-004-2026-12-30.md: Day 4 知识点 + 选择题")
print(f"  index.html: 交互式学习网页（支持答题记录 localStorage 持久化）")
