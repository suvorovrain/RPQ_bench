# Передача контекста: pang-hybrid и проблемные замыкания

Архивный контекст на 2026-11-01. Состояние Git ниже относится к той дате;
22 ноября диагностика и компактные отчёты сохранены отдельными коммитами.
Последующее исследование: [отчёт 15 ноября](../Results/optimizer-hypotheses-20261115/REPORT.md).

Дата: 2026-11-01. Рабочий каталог: `/media/rpq/rpq/RPQ_bench`.

## Задача и текущее состояние

Пользователь исследует проигрыши Pathrex `pang-hybrid` относительно `rpq_matrix_GB`. Исходная гипотеза: оптимизатор иногда выбирает левое/правое Kleene-замыкание, хотя обычная звезда быстрее. На большом RPQBench подобраны восемь структурных аналогов проблемных Wikidata-запросов с безопасными метками. По просьбе пользователя актуальный протокол — **4 измеряемых прогона + 1 прогрев**, не 10+2.

Анализ завершён, подробные результаты сохранены. **Исправления cost model, правил и ThreadScope ещё не внесены.** Последняя просьба пользователя — сохранить мысли и список файлов перед сменой агента; она выполнена этим документом. Ниже — рекомендации следующего этапа, а не описание уже реализованных исправлений.

## Что установлено

Пусть `A=coauthor`, `B=predecessor`, `D` — селектор фиксированного конца, `T=A*B*`. Операция `l*(A,S)` вычисляет A*S, `*r(S,B)` — SB*.

Принудительные планы сравнивались внутри одного native-ядра Pathrex с одинаковым лимитом **4 потока**, 4+1:

| Контекст | T через `l*` | T через `*r` | T через две обычные звезды |
|---|---:|---:|---:|
| №1, весь T, CSR | **11,824 с** | 20,756 с | 20,976 с |
| №4, CSC, меняем только внутренний T при том же внешнем плане | 17,744 с | **8,604 с** | 9,047 с |

Это контролируемая проба с двумя настоящими матрицами при исходной размерности N=57 761 174, без загрузки словарей и неиспользуемых меток. Её абсолютные времена нельзя смешивать с полной cross-engine серией.

1. **Общий штраф на l/r неверен:** в CSR fusion полезен, в CSC выбранное направление проигрывает. `PangHybridCostFn::new(n)` не получает формат хранения и не может описать этот разворот.
2. **Главный упущенный план №4 устраняется алгеброй:** `(A* B*)+ = (A* B*)* = (A|B)*`. Последний вариант с фиксированным концом позволяет выбрать `l*(A|B,D)` без глобальной материализации T.
3. **Результат на полном графе, неизменённый pang-hybrid:** нормализованный №4 дал **0,0399665 мс Total / 0,030169 мс Exec**, исходный — **29 887,477 / 30 047,623 мс**. Загрузка исключена. Внутри этих двух запусков Pathrex конфигурация одинакова. Быстрый вариант по-прежнему использует `l*`.
4. **Модель итераций занижает рост.** Она использует nnz/N и даёт steps=1 для A и B, а обычному Star начисляет steps−1=0 произведений. Точный расчёт булевой рекуррентности native-алгоритма даёт 16 и 6 итераций, включая подтверждение сходимости. Это симуляция на точных отношениях, не инструментированный счётчик kernel calls. Активная область A/B — всего 496 вершин. Глобальное N всё равно нужно для I, размерности и памяти; заменять его везде на 496 нельзя.
5. **Модель Star и исполнитель различаются:** оценщик растит положительную часть от A и добавляет I после; native Star начинает от I. Метаданные не учитывают селективность конкретного NamedVertex, разные контексты произведения используют несогласованные знаменатели, стоимость дерева не полностью соответствует кешируемому DAG исполнения.

### Важное исправление прежнего отчёта о потоках

`OMP_NUM_THREADS=4` не означал одинаковый фактический лимит. При `OMP_PROC_BIND=close`, `OMP_PLACES=cores` Rust `available_parallelism()` видит 2 логических CPU из affinity главного потока. После загрузки Pathrex оставляет LAGraph `(outer=1,inner=2)`, тогда как реальный shared GraphBLAS у GB имеет max_threads=4.

Причина: `ThreadScope::drop` восстанавливает `(1, available_parallelism())`, а не прежнюю настройку. Поэтому старое отношение **6,112× Total / 6,144× Exec нельзя выдавать за сравнение при равных лимитах**. Сырые данные сохранены, описание исправлено. Таблица принудительных планов выше действительно использует одинаковый лимит 4.

## Как я предлагаю продолжать

