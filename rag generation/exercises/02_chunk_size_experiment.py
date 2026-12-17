from rag_exercise_utils import QUESTIONS, make_chunks, relevant_source_found


def main():
    print("Chunk size | Relevant sources in top-3")
    for size in (50, 100, 200, 500):
        chunks = make_chunks(chunk_size=size, overlap=min(10, size - 1))
        hits = sum(
            relevant_source_found(query, expected, chunks)
            for query, expected in QUESTIONS
        )
        print(f"{size:>10} | {hits}/{len(QUESTIONS)}")


if __name__ == "__main__":
    main()
