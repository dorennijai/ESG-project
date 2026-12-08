import json
import os


def evaluate_ground_truth(predicted, ground_truth):
    """Evaluate explicit fictional/authorized ground-truth records."""
    if not isinstance(predicted, list) or not isinstance(ground_truth, list):
        raise ValueError("Predicted and ground-truth values must be lists.")

    def identity(record):
        return (
            str(record.get("indicator", "")).strip().lower(),
            str(record.get("value", "")).strip(),
            str(record.get("unit", "")).strip().lower(),
            str(record.get("reporting_period", "")).strip().lower(),
        )

    predicted_set = {identity(record) for record in predicted}
    truth_set = {identity(record) for record in ground_truth}
    intersection = predicted_set & truth_set

    extraction_accuracy = (
        len(intersection) / len(truth_set) if truth_set else 0.0
    )
    false_positive_rate = (
        (len(predicted_set - truth_set) / len(predicted_set))
        if predicted_set else 0.0
    )

    return {
        "ground_truth_count": len(truth_set),
        "predicted_count": len(predicted_set),
        "correct_extractions": len(intersection),
        "extraction_accuracy": round(extraction_accuracy, 4),
        "false_positive_rate": round(false_positive_rate, 4),
        "method": "Exact indicator/value/unit/period ground-truth comparison",
    }


def evaluate_questionnaire_ground_truth(auto_answers, ground_truth_answers):
    truth = {
        str(record["question_id"]): record
        for record in ground_truth_answers
        if record.get("question_id")
    }
    predicted = {
        str(record["question_id"]): record
        for record in auto_answers
        if record.get("question_id")
    }
    correct = 0
    for question_id, expected in truth.items():
        actual = predicted.get(question_id)
        if actual and (
            str(actual.get("value", "")).strip()
            == str(expected.get("value", "")).strip()
        ):
            correct += 1

    return {
        "question_count": len(truth),
        "correct_auto_fills": correct,
        "auto_fill_accuracy": round(correct / len(truth), 4) if truth else 0.0,
        "evidence_coverage": round(
            sum(
                1 for record in predicted.values()
                if record.get("filename") and record.get("page")
            ) / len(predicted),
            4,
        ) if predicted else 0.0,
    }


def load_and_evaluate_benchmark(path):
    with open(path, "r", encoding="utf-8") as handle:
        benchmark = json.load(handle)
    extraction = evaluate_ground_truth(
        benchmark.get("predicted_metrics", []),
        benchmark.get("ground_truth_metrics", []),
    )
    questionnaire = evaluate_questionnaire_ground_truth(
        benchmark.get("predicted_answers", []),
        benchmark.get("ground_truth_answers", []),
    )
    return {
        "benchmark": os.path.basename(path),
        "extraction": extraction,
        "questionnaire": questionnaire,
    }
