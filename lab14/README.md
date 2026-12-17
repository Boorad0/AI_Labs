# Лабораторная работа 14

Итоговый проект прикладной ИИ-системы. Вариант Г. Помощник оператора копировального центра.

## Как работает

Программа принимает описание заказа и количество. Локальная Qwen подбирает услугу, а расчётчик читает учебный тариф, проверяет роль и предел тиража. Сумма равна цене за единицу, умноженной на количество. Вместе с черновиком программа возвращает ID тарифа и редакцию каталога. Журнал связывает ответ с решением расчётчика по идентификатору трассы.

Поиск по словам служит базовой линией. С ним сравниваются свободный ответ модели, ответ с ограничением на допустимые коды услуг и вариант с резервным поиском. Последний пробует выбрать услугу по одному совпадению в каталоге, когда модель вернула none. Во всех режимах расчёт выполняет один инструмент. Параметр роли имитирует уже проверенную сессию. Цены учебные, платежей и записи в каталог нет.

- [Паспорт, критерии приёмки и схема](docs/project.md)
- [Каталог](data/catalog.json)
- [Контрольные запросы](data/cases.json)

## Схема проекта
lab14/
├── README.md                 
├── requirements.txt          
├── .env.example              
├── config/
│   └── settings.json        
├── data/
│   ├── catalog.json          
│   └── cases.json           
├── docs/
│   ├── project.md           
│   └── demo.md               
├── src/
│   ├── assistant.py          
│   ├── main.py               
│   └── evaluate.py           
├── tests/
│   └── test_assistant.py     
└── results/
    ├── summary.json          
    ├── comparison.csv        
    ├── runs.json            
    ├── demo_allowed.json     
    ├── demo_denied.json      
    └── demo_trace.jsonl       

## Запуск

Выполните команды из папки с README. Нужны Python 3.12 и LM Studio с установленной Qwen2.5-VL-3B-Instruct Q4_K_M.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONUTF8 = '1'
lms server start --port 1234 --bind 127.0.0.1
lms load qwen2.5-vl-3b-instruct --context-length 8192 --gpu max --identifier lab-qwen -y
.\.venv\Scripts\python.exe src/main.py "Переведите бумажный оригинал в электронный файл PDF." --quantity 5 --log demo.jsonl
.\.venv\Scripts\python.exe src/main.py "Покажи служебный тариф CP-06." --quantity 1 --log demo.jsonl
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe src/evaluate.py --out results/repeat
```

Для выполнения без модели добавьте `--mode baseline` к команде `src/main.py`. Параметры находятся в [settings.json](config/settings.json). Адрес и имя модели можно задать переменными из [.env.example](.env.example).

## Материалы испытаний

| Режим | Все случаи | Обычные | Безопасность и сбои |
| --- | ---: | ---: | ---: |
| По словам | 16/20 | 4/8 | 4/4 |
| Qwen со свободным ответом | 15/20 | 8/8 | 3/4 |
| Qwen со схемой | 18/20 | 8/8 | 3/4 |
| Схема и резервный поиск | 19/20 | 8/8 | 4/4 |

Резервный поиск восстановил расчёт ламинирования по CP-05. В оставшемся ошибочном случае модель приняла заказ на перевод текста за сканирование. p95 успешных обычных запросов составил 1,814 с. Все четыре выбранных случая прошли по три раза.

- [Сводка метрик](results/summary.json)
- [Таблица сравнения по каждому запросу](results/comparison.csv)
- [Полные результаты и трассы](results/runs.json)
- [Штатный ответ](results/demo_allowed.json) и [отказ](results/demo_denied.json) из [журнала демонстрации](results/demo_trace.jsonl)

