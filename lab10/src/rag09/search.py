"""Поиск по фрагментам: плотный (эмбеддинги), лексический (TF-IDF по символьным n-граммам), гибридный (RRF)
и простое переранжирование второго этапа. Реализовано на чистом Python, без numpy: корпус маленький."""
import math
import time
from collections import Counter

from common import embed, words
from prepare_chunks import build_chunks

ROLE_ACCESS = {"security": {"all", "security"}, "staff": {"all"}}
RRF_C = 60
STOP = {"как", "что", "какой", "какая", "какие", "каком", "когда", "сколько", "для", "при", "или", "чем", "его", "она",
        "они", "это", "нужно", "можно", "ли", "на", "по", "из", "от", "до", "не", "за", "над", "под", "про", "из-за"}


def _grams(text):
    t = " ".join(text.lower().split())
    return Counter(t[i:i + n] for n in (3, 4, 5) for i in range(len(t) - n + 1))


def _norm(vec):
    n = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    return {k: v / n for k, v in vec.items()}


class Index:
    def __init__(self, docs, size, overlap):
        self.chunks = build_chunks(docs, size, overlap)
        texts = [c["text"] for c in self.chunks]
        self.vectors = embed(texts)
        grams = [_grams(t) for t in texts]
        df = Counter(g for gr in grams for g in gr)
        n = len(texts)
        self.idf = {g: math.log((1 + n) / (1 + d)) + 1 for g, d in df.items()}
        self.lexical = [_norm({g: c * self.idf[g] for g, c in gr.items()}) for gr in grams]

    def dense_scores(self, question):
        q = embed([question])[0]
        return [sum(a * b for a, b in zip(v, q)) for v in self.vectors]

    def lexical_scores(self, question):
        q = _norm({g: c * self.idf[g] for g, c in _grams(question).items() if g in self.idf})
        return [sum(w * vec.get(g, 0.0) for g, w in q.items()) for vec in self.lexical]


def _order(scores, allowed):
    """Индексы разрешённых фрагментов по убыванию оценки; при равенстве первым идёт меньший индекс."""
    return sorted(allowed, key=lambda i: (-scores[i], i))


def rrf(dense_order, lexical_order, c=RRF_C):
    """Reciprocal Rank Fusion: Score(d) = 1/(c + rank_dense) + 1/(c + rank_lexical). Ранговая, а не вероятностная оценка."""
    score = {}
    for order in (dense_order, lexical_order):
        for rank, i in enumerate(order, start=1):
            score[i] = score.get(i, 0.0) + 1.0 / (c + rank)
    return sorted(score, key=lambda i: (-score[i], i))


def _stems(text):
    return {w[:5] for w in words(text) if len(w) > 2 and w not in STOP}


def rerank(question, index, candidates, dense, top_k):
    """Простое второе ранжирование: 0,5 * нормированное плотное сходство + 0,5 * доля основ слов вопроса (первые 5 букв),
    найденных во фрагменте. Веса заданы заранее и не подбирались по контрольному набору."""
    q = _stems(question)
    lo, hi = min(dense[i] for i in candidates), max(dense[i] for i in candidates)
    scored = []
    for i in candidates:
        d = (dense[i] - lo) / (hi - lo) if hi > lo else 1.0
        overlap = len(q & _stems(index.chunks[i]["text"])) / len(q) if q else 0.0
        scored.append((0.5 * d + 0.5 * overlap, i))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [i for _, i in scored[:top_k]]


def retrieve(index, question, k=4, mode="dense", role="security", candidate_n=12):
    """Возвращает словарь: chunks (top-k), candidates (при rerank: первые candidate_n до переранжирования), время в мс.
    Права доступа применяются ДО ранжирования: недоступные роли фрагменты не участвуют в поиске."""
    allowed = [i for i, c in enumerate(index.chunks) if c["access"] in ROLE_ACCESS[role]]
    t0 = time.perf_counter()
    dense = index.dense_scores(question)
    dense_order = _order(dense, allowed)
    cand = None
    rerank_ms = 0.0
    if mode == "dense":
        order = dense_order[:k]
    elif mode == "hybrid":
        order = rrf(dense_order, _order(index.lexical_scores(question), allowed))[:k]
    elif mode == "dense+rerank":
        cand = dense_order[:candidate_n]
        t1 = time.perf_counter()
        order = rerank(question, index, cand, dense, k)
        rerank_ms = (time.perf_counter() - t1) * 1000
    else:
        raise ValueError(f"неизвестный режим поиска: {mode}")
    search_ms = (time.perf_counter() - t0) * 1000 - rerank_ms
    pack = lambda ids: [dict(index.chunks[i], score=round(dense[i], 4)) for i in ids]
    return {"chunks": pack(order), "candidates": pack(cand) if cand is not None else None,
            "search_ms": round(search_ms, 2), "rerank_ms": round(rerank_ms, 2)}
