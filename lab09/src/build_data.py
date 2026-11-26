"""Собирает data/corpus.jsonl из исходных файлов ЛР 7 и ЛР 8 (лежат в data/source).
40 коротких фрагментов ЛР 8 объединяются в 8 документов по категориям, к ним добавляются 4 длинных документа ЛР 7.
Запуск: python src/build_data.py"""
from common import ROOT, read_jsonl, write_jsonl

DOC_IDS = {"учётные записи": "doc_accounts", "пароли и MFA": "doc_passwords", "резервное копирование": "doc_backup",
           "обновления и уязвимости": "doc_updates", "реагирование на инциденты": "doc_incidents",
           "фишинг и почта": "doc_phishing", "сеть": "doc_network", "физический доступ и устройства": "doc_physical"}
# доступ документа ЛР 7 назначен для демонстрации разграничения прав: регламент реагирования закрыт, как и в ЛР 8
LONG_ACCESS = {"L1": "all", "L2": "all", "L3": "security", "L4": "all"}


def main():
    docs = []
    for category, doc_id in DOC_IDS.items():
        parts = [d for d in read_jsonl("data/source/lr8_corpus.jsonl") if d["category"] == category]
        access = {d["access"] for d in parts}
        assert len(access) == 1, f"в категории {category} смешаны права доступа"
        docs.append({"doc_id": doc_id, "title": category[0].upper() + category[1:], "access": access.pop(),
                     "text": " ".join(d["text"] for d in parts)})
    for d in read_jsonl("data/source/lr7_long_docs.jsonl"):
        docs.append({"doc_id": d["id"], "title": d["title"], "access": LONG_ACCESS[d["id"]], "text": d["text"]})
    write_jsonl("data/corpus.jsonl", docs)
    print(f"документов: {len(docs)}; длины, символов: {[len(d['text']) for d in docs]}")


if __name__ == "__main__":
    main()
