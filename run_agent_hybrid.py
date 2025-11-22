import json
import click
import asyncio
from agent.graph_hybrid import app


@click.command()
@click.option('--batch', help='Path to input JSONL file', required=True)
@click.option('--out', help='Path to output JSONL file', required=True)
def main(batch, out):
    """
    Main entry point to run the Retail Analytics Copilot.
    Reads questions from --batch, processes them via LangGraph, and writes to --out.
    """
    print(f"🚀 Starting Retail Agent...\nInput: {batch}\nOutput: {out}\n")

    # 1. Read all questions
    questions = []
    try:
        with open(batch, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    questions.append(json.loads(line))
    except FileNotFoundError:
        print(f"Error: Input file '{batch}' not found.")
        return

    results = []

    # 2. Process each question
    with open(out, 'w', encoding='utf-8') as f_out:
        for i, q_data in enumerate(questions):
            print(f"\n[{i + 1}/{len(questions)}] Processing: {q_data['id']}")
            print(f"Question: {q_data['question']}")

            # Prepare Input State
            inputs = {
                "question": q_data['question'],
                "format_hint": q_data.get('format_hint', "str"),
                # Initialize empty state values
                "attempts": 0,
                "sql_error": None
            }

            try:
                # Run the Graph!
                # We use .invoke() for synchronous execution
                output_state = app.invoke(inputs)

                final_res = output_state.get("final_output", {})

                # Ensure the ID matches the input ID
                final_res["id"] = q_data["id"]

                # Fallback if fields are missing
                if "final_answer" not in final_res:
                    final_res["final_answer"] = "Error generating answer"

                # 3. Write result immediately (streaming)
                json_line = json.dumps(final_res)
                f_out.write(json_line + "\n")
                f_out.flush()  # Ensure write to disk

                print("✅ Done.")

            except Exception as e:
                print(f"❌ Error processing question: {e}")
                # Write an error record so we don't lose index
                error_res = {
                    "id": q_data["id"],
                    "final_answer": None,
                    "explanation": f"System Error: {str(e)}",
                    "sql": "",
                    "citations": []
                }
                f_out.write(json.dumps(error_res) + "\n")

    print(f"\n✨ All finished! Results saved to {out}")


if __name__ == "__main__":
    main()