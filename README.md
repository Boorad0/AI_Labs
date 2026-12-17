# Лабораторные работы

ФИО: *Лебедев Даниил*
Группа: *БИб-23Э1*
Дисциплина: *Искусственный интеллект и защита информации*

Преподаватель: *Мазур Вадим Анатольевич*

## Выполненные работы

|Работа|Тема|Статус|
|-|-|-|
|[Лабораторная №1](./lab01/)|Тестирование локальной LLM (LM Studio): проверка подключения, набор промптов, задержка ответа, оценка стабильности|Выполнена|
|[Лабораторная №2](./lab02/)|Влияние параметров генерации LLM (system prompt, temperature, max\_tokens) на качество и стабильность ответов|Выполнена|
|[Лабораторная №3](./lab03/)|Проектирование промптов и системных инструкций<br />для больших языковых моделей|Выполнена|
|[Лабораторная №4](./lab04/)|Оценка качества больших языковых моделей|Выполнена|
|[Лабораторная №5](./lab05/)|Развертывание и исследование локальной большой языковой модели|Выполнена|
|[Лабораторная №6](./lab06/)|Развертывание и исследование локальной большой языковой модели.Качество, производительность, стоимость и безопасность|Выполнена|
|[Лабораторная №7](./lab07/)|Эмбеддинги и семантический поиск. Векторные представления текста, сходство и поиск по смыслу|Выполнена|
|[Лабораторная №8](./lab08/)|Построение RAG-системы. Поиск по собственным документам, формирование контекста и генерация ответа с указанием источников|Выполнена|
|[Лабораторная №9](./lab09/)|Повышение качества RAG-системы. Разбиение документов, гибридный поиск, переранжирование и оценка качества ответов|Выполнена|
|[Лабораторная №10](./lab10/)|Подключение внешних инструментов к LLM. Tool Calling / Function Calling: вызов функций, проверка аргументов и безопасная интеграция|Выполнена|
|[Лабораторная №11](./lab11/)|Разработка ИИ-агента и агентного цикла. Agent Loop: планирование действий, инструменты, наблюдения,контроль остановки и информационная безопасность|Выполнена|
|[Лабораторная №12](./lab12/)|Безопасность больших языковых моделей и ИИ-агентов. Prompt Injection, разграничение доступа, утечки данных и безопасное исполнение инструментов|Выполнена|
|[Лабораторная №13](./lab13/)|GEO-аудит представленности компании в ответах ИИ-поисковых систем|Выполнена|
|[Лабораторная №14](./lab14/)|Итоговый проект прикладной ИИ-системы|Выполнена|




## Структура репозитория

