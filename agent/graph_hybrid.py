import json
import dspy
from typing import TypedDict, List, Literal
from langgraph.graph import StateGraph, END

# تأكد إن planner متعرف صح في ملف dspy_signatures
from agent.dspy_signatures import setup_dspy, router, planner, sql_gen, synthesizer
from agent.rag.retrieval import SimpleRetriever
from agent.tools.sqlite_tool import SQLiteTool

# Initialize Tools & Models
setup_dspy()
retriever_tool = SimpleRetriever()
sqlite_tool = SQLiteTool()


# ==========================================
# 1. Define State
# ==========================================
class AgentState(TypedDict):
    question: str
    format_hint: str

    # Internal State
    classification: str
    docs: List[dict]
    constraints: str
    schema: str
    sql_query: str
    sql_result: str
    sql_error: str
    attempts: int

    # Output
    final_output: dict


# ==========================================
# 2. Define Nodes
# ==========================================

def router_node(state: AgentState):
    """Classifies the question."""
    print(f"--- Routing: {state['question']} ---")
    pred = router(question=state['question'])

    # تنظيف النص الناتج
    cls = pred.classification.lower().strip().replace("'", "").replace('"', '')

    # Fallback logic
    if "hybrid" in cls:
        cls = "hybrid"
    elif "sql" in cls:
        cls = "sql"
    elif "rag" in cls:
        cls = "rag"
    else:
        cls = "rag"  # Default safety

    return {"classification": cls, "attempts": 0}


def retrieval_node(state: AgentState):
    """Fetches relevant docs."""
    print("--- Retrieving Docs ---")
    results = retriever_tool.retrieve(state['question'])
    return {"docs": results}


def planner_node(state: AgentState):
    """Extracts constraints (dates/formulas) from docs."""
    print("--- Planning (Extracting Constraints) ---")
    # دمج النصوص المسترجعة
    context_str = "\n".join([f"[{d['id']}] {d['content']}" for d in state.get('docs', [])])

    pred = planner(context=context_str, question=state['question'])
    return {"constraints": pred.constraints}


def sql_gen_node(state: AgentState):
    """Generates SQL."""
    print(f"--- Generating SQL (Attempt {state.get('attempts', 0) + 1}) ---")
    schema = sqlite_tool.get_schema()

    question_ctx = state['question']
    if state.get('sql_error'):
        question_ctx += f"\nPREVIOUS ERROR: {state['sql_error']}. Fix the SQL."

    constraints = state.get('constraints', "None")

    # --- تصحيح الخطأ هنا: غيرنا db_schema لـ schema ---
    pred = sql_gen(schema=schema, constraints=constraints, question=question_ctx)
    # --------------------------------------------------

    clean_sql = pred.sql_query.replace("```sql", "").replace("```", "").strip()
    return {"sql_query": clean_sql, "schema": schema}


def executor_node(state: AgentState):
    """Runs the SQL."""
    print("--- Executing SQL ---")
    query = state.get('sql_query', "")
    if not query:
        return {"sql_error": "No query generated", "attempts": state['attempts'] + 1}

    res = sqlite_tool.run_query(query)

    if isinstance(res, str) and "Error" in res:
        return {"sql_error": res, "attempts": state['attempts'] + 1}
    else:
        return {"sql_result": res, "sql_error": None}


def synthesizer_node(state: AgentState):
    """Final answer generation."""
    print("--- Synthesizing Final Answer ---")

    docs_ctx = "\n".join([f"[{d['id']}] {d['content']}" for d in state.get('docs', [])])
    sql_ctx = str(state.get('sql_result', "No SQL needed for this question."))

    # إضافة hint لو مش موجودة
    hint = state.get('format_hint', "Answer truthfully.")

    pred = synthesizer(
        question=state['question'],
        sql_result=sql_ctx,
        rag_context=docs_ctx,
        format_hint=hint
    )

    try:
        raw = pred.json_output
        start = raw.find('{')
        end = raw.rfind('}') + 1
        json_str = raw[start:end] if start != -1 else raw
        final_dict = json.loads(json_str)
    except:
        final_dict = {
            "id": "error",
            "final_answer": str(pred.json_output),
            "explanation": "JSON parsing failed",
        }

    return {"final_output": final_dict}


# ==========================================
# 3. Build the Graph
# ==========================================
workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("router", router_node)
workflow.add_node("retriever", retrieval_node)
workflow.add_node("planner", planner_node)
workflow.add_node("sql_gen", sql_gen_node)
workflow.add_node("executor", executor_node)
workflow.add_node("synthesizer", synthesizer_node)

# Set Entry
workflow.set_entry_point("router")


# --- تصحيح الـ Conditional Edges ---

# 1. Router Logic
def route_decision(state):
    c = state['classification']
    if c == 'rag':
        return "retriever"
    if c == 'hybrid':
        return "retriever"
    return "sql_gen"  # pure sql


workflow.add_conditional_edges(
    "router",
    route_decision,
    {"retriever": "retriever", "sql_gen": "sql_gen"}
)


# 2. Post-Retrieval Logic (تصحيح مهم جداً)
# لو السؤال RAG بس، منروحش للـ SQL، نروح للـ Synthesizer علطول
def post_retrieval_route(state):
    if state['classification'] == 'rag':
        return "synthesizer"
    return "planner"  # Hybrid goes to planner


workflow.add_conditional_edges(
    "retriever",
    post_retrieval_route,
    {"synthesizer": "synthesizer", "planner": "planner"}
)

# 3. Normal Flow
workflow.add_edge("planner", "sql_gen")
workflow.add_edge("sql_gen", "executor")


# 4. Executor Loop
def check_execution(state):
    if state.get('sql_error') and state['attempts'] < 2:
        return "retry"
    return "success"


workflow.add_conditional_edges(
    "executor",
    check_execution,
    {"retry": "sql_gen", "success": "synthesizer"}
)

workflow.add_edge("synthesizer", END)

# Compile
app = workflow.compile()