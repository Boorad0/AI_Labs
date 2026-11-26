"""Метрики поиска на уровне документов (doc_id). При нескольких фрагментах одного документа учитывается первое появление."""


def unique_docs(chunks):
    return list(dict.fromkeys(c["doc_id"] for c in chunks))


def doc_metrics(chunks, gold_ids):
    ids = unique_docs(chunks)
    gold = set(gold_ids)
    found = gold.intersection(ids)
    first = next((i for i, d in enumerate(ids, 1) if d in gold), None)
    return {"hit": int(bool(found)), "recall": len(found) / len(gold), "rr": 1 / first if first else 0.0,
            "context_chars": sum(len(c["text"]) for c in chunks), "unique_docs": len(ids)}