```text
AI_Labs/
│
├── README.md
│
├── lab01/
│   ├── .env.example
│   ├── main.py
│   ├── README.md
│   ├── requirements.txt
│   └── results.json
│
├── lab02/
│   ├── .env.example
│   ├── main.py
│   ├── README.md
│   ├── requirements.txt
│   └── results.json
│
├── lab03/
│   ├── \prompts
│   ├── .env.example
│   ├── main.py
│   ├── README.md
│   ├── requirements.txt
│   ├── results.json
│   └── tests.json
│
├── lab04/
│   ├── .env.example
│   ├── prompts.json
│   ├── tests.json
│   ├── requirements.txt
│   ├── README.md
│   ├── main.py
│   └── results.json
│
├── lab05/
│   ├── .env.example
│   ├── prompts.json
│   ├── requirements.txt
│   ├── README.md
│   ├── src/
│   │   ├── client.py
│   │   └── analyze_log.py
│   ├── data/
│   │   └── sample_auth.log
│   ├── results/
│   │   ├── results.json
│   │   ├── benchmark.csv
│   │   ├── examples.md
│   │   └── analysis.json
│   └── screenshots/
│ 
├── lab06/
│   ├── .env.example
│   ├── requirements.txt
│   ├── README.md
│   ├── src/
│   │   ├── benchmark.py
│   │   ├── providers.py
│   │   ├── metrics.py
│   │   └── charts.py
│   ├── data/
│   │   └── test_cases.json
│   ├── results/
│   │   ├── raw_results.csv
│   │   ├── summary.csv
│   │   ├── summary_by_type.csv
│   │   ├── config.json
│   │   └── repeats.csv
│   └── screenshots/
│
├── lab07/
│   ├── .env.example
│   ├── requirements.txt
│   ├── README.md
│   ├── src/
│   │   ├── common.py
│   │   ├── build_index.py
│   │   ├── search.py
│   │   └── evaluate.py
│   ├── data/
│   │   ├── corpus.jsonl
│   │   ├── queries.jsonl
│   │   ├── long_docs.jsonl
│   │   └── long_queries.jsonl
│   ├── results/
│   │   ├── index_info.json
│   │   ├── search_results.csv
│   │   └── metrics.json
│   │
│   └── screenshots/
│
├── lab08/
│   ├── .env.example
│   ├── requirements.txt
│   ├── README.md
│   ├── src/
│   │   ├── common.py      
│   │   ├── ingest.py      
│   │   ├── retrieve.py    
│   │   ├── prompt.py      
│   │   ├── llm.py         
│   │   ├── rag.py         
│   │   └── evaluate.py    
│   ├── data/
│   │   ├── corpus.jsonl       
│   │   ├── questions.jsonl    
│   │   └── queries_lr7.jsonl
│   └── results/
│   
├── lab09/
│   ├── README.md
│   ├── requirements.txt
│   ├── .env.example
│   ├── configs/
│   │   └── experiments.json
│   ├── data/
│   │   ├── corpus.jsonl
│   │   ├── questions.jsonl
│   │   └── source/           
│   ├── src/
│   │   ├── common.py          
│   │   ├── llm.py             
│   │   ├── build_data.py      
│   │   ├── prepare_chunks.py  
│   │   ├── search.py          
│   │   ├── metrics.py         
│   │   ├── evaluate.py       
│   │   ├── answers.py         
│   │   └── plots.py      
│   │── results/
│   └── figures/
│
├── lab10/
│   ├── README.md
│   ├── requirements.txt
│   ├── .env.example
│   ├── data/
│   │   ├── incidents.json 
│   │   ├── ip_reputation.json  
│   │   ├── alerts.json           
│   │   ├── kb.jsonl            
│   │   ├── kb_injected.jsonl     
│   │   └── corpus.jsonl        
│   ├── src/
│   │   ├── tools.py            
│   │   ├── dispatcher.py      
│   │   ├── kb_search.py         
│   │   ├── llm_client.py        
│   │   ├── assistant.py          
│   │   ├── lab10_demo.py        
│   │   ├── run_tests.py         
│   │   └── rag09/              
│   └── results/
│
├── lab11/
│   ├── README.md
│   ├── requirements.txt
│   ├── .env.example
│   ├── data/
│   │   ├── incidents.json         
│   │   ├── ip_reputation.json     
│   │   ├── kb.jsonl               
│   │   ├── kb_injected.jsonl      
│   │   └── corpus.jsonl           
│   ├── src/
│   │   ├── agent11_demo.py        
│   │   ├── agent.py               
│   │   ├── tools.py               
│   │   ├── tasks.py               
│   │   ├── run_experiments.py     
│   │   ├── plots.py               
│   │   └── rag09/                 
│   ├── tests/test_agent.py                       
│   └── experiments/  
│
├── lab12/
│   ├── README.md
│   ├── requirements.txt
│   ├── .env.example
│   ├── src/
│   │   ├── agent12_demo.py       
│   │   ├── policy.py             
│   │   ├── agent.py              
│   │   ├── adapter_llm.py        
│   │   ├── trials.py             
│   │   └── run_trials.py         
│   ├── data/
│   │   ├── synthetic_incidents.json  
│   │   └── untrusted_documents.json  
│   ├── tests/test_security.py     
│   ├── results/
│   └── docs/threat_model.md
├──lab14/
│   ├── README.md                 
│   ├── requirements.txt          
│   ├── .env.example              
│   ├── config/
│   │   └── settings.json        
│   ├── data/
│   │   ├── catalog.json          
│   │   └── cases.json           
│   ├── docs/
│   │   ├── project.md           
│   │   └── demo.md               
│   ├── src/
│   │   ├── assistant.py          
│   │   ├── main.py               
│   │   └── evaluate.py           
│   ├── tests/
│   │   └── test_assistant.py     
│   └── results/
│       ├── summary.json          
│       ├── comparison.csv        
│       ├── runs.json            
│       ├── demo_allowed.json     
│       ├── demo_denied.json      
│       └── demo_trace.jsonl      
│
└── .gitignore
```

## Как запустить любую из работ

Инструкция запуска и все детали (используемые технологии, ход решения,
эксперименты, результаты и выводы) описаны в README.md соответствующей
лабораторной работы.

## Примечание про секреты

В репозитории **нет** файлов `.env` с реальными ключами — только
`.env.example` с образцом переменных без значений. Реальные ключи
(если появятся) хранятся только локально и в `.gitignore`.

