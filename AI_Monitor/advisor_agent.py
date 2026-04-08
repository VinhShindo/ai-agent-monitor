import json
import re
import os
from typing import Annotated, Literal, TypedDict, Dict, List, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langgraph.graph import StateGraph, START, END, MessagesState

# IMPORT HỆ THỐNG DỮ LIỆU VÀ AI MỚI
from integration_service import AIIntegrationManager

# ==============================================================================
# 1. KHỞI TẠO LLM & AI MANAGER (DÙNG CHUNG)
# ==============================================================================
shared_llm = ChatOpenAI(
    model="/hdd1/nckh_face/VinhShindo/model", 
    openai_api_key="EMPTY",
    openai_api_base="http://localhost:8000/v1",
    temperature=0.1,
    extra_body={"top_k": 20, "chat_template_kwargs": {"enable_thinking": False}}
)

# Khởi tạo Manager để load các model ML (.csv/.pkl)
ai_manager = AIIntegrationManager()

# ==============================================================================
# 2. AGENT STATE
# ==============================================================================
class AgentState(MessagesState):
    next_node: str
    ma_sv: str  # Định danh sinh viên để truy xuất DB
    original_query: str
    completed_steps: List[str]
    observations: List[Dict]
    warnings: List[str]

# ==============================================================================
# 3. CÁC NODES XỬ LÝ
# ==============================================================================

def supervisor_node(state: AgentState):
    query = state.get("original_query") or state["messages"][0].content
    past_steps = state.get("completed_steps", [])

    prompt = f"""Bạn là Quản lý điều phối hệ thống cố vấn FIT.
    Câu hỏi: "{query}"
    Đã thực hiện: {past_steps}

    QUY TẮC ĐIỀU HƯỚNG:
    - Nếu hỏi về rủi ro, điểm số, dự báo tương lai -> 'predictor'
    - Nếu hỏi về chọn ngành, tư vấn lộ trình, phân tích thế mạnh -> 'consultant'
    - Nếu hỏi về lịch thi, quy định, thủ tục -> 'admin'
    - Sau khi có dữ liệu từ các node trên, kết thúc tại 'reflector'.

    CHỈ TRẢ VỀ JSON: {{"next": "tên_node"}}"""
    
    try:
        response = shared_llm.invoke([{"role": "system", "content": prompt}] + state["messages"])
        res_json = json.loads(re.search(r'\{.*\}', response.content).group())
        goto = res_json["next"]
    except:
        goto = "predictor"
    
    return {"next_node": goto, "original_query": query}

def predictor_node(state: AgentState):
    query = state["original_query"].lower()
    ma_sv = state["ma_sv"]
    results, obs = [], []

    # 1. Dự báo GPA (LSTM)
    if any(k in query for k in ["gpa", "điểm", "học bổng"]):
        res_gpa = ai_manager.analyze_gpa(ma_sv)
        if res_gpa:
            results.append(f"📊 Dự báo GPA kỳ tới: {res_gpa}")
            obs.append({"tool": "gpa", "value": res_gpa})

    # 2. Rủi ro học vụ (XGBoost Risk)
    if any(k in query for k in ["rủi ro", "cảnh báo", "nguy cơ"]):
        res_risk = ai_manager.analyze_academic_risk(ma_sv)
        if res_risk:
            risk_text = "🚨 CAO" if res_risk['is_alert'] else "✅ THẤP"
            results.append(f"⚠️ Nguy cơ học vụ: {risk_text} ({res_risk['risk_probability']*100:.1f}%)")
            obs.append({"tool": "risk", "value": res_risk})

    # 3. Rủi ro môn học (XGBoost Subject)
    if any(k in query for k in ["môn", "trượt"]):
        sub_risks = ai_manager.analyze_subject_risks(ma_sv, semester=7)
        for res in sub_risks:
            results.append(f"📘 Môn {res['subject_name']}: Rủi ro {res['risk_level']}")

    return {
        "messages": [AIMessage(content="\n".join(results), name="predictor")],
        "completed_steps": state.get("completed_steps", []) + ["predictor"],
        "observations": state.get("observations", []) + obs
    }

def consultant_node(state: AgentState):
    query = state["original_query"].lower()
    ma_sv = state["ma_sv"]
    results = []

    # 1. Tư vấn chuyên ngành (Random Forest)
    if any(k in query for k in ["ngành", "nghề", "việc làm", "ai", "iot"]):
        res_career = ai_manager.analyze_career(ma_sv)
        if res_career:
            results.append(f"🎓 Chuyên ngành đề xuất: {res_career['recommended_major']}\n{res_career['analysis']}")

    # 2. LLM Tư vấn lộ trình
    prompt = f"Sinh viên {ma_sv} hỏi: {query}. Hãy đưa ra lời khuyên dựa trên xu hướng ngành IT hiện nay."
    ans = shared_llm.invoke(prompt).content
    results.append(ans)

    return {
        "messages": [AIMessage(content="\n".join(results), name="consultant")],
        "completed_steps": state.get("completed_steps", []) + ["consultant"]
    }

def admin_node(state: AgentState):
    res = "🏛️ THÔNG TIN QUY CHẾ & HÀNH CHÍNH:\n- Lịch thi học kỳ: Xem tại trang portal từ tuần 18.\n- Đăng ký chuyên ngành: Thực hiện vào cuối học kỳ 6.\n- Địa điểm VP Khoa: Tầng 3, tòa nhà FIT."
    return {"messages": [AIMessage(content=res, name="admin")], "completed_steps": state.get("completed_steps", []) + ["admin"]}

