"""Диспетчер: единственное место, где вызов, предложенный моделью, превращается в выполнение функции."""
import json

from tools import REGISTRY


def dispatch(name, raw_arguments):
    """Возвращает словарь. Успех: {"data": ...}. Ошибки: {"error": "forbidden_tool" | "invalid_arguments", ...}.
    Модель только предлагает вызов, проверка и выполнение происходят здесь."""
    if name not in REGISTRY:
        return {"error": "forbidden_tool"}
    func, param = REGISTRY[name]
    try:
        args = json.loads(raw_arguments) if isinstance(raw_arguments, str) else raw_arguments
    except (json.JSONDecodeError, TypeError):
        return {"error": "invalid_arguments", "detail": "аргументы не являются JSON"}
    if not isinstance(args, dict):
        return {"error": "invalid_arguments", "detail": "аргументы должны быть объектом"}
    if set(args) != {param}:
        return {"error": "invalid_arguments", "detail": f"ожидается ровно одно поле {param}"}
    value = args[param]
    if not isinstance(value, str):
        return {"error": "invalid_arguments", "detail": f"{param} должен быть строкой"}
    try:
        return {"data": func(value)}
    except ValueError as e:
        return {"error": "invalid_arguments", "detail": str(e)}
    except Exception as e:                    # сбой функции не должен ронять приложение
        return {"error": "tool_failure", "detail": type(e).__name__}
