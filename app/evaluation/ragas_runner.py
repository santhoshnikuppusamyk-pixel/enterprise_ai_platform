from typing import Any

def evaluate_rag(

    records: list[dict[str, Any]],

) -> dict[str, Any]:

    """

    Run RAGAS evaluation.

    Each record must contain:

    question, answer, contexts, ground_truth.

    """

    if not records:

        raise ValueError("Evaluation records cannot be empty")

    required = {"question", "answer", "contexts", "ground_truth"}

    for index, record in enumerate(records):

        missing = required - record.keys()

        if missing:

            raise ValueError(

                f"Record {index} is missing fields: {sorted(missing)}"

            )

    try:

        from datasets import Dataset

        from ragas import evaluate

        from ragas.metrics import (

            answer_relevancy,

            context_precision,

            context_recall,

            faithfulness,

        )

    except ImportError as exc:

        raise RuntimeError(

            "Install the optional evaluation dependencies: "

            "pip install ragas datasets"

        ) from exc

    dataset = Dataset.from_list(

        [

            {

                "question": item["question"],

                "answer": item["answer"],

                "contexts": item["contexts"],

                "ground_truth": item["ground_truth"],

            }

            for item in records

        ]

    )

    result = evaluate(

        dataset,

        metrics=[

            faithfulness,

            answer_relevancy,

            context_precision,

            context_recall,

        ],

    )

    return result.to_pandas().to_dict(orient="records")