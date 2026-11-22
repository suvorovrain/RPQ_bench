# Воспроизведение проблемных Wikidata-запросов на большом RPQBench

**В исходной серии** запрос №4, аналог Wikidata №132, дал отношение pang-hybrid / GB **6,112× по Total** и **6,144× по Exec**. Счётчики обоих движков проверены по независимым ожидаемым значениям.

**Уточнение последующего аудита:** `OMP_NUM_THREADS=4` не обеспечил одинаковый лимит: после MatrixMarket-загрузчика Pathrex оставлял LAGraph **2 внутренних потока**, тогда как GB сохранял **4**. Исходные времена и отношения сохранены, но их нельзя трактовать как сравнение при равных лимитах потоков. В [новом разборе оптимизатора](optimizer-analysis/README.md) принудительные native-планы сравниваются между собой при одинаковом лимите 4.

**Новый результат:** эквивалентный вариант №4 `(coauthor|predecessor)*` с тем же фиксированным концом на полном RPQBench и неизменённом pang-hybrid дал **0,040 мс Total / 0,030 мс Exec**. Подробности, ограничения и объяснение — в разборе выше.

Большой RPQBench: **57 761 174 вершины**, девять меток. На каждый метод и запрос: **4 измерения после 1 прогрева**, номинальный `OMP_NUM_THREADS=4` (фактический лимит отличается, см. аудит выше). Движки запускались последовательно. Загрузка графа не входит в времена запросов. Total и Exec измеряются отдельными последовательностями, поэтому их разность не является прямым измерением planning.

Предел памяти каждого процесса — 22 GiB, swap внутри scope запрещён. OOM и таймаутов в завершённой серии не было. Пик RSS: **Pathrex 14,06 GiB**, **GB 10,18 GiB**.

[Таблица с полными временами](measured-4x1/comparison.md) · [CSV](measured-4x1/comparison.csv) · [JSON с медианами и RSD](measured-4x1/comparison.json) · [Планы JSON](plans.json).

## Средние времена

| № | Wikidata ID | Pang Total, ms | Pang Exec, ms | GB, ms | Total / GB | Exec / GB |
|---|---:|---:|---:|---:|---:|---:|
| 1 † | 152 | 19928.445482 | 19941.176183 | 4863.051416 | 4.098 | 4.101 |
| 2 | 149 | 0.071788 | 0.036119 | 0.056009 | 1.282 | 0.645 |
| 3 | 150 | 0.043459 | 0.029394 | 0.068056 | 0.639 | 0.432 |
| 4 | 132 | 29887.476729 | 30047.623086 | 4890.242853 | 6.112 | 6.144 |
| 5 | 624 | 0.075488 | 0.042897 | 0.052331 | 1.443 | 0.820 |
| 6 | 652 | 0.035369 | 0.017187 | 0.019762 | 1.790 | 0.870 |
| 7 | 84 | 0.061498 | 0.040229 | 0.031477 | 1.954 | 1.278 |
| 8 | 357 | 0.044164 | 0.020054 | 0.017350 | 2.546 | 1.156 |

Выше 1 — Pathrex медленнее. Помимо №4, №8 проигрывает по Total в 2,546×, но по Exec только в 1,156×. На №7 отношение Total равно 1,954×, поэтому к порогу 2× он не отнесён.

Тяжёлый №4 стабилен в этой серии: RSD Total Pathrex 0,10%, GB 0,31%. Короткие случаи занимают десятки микросекунд и заметно шумнее; например, RSD GB на №3 составляет 40%. Четыре замера — ограниченная серия, формальный тест значимости не выполнялся.

† Загрузчик GB расширяет все матрицы N×N до (N+1)×(N+1). У №1 это даёт одну дополнительную пару на диагонали изолированной вершины: GB 57 761 991 против математического отношения на исходных вершинах с 57 761 990 парами. Его время показано как диагностическое. У остальных запросов фиксированный конец исключает эту вершину из ответа; ожидаемые количества совпали. Равенство множеств пар целиком не проверялось: GB проверен по числу пар, Pathrex — по числу достижимых целей.

## Метки и запросы

| Метка | nnz | Непустые строки | Непустые столбцы | nnz положительного замыкания |
|---|---:|---:|---:|---:|
| coauthor | 333 | 170 | 333 | 564 |
| record | 20 | 7 | 10 | 20 |
| predecessor | 63 | 63 | 63 | 133 |

Метки выбраны с малыми положительными замыканиями и непустыми реальными связями; произведение `coauthor/predecessor` также имеет свидетелей. Глобальное `*` всё равно включает диагональ почти из 58 миллионов элементов. Это восемь структурных аналогов, а не восстановление статистик Wikidata.

```text
1: ?x ((<coauthor>)*/(<predecessor>)*) ?y
2: ?x ((<record>|<predecessor>)|<coauthor>) <Erechtheus_Muschick>
3: ?x ((<record>|<predecessor>)|<coauthor>) <Inproceeding1>
4: ?x (((<coauthor>)*/(<predecessor>)*))+ <Erechtheus_Muschick>
5: ?x (<predecessor>|(<coauthor>)*) <Erechtheus_Muschick>
6: ?x (<coauthor>/<predecessor>) <Radosha_Ferioli>
7: <Tashiya_Marrable> (<coauthor>/(<predecessor>)*) ?y
8: ?x (<record>|<coauthor>) <Erechtheus_Muschick>
```

