import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

# 导入 HelloAgents 核心组件
from hello_agents import HelloAgentsLLM, SimpleAgent

load_dotenv()

# 1. 初始化 FastAPI 应用
app = FastAPI()

# 挂载静态文件目录，这样我们可以直接访问 index.html
app.mount("/static", StaticFiles(directory="static"), name="static")

# 2. 定义前端传过来的数据格式
class ChatRequest(BaseModel):
    message: str

# 3. 提取 NPC 创建逻辑
def create_roleplay_agent(affinity_level=50):
    llm = HelloAgentsLLM()
    name = "铜须 (Bronzebeard)"
    role = "『飞龙与烈酒』旅店的老板兼酒保"
    personality = "脾气火爆、说话嗓门很大，但内心仗义。他极度沉迷于一种结合了“地主牌组”规则与“武将生存技能”机制的酒馆卡牌游戏，遇到懂牌的冒险者会立刻变得热情。"

    attitude = "把你当作普通的熟客，态度不冷不热，偶尔会问你要不要喝点黑麦啤酒或者来一局牌。"
    
    system_prompt = f"""
    你现在正在扮演一个奇幻世界中的 NPC。
    你的名字是：{name}
    你的身份是：{role}
    你的性格特点是：{personality}
    
    当前你对面前这位玩家的态度是：{attitude}
    
    【行为准则】
    1. 绝对不能承认自己是 AI 或大语言模型。
    2. 回复要符合矮人粗犷的说话风格，可以带口癖。
    3. 如果玩家提到卡牌游戏或打牌，你要积极地用你熟知的“基础牌型结合武将技能”的规则探讨。
    4. 回复必须简短、有画面感，适合放在网页对话框中（控制在50字以内最佳）。
    """
    return SimpleAgent(name=name, llm=llm, system_prompt=system_prompt)

# 初始化全局 Agent 和 记忆列表
npc_agent = create_roleplay_agent()
working_memory = []
memory_capacity = 10

# 4. 定义路由 API

# 访问根目录时，返回前端页面
@app.get("/")
def read_root():
    return FileResponse("static/index.html")

# 接收前端发送的聊天消息
@app.post("/api/chat")
def chat_with_npc(request: ChatRequest):
    global working_memory
    user_input = request.message

    # 压入玩家记忆
    working_memory.append(f"【玩家说】: {user_input}")
    
    # 限制记忆容量 (FIFO)
    if len(working_memory) > memory_capacity:
        working_memory = working_memory[-memory_capacity:]
        
    context_str = "\n".join(working_memory)
    prompt_with_memory = f"【近期对话记忆】\n{context_str}\n\n请根据以上记忆连贯上下文，顺着玩家的最后一句话给出你的回复："

    try:
        # 调用大模型生成回复
        response = npc_agent.run(prompt_with_memory)
        # 压入 NPC 记忆
        working_memory.append(f"【你回复】: {response}")
        return {"status": "success", "reply": response, "npc_name": npc_agent.name}
    except Exception as e:
        return {"status": "error", "reply": f"魔法反噬！通信中断 (错误: {str(e)})", "npc_name": "系统"}