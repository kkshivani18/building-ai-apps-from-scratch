from rag_exercise_utils import QUESTIONS, make_chunks, relevant_source_found


def main():
    chunks = make_chunks()
    for method in ("binary", "tfidf"):
        hits = sum(
            relevant_source_found(query, expected, chunks, method=method)
            for query, expected in QUESTIONS
        )
        print(f"{method:>6} relevant source in top-3: {hits}/{len(QUESTIONS)}")


if __name__ == "__main__":
    main()
