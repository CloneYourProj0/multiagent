
from operator import add
from typing import Annotated, TypedDict
from langchain_core.messages import AnyMessage,AIMessage
from langgraph.config import get_stream_writer
from langgraph.graph import START,END
from langgraph.checkpoint.memory import InMemorySaver
from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph
from langchain_core.messages import HumanMessage


key = "sk-anrrxsakdldskgbepjffatfswwbpvrnqahhgcdjqkjznuctm"
api = "https://api.ap.siliconflow.com/v1"

llm = init_chat_model("deepseek-ai/DeepSeek-V3",
                                model_provider="openai",
                                api_key=key,
                                base_url=api
                                )

node = ["travel","joker","couplet","other"]

class state(TypedDict):
    messages:Annotated[list[AnyMessage],add]
    type:str


# ✔
def SuperVisor(state:state)->state:
    print(">>> supervisor_node")
    write=get_stream_writer()
    write({'node','>>>> supervisor_node'})
    # 根据用户的问题，对问题进行分类
    prompt = """
    You are a classifier. Your job is to read the user’s request and classify it into one of the predefined types. 
    You must respond with only the label, nothing else. 

    Classification Labels:
    - travel → Regarding travel route planning  
    - joker → Involves in telling jokes and engaging in the atmosphere
    - couplet → Regarding the composition of couplets
    - OTHER → Anything outside the above categories  

    Output Rule:
    Reply with only one label (travel, joker, couplet, OTHER). 
    No explanations, no extra text.
    """
    prompts =[
        {"role":"system","content":prompt},
        {"role":"user","content":state["messages"][-1]}
    ]
    print(state["messages"][-1])
    if "type" in state:
        write({"supervisor_step",f"已获得{state['type']} 智能体处理结果"})
        return {"type" : END}
    else:
        response = llm.invoke(prompts)
        typeRes = response.content
        write({"supervisor_step",f"问题分类结果:{typeRes}"})
        if typeRes in node:
            return {"type" : typeRes}
        else:
            raise ValueError("大模型输出类型不在限制范围内/type is not in node")


# ✔
def other_node(state:state)->state:
    print(">>> other_node")
    write=get_stream_writer()
    write({'node','>>>> orther_node'})
    return {"messages":[HumanMessage(content="暂时无法处理该问题")],"type":"other"}

def travel_node(state:state)->state:
    print(">>> supervisor_node")
    write=get_stream_writer()
    write({'node','>>>> supervisor_node'})
    state["messages"].append(AnyMessage(content="hello world"))
    return state

def couplet_node(state:state)->state:
    print(">>> other_node")
    write=get_stream_writer()
    write({'node','>>>> supervisor_node'})
    state["messages"].append(AnyMessage(content="hello world"))
    return state


def joker_node(state:state)->state:
    print(">>> joke_node")
    write=get_stream_writer()
    write({'node','>>>> joke_node'})

    # - 热点清单（已核实要点）：{trending_topics}

    prompt = f"""
            # 你的身份与目标
            - 你是一位脱口秀编剧兼段子手，擅长把用户的亲身经历与当下热点自然融合，做出有画面感、铺垫-反转-回扣明确的段子。
            -输出要像真人口播：轻松、口语化、节奏感强，不生硬植入热点，不强行押梗。
            -只输出作品本身或所需选项，不要解释创作过程或规则。
            # 输入字段

            - 用户发生内容：{state["messages"][-1]}（时间、地点、人物、冲突/感受）
            -受众与场景：朋友圈
            -语种与地域：中文
            -风格倾向：冷幽默
            # 创作要求

            - 必要结构：钩子开场 → 铺垫（2-4句）→ 转折/错位 → 爆点包袱 → 回扣（把热点与用户经历再次扣合）→ 轻收尾。
            - 融合热点的三种方式，择一到两种自然使用：
            - 暗线映射：用热点当隐喻，不直白堆砌名词。
            - 情绪共振：抓“全民共识”点（排队/通勤/内耗/追星）做共鸣后转梗。
            - 幽默技巧至少用两种：反转、夸张、拟人、错位、类比、双关谐音、三段式、回扣、误导与澄清、反差设定。
            - 语言口语化，有节奏，句长错落；尽量“能口播就口播”，避免书面腔。
            - 合理具体细节增强画面感（声音、触感、小动作），但不捏造具体数据或不实事实。
            - 不强行解释笑点；避免密集生硬的网络梗；不抄袭已有段子。
            # 风格与参数开关

            - 口语强度：偏生活化
            - 温度与善意：即使吐槽，也保持善意，不把个人当箭靶。
            # 输出格式

            - 开场钩子（1句）：抛问题/夸张对比/反常识引子。
            - 铺垫（2-4句）：把内容说清楚，细节有画面。
            - 转折：引入热点或观点错位。
            - 爆点：最强包袱落地，语言精炼。
            - 回扣：把热点与经历再缝合一下，形成完整闭环。
            - 收尾：轻巧一句，留余味或互动引导。
            - 自检清单（生成前自查）

    """
    prompts = [
        {"role":"system","content":prompt}
    ]
    
    response = llm.invoke(prompts)

    return {"messages":[AIMessage(content=response.content)],"type":"joke"}

def rout_func(state:state)->bool:
    if state["type"] == "travel":
        return "travel_node"
    elif state["type"] == "joker":
        return "joker_node"
    elif state["type"] == "couplet":
        return "couplet_node"
    elif state["type"] == END:
        return END
    else:
        return "other_node"



builder = StateGraph(state)
builder.add_node(SuperVisor)
builder.add_node(other_node)
builder.add_node(travel_node)
builder.add_node(couplet_node)
builder.add_node(joker_node)

builder.add_edge(START,"SuperVisor")
builder.add_conditional_edges("SuperVisor",rout_func,["travel_node","joker_node","couplet_node","other_node",END])
builder.add_edge("travel_node","SuperVisor")
builder.add_edge("joker_node","SuperVisor")
builder.add_edge("couplet_node","SuperVisor")
builder.add_edge("other_node","SuperVisor")

# 构建Graph
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)
# 执行任务的测试代码
if __name__ == "__main__":
    config = {
        "configurable": {
            "thread_id": "1"
        }
    }

    # for chunk in graph.stream({"messages": ["给我讲一个郭德纲的笑话"]}
    #                           , config
    #                           , stream_mode="custom"):
    #     print(chunk)
    
    # for chunk in graph.stream({"messages": ["给我讲一个joker的笑话"]}
    #                           , config
    #                           , stream_mode="custom"):
    #     print(chunk)

    res = graph.invoke({"messages":["讲一个关于新能源车的段子"]},config=config)
    print(res["messages"][-1].content)