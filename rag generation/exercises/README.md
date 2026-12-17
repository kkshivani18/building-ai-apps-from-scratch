# RAG Exercises

Run these commands from the repository root in PowerShell with the course
virtual environment:

```powershell
.\ai-course\Scripts\python.exe "rag generation\exercises\01_bow_vs_tfidf.py"
.\ai-course\Scripts\python.exe "rag generation\exercises\02_chunk_size_experiment.py"
.\ai-course\Scripts\python.exe "rag generation\exercises\03_source_attribution.py"
.\ai-course\Scripts\python.exe "rag generation\exercises\04_retrieval_recall.py"
.\ai-course\Scripts\python.exe "rag generation\exercises\05_conversation_aware_rag.py"
```

All exercises use a small deterministic corpus and need no API key or external
packages beyond the course environment.

1. **Bag of words vs TF-IDF:** compare how often each representation retrieves
   the labeled source in the top three. Consider why rare terms affect ranking.
2. **Chunk size:** compare source hit counts at 50, 100, 200, and 500 words.
   The short sample corpus may not distinguish chunk sizes; test with longer
   documents before drawing conclusions.
3. **Source attribution:** inspect the prompt for source and chunk identifiers.
4. **Retrieval recall:** check the five expected evidence phrases and the
   overall recall@3. A hit means at least one of the top three retrieved chunks
   contains the labeled phrase.
5. **Conversation-aware retrieval:** compare the standalone follow-up with the
   resolved query. The retrieved context should include the enterprise refund
   policy and its 60-day window.

The corpus is intentionally small. Treat these runs as demonstrations, not
production-quality evaluations.
