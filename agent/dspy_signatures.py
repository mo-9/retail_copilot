import dspy



def setup_dspy():
    # تأكد أن الاسم يطابق الموديل الذي لديك
    lm = dspy.LM(model="ollama/llama3.2:1b", api_base="http://localhost:11434",api_key="",
        temperature=0.3,
        timeout=300,
        num_predict=2000,
        num_ctx=8192,)
    dspy.configure(lm=lm)
    print(f"✅ Connected to Ollama with 8k Context Window.")
    return lm


class Router(dspy.Signature):
    """
    You are a classification tool. You MUST output a JSON object with two keys: 'reasoning' and 'classification'.

    The 'classification' value MUST be exactly one of these three strings:
    - 'sql': Use this for questions about numbers, sales, quantities, revenue, or specific database records.
    - 'rag': Use this for questions about text policies, return rules, definitions, or documents.
    - 'hybrid': Use this ONLY if the question requires looking up a definition first (like 'Summer 1997 dates') AND THEN calculating numbers.

    IMPORTANT: Do NOT repeat the question. Just output the JSON.
    """
    question = dspy.InputField()

    reasoning = dspy.OutputField(desc="Why you chose this category. Keep it short.")
    classification = dspy.OutputField(desc="MUST be one of: 'sql', 'rag', 'hybrid'")


# 2. تحسين كلاس استخراج القيود (عشان السؤال 2)
class ExtractSearchConstraints(dspy.Signature):
    """
    Extract search terms for a database query.
    If the user asks about a specific time (e.g., 'Summer 1997'), look for definitions in the context.
    Return a JSON object with 'constraints'.
    """
    question = dspy.InputField()
    context = dspy.InputField(desc="Text that might define terms like 'Summer 1997'.")

    reasoning = dspy.OutputField(desc="Brief logic.")
    constraints = dspy.OutputField(
        desc="Dictionary of filters (e.g. {'date_range': '...', 'product': '...'}). Return {} if empty.")


# 3. تحسين كلاس توليد الـ SQL (عشان السؤال 4 و 6)
class GenerateSQL(dspy.Signature):
    """
    Write a SQL query for SQLite.
    Output a JSON object with 'reasoning' and 'sql_query'.

    Rules:
    - Use only the provided schema.
    - The 'sql_query' must be a valid SQLite string starting with SELECT.
    - Do not include markdown formatting like ```sql.
    """
    question = dspy.InputField()
    schema = dspy.InputField(desc="The table schema.")

    reasoning = dspy.OutputField(desc="Step-by-step logic for the query.")
    sql_query = dspy.OutputField(desc="The raw SQL string. Example: SELECT * FROM Orders...")


# ... (باقي الكلاسات زي Synthesizer سيبها زي ما هي)


class SynthesizeAnswer(dspy.Signature):
    """
    Generate a JSON response.
    - final_answer: The answer matching the format_hint.
    - citations: List of tables/docs used.
    """
    question = dspy.InputField()
    sql_result = dspy.InputField()
    rag_context = dspy.InputField()
    format_hint = dspy.InputField()
    json_output = dspy.OutputField(desc="JSON with keys: final_answer, citations, explanation")


class ExtractConstraints(dspy.Signature):
    """
    Analyze the user question and extract structured constraints for a database query.
    If the user mentions specific time periods (e.g., 'Summer 1997'), use the context to find exact dates.
    """
    question = dspy.InputField()
    context = dspy.InputField(desc="Relevant text chunks that might contain definitions.")

    reasoning = dspy.OutputField(desc="Explain how you determined the constraints.")
    constraints = dspy.OutputField(
        desc="A dictionary of filters (e.g. {'date_range': '...', 'category': '...'}). Return {} if none found.")


router = dspy.Predict(Router)
planner = dspy.ChainOfThought(ExtractConstraints)
sql_gen = dspy.ChainOfThought(GenerateSQL)
synthesizer = dspy.Predict(SynthesizeAnswer)