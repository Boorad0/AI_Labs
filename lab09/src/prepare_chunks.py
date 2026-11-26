"""Разбиение документов на фрагменты: размер и перекрытие задаются в СИМВОЛАХ.
Запуск для просмотра числа фрагментов: python src/prepare_chunks.py 600 100"""
import sys

from common import read_jsonl


def chunks_for(doc, size=600, overlap=100):
    """Режет документ на окна не более size символов; граница сдвигается к последнему пробелу во второй половине окна,
    чтобы не рвать слова. Соседние фрагменты перекрываются на overlap символов."""
    if not 0 <= overlap < size:
        raise ValueError("Требуется 0 <= overlap < size")
    text = " ".join(doc["text"].split())
    pos, result = 0, []
    while pos < len(text):
        end = min(pos + size, len(text))
        if end < len(text):
            cut = text.rfind(" ", pos + size // 2, end)
            if cut > pos:
                end = cut
        fragment = text[pos:end].strip()
        if fragment:
            result.append({"doc_id": doc["doc_id"], "chunk_id": f'{doc["doc_id"]}:{len(result)}',
                           "text": fragment, "access": doc.get("access", "all")})
        if end >= len(text):
            break
        pos = max(pos + 1, end - overlap)
    return result


def build_chunks(docs, size, overlap):
    return [c for d in docs for c in chunks_for(d, size, overlap)]


if __name__ == "__main__":
    size, overlap = int(sys.argv[1]), int(sys.argv[2])
    chunks = build_chunks(read_jsonl("data/corpus.jsonl"), size, overlap)
    print(f"размер {size}, перекрытие {overlap}: {len(chunks)} фрагментов")