def reflection_node(state: AgentState):
    # Logic kiểm tra mâu thuẫn dữ liệu
    obs = state.get("observations", [])
    warnings = []
    
    r_val = next((o['value'] for o in obs if o['tool'] == 'risk'), None)
    g_val = next((o['value'] for o in obs if o['tool'] == 'gpa'), None)
    
    if r_val and g_val and r_val.get('risk_probability', 0) > 0.7 and g_val > 8.0:
        warnings.append("⚠️ Cảnh báo: GPA dự báo tốt nhưng rủi ro học vụ lại đang báo động, em cần chú ý sự ổn định.")

    return {"next_node": "final_answer", "warnings": warnings}

def final_answer_node(state: AgentState):
    all_content = "\n".join([m.content for m in state["messages"] if isinstance(m, AIMessage)])
    warnings_str = "\n".join([f"- {w}" for w in state.get("warnings", [])])
    
    prompt = f"""
    Bối cảnh: Bạn là một Giáo viên Cố vấn học tập rất tận tâm, am hiểu và tâm lý. 
    QUY TẮC XƯNG HÔ & PHONG CÁCH:
    1. BẮT BUỘC xưng là "Thầy" hoặc "Cô". Gọi sinh viên là "Em". 
    2. TUYỆT ĐỐI KHÔNG dùng từ: "mình", "bạn", "tôi", "người dùng".
    3. Văn phong: Gần gũi, trách nhiệm, đi thẳng vào vấn đề như đang tư vấn trực tiếp tại văn phòng Khoa.

    THÔNG TIN QUY CHẾ ĐIỂM (Dùng để giải thích cho em sinh viên):
    - >= 9.0: A+ (4.0) | 8.5 - 8.9: A (3.75) | 8.0 - 8.4: B+ (3.5)
    - 7.0 - 7.9: B (3.0) | 6.5 - 6.9: C+ (2.5)  | 5.5 - 6.4: C (2.0)
    - 5.0 - 5.4: D+ (1.5) | < 5.0: F (0.0)

    DỮ LIỆU HỆ THỐNG ĐÃ PHÂN TÍCH:
    {all_content}
    {warnings_str}

    NHIỆM VỤ:
    - Trả lời đầy đủ các câu hỏi của Em sinh viên.
    - Nếu có dự báo điểm, hãy dùng bảng quy chế trên để giải thích mức điểm chữ và GPA hệ 4 tương ứng.
    - Phải đưa ra lời khuyên hành động cụ thể.
    - KẾT THÚC bằng 1 câu hỏi gợi mở về khó khăn hoặc dự định của Em.

    Câu hỏi của Em sinh viên: "{state['original_query']}" 
    """

    final_res = shared_llm.invoke(prompt).content
    return {"messages": [AIMessage(content=final_res, name="final_advisor")], "next_node": END}

# ==============================================================================
# 4. XÂY DỰNG GRAPH
# ==============================================================================
builder = StateGraph(AgentState)
builder.add_node("supervisor", supervisor_node)
builder.add_node("predictor", predictor_node)
builder.add_node("consultant", consultant_node)
builder.add_node("admin", admin_node)
builder.add_node("reflector", reflection_node)
builder.add_node("final_answer", final_answer_node)

builder.add_edge(START, "supervisor")
builder.add_conditional_edges("supervisor", lambda x: x["next_node"])
builder.add_edge("predictor", "reflector")
builder.add_edge("consultant", "reflector")
builder.add_edge("admin", "reflector")
builder.add_conditional_edges("reflector", lambda x: x["next_node"])
builder.add_edge("final_answer", END)

app = builder.compile()

# ==============================================================================
# 5. DANH SÁCH TEST CASES (CẬP NHẬT THEO DỮ LIỆU THẬT)
# ==============================================================================
test_queries = [
    "Dựa trên bảng điểm của em, Thầy thấy em có nguy cơ trượt môn nào kỳ này không? Dự báo GPA kỳ tới của em là bao nhiêu?",
    "Em nên chọn chuyên ngành nào thì phù hợp với năng lực hiện tại của em nhất? Phân tích giúp em thế mạnh nhé.",
    "Hệ thống báo rủi ro học vụ của em khá cao, Thầy cho em lời khuyên để cải thiện và lịch thi kỳ này như thế nào ạ?",
    "Em muốn theo hướng Trí tuệ nhân tạo (AI), với điểm số hiện tại trong database, liệu lộ trình này có quá sức với em không?",
    "Phân tích tổng thể phong độ học tập của em từ kỳ 1 đến giờ và cho em một lời khuyên hành động cụ thể."
]

if __name__ == "__main__":
    # Mã sinh viên thực tế để test truy vấn Database
    MA_SV_TEST = '1771020760' 

    for q in test_queries:
        print(f"\n{'='*60}\n[SINH VIÊN HỎI]: {q}")
        inputs = {
            "messages": [HumanMessage(content=q)], 
            "ma_sv": MA_SV_TEST,
            "completed_steps": [], "observations": [], "warnings": []
        }
        
        for chunk in app.stream(inputs):
            for node, data in chunk.items():
                if "messages" in data:
                    content = data["messages"][-1].content
                    print(f"\n--- [BƯỚC: {node}] ---\n{content}")