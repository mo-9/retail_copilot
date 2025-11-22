# 🛒 Retail Copilot (Hybrid RAG + SQL Agent)

A powerful, local-first AI agent designed to answer complex business questions by combining **Structured Data Querying (SQL)** and **Unstructured Knowledge Retrieval (RAG)**. Built using **Python**, **LangGraph**, **DSPy**, and **Ollama (Llama 3)**.

## 🚀 Features

- **Hybrid Reasoning:** Intelligently decides whether to query the database, search policy documents, or do both.
- **Text-to-SQL:** Converts natural language questions into valid SQLite queries using a provided schema.
- **RAG (Retrieval-Augmented Generation):** Retrieves answers from policy documents for questions about returns, KPIs, and definitions.
- **Self-Correction:** If the generated SQL fails, the agent analyzes the error and attempts to fix the query automatically.
- **Local LLM Support:** Fully optimized to run locally using Ollama (Llama 3.1) for privacy and zero cost.

## 🛠️ Architecture

The agent follows a **Graph-based workflow** using LangGraph:

```mermaid
graph TD
    Start([User Question]) --> Router{Router}
    
    %% SQL Path
    Router -- "SQL" --> SQL_Gen[Generate SQL]
    
    %% RAG Path
    Router -- "RAG" --> Retriever[Retrieve Docs]
    Retriever --> Synthesizer[Final Answer]
    
    %% Hybrid Path
    Router -- "Hybrid" --> Retriever
    Retriever --> Planner[Extract Constraints]
    Planner --> SQL_Gen
    
    %% Execution Loop
    SQL_Gen --> Executor[Execute SQL]
    Executor -- "Error (Retry)" --> SQL_Gen
    Executor -- "Success" --> Synthesizer
    
    Synthesizer --> End([Output])








Prerequisites
Python 3.10+

Ollama: Download Here

Llama 3 Model:

Bash

ollama pull llama3.2:1b
⚙️ Installation
Clone the repository:

Bash

git clone [https://github.com/mo-9/retail_copilot.git](https://github.com/mo-9/retail_copilot.git)
cd retail_copilot
Create a Virtual Environment:

Bash

# Windows
python -m venv venv
.\venv\Scripts\activate

# Mac/Linux
python3 -m venv venv
source venv/bin/activate
Install Dependencies:

Bash

pip install -r requirements.txt
Environment Setup: Create a .env file in the root directory (optional for Ollama):

مقتطف الرمز

# Only required if using OpenAI models
OPENAI_API_KEY=your_key_here
🏃‍♂️ Usage
Start Ollama Server:

Bash

ollama serve
Run the Agent:

Bash

python run_agent_hybrid.py --batch sample_questions_hybrid_eval.jsonl --out outputs_hybrid.jsonl
📂 Project Structure
Plaintext

retail_copilot/
├── agent/
│   ├── __init__.py
│   ├── graph_hybrid.py       # Main LangGraph workflow
│   ├── dspy_signatures.py    # DSPy Prompts & LLM Config
│   ├── rag/
│   │   └── retrieval.py      # RAG Retrieval Logic
│   └── tools/
│       └── sqlite_tool.py    # Database Tool
├── data/
│   └── northwind.db          # SQLite Database
├── run_agent_hybrid.py       # Entry point
├── sample_questions.jsonl    # Test Data
└── requirements.txt
🔧 Troubleshooting
Issue: Empty JSON Responses {}

Cause: Local LLM context window is too small or timeout is too short.

Fix: In agent/dspy_signatures.py, increase timeout to 600 and num_ctx to 8192.

Issue: Schema Warning

Cause: DSPy signature expects schema field.

Fix: Ensure sql_gen is called with schema=schema in agent/graph_hybrid.py.

🤝 Contributing
Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.