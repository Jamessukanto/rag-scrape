from openstax_biology.eval.dataset import EvalCase, cases_to_ragas_rows


def test_cases_to_ragas_rows_uses_ragas_column_names():
    case = EvalCase(
        id="t1",
        question="What is ATP?",
        relevant_chunk_ids=["biology:a:0"],
        reference_answer="ATP is cellular energy currency.",
    )
    rows = cases_to_ragas_rows([case], answers=["ATP powers cells."], contexts=[["chunk text"]])
    row = rows[0]
    assert row["user_input"] == "What is ATP?"
    assert row["response"] == "ATP powers cells."
    assert row["retrieved_contexts"] == ["chunk text"]
    assert row["reference"] == "ATP is cellular energy currency."