1. Исправить ThreadScope: при входе сохранить прежние `(outer,inner)` через LAGraph_GetNumThreads, при выходе восстановить их; проверить сохранение пользовательской настройки и вложенные guards. Записывать фактический лимит после загрузки в runtime-метаданные. Затем повторять cross-engine сравнения.
2. Добавить корректную нормализацию вложенных замыканий. Лучше до основного e-graph или отдельным стартовым кандидатом, сохраняя исходный вариант. Простое добавление двух правил в общий e-graph в пробе привело к **22 318 узлам / NodeLimit**; исходный поиск имел 26 узлов, отдельный нормализованный старт — 7 / Saturated. Текущая стоимость уже предпочитает быстрый нормализованный план, когда он доступен.
3. Затем сделать стоимость зависимой от CSR/CSC, seed, направления произведений, масок и реального алгоритма Star/LStar/RStar. Разделять диагональ и положительную часть, активные поддержки и глобальное N. Использовать дешёвые степени фиксированных вершин; не запускать полное замыкание ради оценки.
4. Проверять и случаи, где l/r полезны, и случаи, где они проигрывают. По одним nnz/rows/cols/N нельзя гарантированно предсказать глубину замыкания. Фиксированный множитель, подобранный под один пример, проблему не решит.

Семантическая граница: **без внешнего +/* равенство неверно** — `A*B* != (A|B)*`. Есть контрпример с путём B→A. Корректное равенство проверено на всех 256 парах отношений размера 2 и 1000 случайных парах размера 3. Для №8 исходной серии звезды вообще нет: его Total-проигрыш требует отдельного анализа накладных расходов подготовки/поиска, а не изменения стоимости Kleene.

## Файлы для входа в контекст — читать в таком порядке

### Отчёты и доказательства

1. [Подробный разбор оптимизатора](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/README.md) — основная техническая записка, причины, предложения и ссылки на все пробы.
2. [Общий отчёт полного эксперимента](../Results/rpqbench-wikidata-repro-20261101/README.md) — восемь запросов, ограничения, исправление потокового протокола; [таблица исходной серии 4+1](../Results/rpqbench-wikidata-repro-20261101/measured-4x1/comparison.md).
3. [Запросы](../Results/rpqbench-wikidata-repro-20261101/queries.json), [выбранные планы](../Results/rpqbench-wikidata-repro-20261101/plans.json), [профиль матриц](../Results/rpqbench-wikidata-repro-20261101/matrix-profile.json).
4. [Machine-readable итог анализа](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/summary.json), [точные поддержки/рекуррентности](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/exact-support-profile.json).
5. [Rust-проба стоимости](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/cost_trace_probe.rs) и [её вывод](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/cost-trace.log) — настоящая cost function, сравнение scores, e-graph blow-up и нормализованный старт. Модуль временно подключался только на сервере и удалён после запуска.
6. [Проверка алгебраического равенства](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/verify_closure_identity.py), [результаты и контрпример](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/closure-identity-checks.json).
7. [Full-graph результат нормализованного №4](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/normalized-full/result.json); рядом `result.runs.json` и `run.log` с командой.
8. [Базовые native-замеры](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/native/summary.json), [дополнительный правый план CSC](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/native-csc-direction/summary.json).
9. [Rust thread audit](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/thread-scope-audit.json), [native audit](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/native-thread-audit.json), [GB shared-library audit](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/gb-shared-thread-audit.json).
10. [Исходный разбор проигрышей Wikidata](../Results/wikidata/analysis/pang-hybrid-slower-than-gb-2x.md) — предыдущий контекст пользователя.

### Код оптимизатора и исполнения

- [cost.rs](../Databases/pathrex/pathrex/src/rpq/rpqmatrix/cost.rs) — PangHybridEstimate / PangHybridCostFn, `product`, `closure_steps`, `closure` и dispatch.
- [optimize.rs](../Databases/pathrex/pathrex/src/rpq/rpqmatrix/optimize.rs) — вызов pang-hybrid extractor и передача контекста.
- [plan.rs](../Databases/pathrex/pathrex/src/rpq/rpqmatrix/plan.rs) — правила e-graph, включая построение l/r.
- [expr.rs](../Databases/pathrex/pathrex/src/rpq/rpqmatrix/expr.rs) — понижение OneOrMore в Seq/Star.
- [eval.rs](../Databases/pathrex/pathrex/src/rpq/rpqmatrix/eval.rs) — подготовка, общая оптимизация для prepare/explain, материализация DAG.
- [graph/wrappers.rs](../Databases/pathrex/pathrex/src/graph/wrappers.rs) — ThreadScope и ошибочное восстановление поточного лимита.
- [LAGraph_RPQMatrix.c](../Databases/pathrex/pathrex-sys/deps/LAGraph/experimental/algorithm/LAGraph_RPQMatrix.c) — настоящий Star/LStar/RStar, порядок умножений, маски и кеширование узлов.
- [bm_baselineGB.hpp](../Databases/rpq-matrix_GB/include/bm_baselineGB.hpp) — сравниваемый GB loader/closure.

### Воспроизведение и состояние исходников

- [reproduce_wikidata_on_rpqbench.py](../Scripts/benchmarks/reproduce_wikidata_on_rpqbench.py) — подготовка восьми аналогов, oracle, полный стенд, cgroup и сводка.
- [pang_hybrid_native_probe.c](../Scripts/benchmarks/pang_hybrid_native_probe.c) — принудительные физические планы на двух матрицах. Эта копия включает дополнительный `q4_r_inner`; старая копия внутри каталога результатов может его не содержать.
- [analyze_pang_hybrid_plans.py](../Scripts/benchmarks/analyze_pang_hybrid_plans.py) — driver native-пробы; дополнительный `q4_r_inner` запускался отдельно через выбор cases.
- [source-manifest.json](../Results/rpqbench-wikidata-repro-20261101/source-manifest.json), [source-patches](../Results/rpqbench-wikidata-repro-20261101/source-patches), [verification.json](../Results/rpqbench-wikidata-repro-20261101/optimizer-analysis/verification.json) — происхождение исходников, диагностические патчи и контрольные суммы неизменённых cost/plan/wrappers.

## Git, проверки, сервер

Основной репозиторий: ветка `optimizer_analysis`, HEAD `d9e818a` (`feat: add all competitors`). Pathrex — вложенный git-репозиторий `Databases/pathrex`, HEAD `bb13874`.

В Pathrex уже есть **незакоммиченные изменения предыдущего этапа**: CLI `explain` и инкрементальные `--results-jsonl`, затрагивают README, bin/CLI/bench, eval/mod (семь файлов). Их не путать с исправлением оптимизатора. Также есть untracked `results/`. В основном репозитории три скрипта benchmark выше пока untracked. Ничего не коммитилось в рамках анализа. `Results/` игнорируется Git: эти артефакты доступны на диске, но сами по себе не попадут в коммит. Этот handoff расположен в корне, чтобы его было видно новому агенту.

Для предыдущих изменений CLI прошли 188 Rust-тестов на сервере; логи `tests.log` и `clippy-rust.log` в корне эксперимента. Локальный Clippy был Rust-only (`DOCS_RS=1`), native исполнялся на сервере. Для анализа: Rust cost probe прошёл, 1256 семантических проверок прошли, восемь native-вариантов прошли oracle, нормализованный full-graph запуск 4+1 завершён. Свежих проверок для будущих исправлений ещё нет.

Сервер: `suvorovrain@192.168.0.191`, hostname `sacredheart`, 30 GiB RAM. Изолированный workspace:

```text
/home/suvorovrain/Projects/rpqbench-repro-20261101/
  RPQ_bench/        копия стенда и результатов
  pathrex-opt/      ВАЖНО: именно эта копия использовалась для текущего анализа
  optimizer-analysis/
```

Не перепутать `pathrex-opt/` с соседним `pathrex/`: это разные копии. Публичные локальные диагностические источники cost/plan/wrappers сверены с `pathrex-opt/` по SHA256.

Данные большого графа на сервере: `/home/suvorovrain/Projects/RPQ_bench/Datasets/rpqbench/pathrex`. Они существовали до этого эксперимента. Сборочный cache: `/home/suvorovrain/Projects/RPQ_bench/Databases/pathrex/target`; native release out: `release/build/pathrex-sys-a54babd55f6a906f/out` внутри него. Статические `lagraphx/lagraph/graphblas` брались оттуда. GB использовал shared библиотеки из исходного серверного `RPQ_bench/vendor/`.

В `pathrex-opt/` сохранены бинарники `pathrex-baseline`, `pathrex-streaming` (измеренная серия) и `pathrex-explain` (последующая диагностика). Оптимизатор у них один; CLI-диагностика добавлялась поэтапно. Рабочие SSH wrappers в текущей локальной сессии: `/tmp/rpq-remote` и `/tmp/rpq-rsh`; они используют multiplex socket `/tmp/rpq-bench-ssh-%C`, если он ещё жив. Временные helpers не являются частью репозитория.

Полные замеры запускались последовательно с лимитами `MemoryMax=22G`, `MemorySwapMax=0`. Старая серия 10+2 прервана по просьбе пользователя и не использована как итоговая. Для №1 GB имеет дополнительную изолированную вершину из-за N+1 loader: он даёт на одну диагональную пару больше; этот случай диагностический, не точное равенство ответов между движками. Для №4 oracle подтверждает две конкретные пары; Pathrex native CLI считает target_count=1, это другая величина, её нельзя напрямую сравнивать с pair_count=2.

## Контрольная версия для итогового эксперимента Wikidata

В итоговой таблице нужны две строки PathRex с оптимизатором `pang-hybrid`.
Для старой версии взять PathRex `bb138745dee70efc4d7d1f1944d904e3187f494c` и его
сабмодуль LAGraph `ee97ead31f9c1bd43cfce6e5cf1c624eded2628c`. Это ревизия
исходной диагностики, до изменений учёта единичной матрицы, направленных
замыканий и новых правил переписывания. Новую версию зафиксировать вместе
с рабочими изменениями перед сборкой, записать исходные SHA и хеши обоих бинарников.

Оба варианта запускать последовательно на одинаковом графе и одних ID, с теми же
фактическими потоками GraphBLAS, двумя прогревами, восемью замерами и лимитом
600 с на исполнение. Для основного времени использовать подготовку плана плюс
исполнение с материализацией. Проверять одинаковую мощность итогового отношения
вне таймера. Для ускорения сравнивать одни и те же запросы с корректными
ответами обеих версий, отдельно указывать таймауты и пропуски.