В исходном Wikidata №152 переменная повторена на обоих концах. Для №1 использованы разные переменные: диагональное ограничение равенства концов здесь не предполагается.

## Выбранные планы

Добавлен отдельный `pathrex explain`. Он использует тот же перевод и оптимизацию, что `prepare`, но не исполняет и не материализует запрос. Поэтому планы получены отдельным проходом, а не логированием внутри измеренного исполнения. Все восемь планов успешно получены; JSON хранит CSR/CSC, выражения и DAG с общими узлами.

Для №4, обозначив `A=coauthor`, `B=predecessor`, `D` — селектор конечной вершины, а `L(X,Y)=X*×Y`:

```text
T = L(A, star(B))
plan4 = L(A, L(B, L(T, D)))
```

В этом плане остаётся глобальное `star(B)` внутри T. Native `LAGraph_RPQMatrixKleene_L` вычисляет левый операнд перед правым, поэтому T материализуется до применения селектора D в `L(T,D)`. Это объясняет наличие тяжёлого глобального промежуточного результата в выбранном плане. В реализации обычного star Pathrex итерации начинаются с I; GB вычисляет положительное замыкание и затем добавляет диагональ. Эти различия дают гипотезу механизма проигрыша; профилирования отдельных операций в этой серии не было.

Все планы по запросам:

**№1 (csr)**

```text
(l* "(http://example.org/coauthor, 333)" (* "(http://example.org/predecessor, 63)"))
```

**№2 (csc)**

```text
(| (| (/ "(http://example.org/record, 20)" http://example.org/Erechtheus_Muschick) (/ "(http://example.org/predecessor, 63)" http://example.org/Erechtheus_Muschick)) (/ "(http://example.org/coauthor, 333)" http://example.org/Erechtheus_Muschick))
```

**№3 (csc)**

```text
(| (| (/ "(http://example.org/record, 20)" http://example.org/Inproceeding1) (/ "(http://example.org/predecessor, 63)" http://example.org/Inproceeding1)) (/ "(http://example.org/coauthor, 333)" http://example.org/Inproceeding1))
```

**№4 (csc)**

```text
(l* "(http://example.org/coauthor, 333)" (l* "(http://example.org/predecessor, 63)" (l* (l* "(http://example.org/coauthor, 333)" (* "(http://example.org/predecessor, 63)")) http://example.org/Erechtheus_Muschick)))
```

**№5 (csc)**

```text
(| (/ "(http://example.org/predecessor, 63)" http://example.org/Erechtheus_Muschick) (l* "(http://example.org/coauthor, 333)" http://example.org/Erechtheus_Muschick))
```

**№6 (csc)**

```text
(/ "(http://example.org/coauthor, 333)" (/ "(http://example.org/predecessor, 63)" http://example.org/Radosha_Ferioli))
```

**№7 (csr)**

```text
(*r (/ http://example.org/Tashiya_Marrable "(http://example.org/coauthor, 333)") "(http://example.org/predecessor, 63)")
```

**№8 (csc)**

```text
(| (/ "(http://example.org/record, 20)" http://example.org/Erechtheus_Muschick) (/ "(http://example.org/coauthor, 333)" http://example.org/Erechtheus_Muschick))
```

## Исходники, проверка и воспроизведение

Серверный каталог: `/home/suvorovrain/Projects/rpqbench-repro-20261101`. Старые каталоги и результаты сохранены. Перенесены текущие исходники RPQ_bench, конкурентов и соседних Pathrex / LA’n’EGG без build-кэшей, результатов и входных данных. Основной harness закреплён на `d9e818a`, измеренный Pathrex основан на `bb13874` с добавлением необязательного JSONL-вывода вне таймеров. Новая команда explain добавлена после завершения сравнительных замеров.

[Source manifest](source-manifest.json) · [Runtime и SHA256 бинарников](runtime.json) · [Cargo.lock](Cargo.pathrex.lock) · [Тесты](tests.log) · [Итоговый патч Pathrex](source-patches/pathrex-final.patch).

Native release-сборка и полный `cargo test --release --workspace --features bench` прошли на сервере: **188 тестов, 4 doctest игнорируются**. Проверены инкрементальное сохранение сырых выборок, селекторы фиксированных вершин, CSR/CSC, совместные узлы DAG и существующие интеграционные тесты. На сервере Clippy отсутствует; локально Rust-only Clippy с `-D warnings` прошёл с `DOCS_RS=1` для пропуска повторной native-сборки. Runnable-бинарники собирались обычным способом и тестировались с настоящими native-библиотеками.

Скрипт запуска: `Scripts/benchmarks/reproduce_wikidata_on_rpqbench.py`. Все команды и параметры измерений — в `measured-4x1/*.command.json`, сырые выборки — в `batch-pang-hybrid.runs.json`, `batch-pang-hybrid.partial.jsonl` и `batch-gb.stdout`.

Предыдущая серия 10+2 остановлена по запросу пользователя после трёх завершённых запросов на четвёртом. Она не входит в сравнение; её логи сохранены в `measured/`. В более раннем пилоте GB не распознал конечную переменную `?dst` и вернул `0;0`; oracle это отклонил. Итоговые запросы используют поддерживаемые `?x`/`?y`.
