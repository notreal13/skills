from runner import run_answer


def call_api(prompt, options, context):
    return {"output": run_answer({"prompt": prompt})}
