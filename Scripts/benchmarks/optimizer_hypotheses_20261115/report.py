#!/usr/bin/env python3
"""Build the Russian experiment report from the recorded measurements."""
import argparse
import html
import json
from pathlib import Path
import statistics

def main():
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path);args=parser.parse_args();root=args.root
    native=json.loads((root/'native-timings.json').read_text())
    profiles=json.loads((root/'operator-profiles.json').read_text())
    comparison=json.loads((root/'statistics-results/model-comparison.json').read_text())
    model={r['key']:r for r in comparison}
    depth=json.loads((root/'statistics-results/depths.json').read_text())
    def pick(group,case,storage='csr',variant='current'):
        found=[r for r in native if r['group']==group and r['case']==case and r['storage']==storage and r['variant']==variant]
        assert len(found)==1,(group,case,storage,variant,len(found))
        assert found[0]['status']=='ok'
        return found[0]
    def sec(r):return r['total_ms_mean']/1000
    def fmt(v,d=3):return f'{v:.{d}f}' if isinstance(v,(int,float)) else str(v)
    def table(headers,rows):
        return '<table><thead><tr>'+''.join('<th>'+html.escape(str(h))+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(c))+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table>'
    sections=[];hypotheses=[]
    def section(title,wanted,result,evidence,limitations=''):
        hypotheses.append(dict(hypothesis=title,wanted=wanted,result=result,limitations=limitations))
        sections.append(f'<section><h2>{html.escape(title)}</h2><p><b>Что хотели узнать.</b> {html.escape(wanted)}</p><p><b>Итог.</b> {html.escape(result)}</p>{evidence}'+(f'<p class="note">{html.escape(limitations)}</p>' if limitations else '')+'</section>')
    rows=[]
    for storage in ['csr','csc']:
        rows.append([storage.upper(),*(fmt(sec(pick('factorial',case,storage))) for case in ['q1_l','q1_r','q1_plain'])])
    csr_l=sec(pick('factorial','q1_l'));csr_r=sec(pick('factorial','q1_r'))
    csc_l=sec(pick('factorial','q1_l','csc'));csc_r=sec(pick('factorial','q1_r','csc'))
    section('1. Формат хранения меняет предпочтительное направление',
        'Разделить влияние CSR/CSC и внешнего контекста: вычислить одинаковое T=A*B* тремя способами в обоих форматах.',
        f'Подтверждено на этой паре меток: в CSR левый вариант быстрее правого в {csr_r/csr_l:.2f} раза; в CSC правый быстрее левого в {csc_l/csc_r:.2f} раза. Текущая модель выбирает левый в обоих форматах.',
        table(['Формат','l*(A,B*), с','*r(A*,B), с','A* × B*, с'],rows),
        'Это не универсальное правило выбора направления для всех графов. Конкретные внутренние kernels GraphBLAS не профилировались. Времена включают solve, копирование корневого результата и очистку; загрузка исключена.')
    identity_rows=[]
    for storage in ['csr','csc']:
        for case in ['q1_l','q1_r','q1_plain']:
            old=pick('factorial',case,storage);new=pick('identity',case,storage,'late-I')
            identity_rows.append([storage.upper(),case,fmt(sec(old)),fmt(sec(new)),fmt(sec(old)/sec(new),2)+'×'])
    symbolic=json.loads((root/'extra-results/symbolic-identity-summary.json').read_text())
    symbolic_rows=[]
    for r in symbolic:
        if r['n']<1000000:continue
        old=pick('factorial','q1_plain',r['storage'])
        baseline=old['total_ms_mean']
        control=root/'extra-results/uninstrumented-q1_plain-csr.jsonl'
        if r['storage']=='csr' and control.exists():
            baseline=statistics.mean(d['total_ms'] for s in control.read_text().splitlines() if not (d:=json.loads(s))['warmup'])
        symbolic_rows.append([r['storage'].upper(),fmt(baseline/1000),fmt(r['total_ms_mean']/1000),fmt(baseline/r['total_ms_mean'],2)+'×'])
    section('2. Полная диагональ внутри итераций может доминировать во времени',
        'Проверить эквивалентный алгоритм Star: сначала положительное замыкание, затем один раз добавить I. Остальные операции и число потоков сохранить.',
        'Отложенное добавление I сильно ускоряет эти случаи и может изменить победителя среди физических планов. Учёт I в оценщике сам по себе не меняет алгоритм исполнителя.',
        table(['Формат','План','I с начала, с','I в конце, с','Ускорение'],identity_rows)+
        '<p>Дополнительная проверка: A*B* = I ∪ A+ ∪ B+ ∪ A+B+. Здесь все положительные операции выполняются без полной I, и она материализуется только в корневом результате. Использованы неинструментированные production kernels.</p>'+
        table(['Формат','Обычный A* × B*, с','Одна I в корне, с','Ускорение'],symbolic_rows),
        'Это экспериментальная реализация отдельного native-алгоритма, а не внесённое исправление production. Проверены циклы и диагональные пары; семантика Star не заменяется семантикой Plus. Для обычного CSR-плана отдельно повторён контроль без инструментирования: 13,595 с, против 13,596 с с профилем.')
    maskrows=[]
    for storage in ['csr','csc']:
        for case in ['q1_l','q1_r']:
            old=pick('factorial',case,storage);new=pick('masks',case,storage,'unmasked')
            maskrows.append([storage.upper(),case,fmt(sec(old)),fmt(sec(new)),fmt(sec(new)/sec(old),2)+'×'])
    section('3. Маски влияют на физическую стоимость',
        'При сохранении монотонного объединения сравнить masked mxm с вычислением полного произведения и Boolean OR accumulator.',
        'Для полного T на этой паре меток отключение маски замедлило выполнение. Кардинальность итогового отношения не определяет объём работы над уже известными парами.',
        table(['Формат','План','С маской, с','Без маски, с','Отношение'],maskrows),
        'Проверяется связка маска/accumulator, необходимая для сохранения семантики, а не один флаг в изоляции. Маленькие циклические примеры также сохранены в extra-results; универсальный коэффициент из этих данных не следует.')
    dimension_rows=[]
    for r in sorted((r for r in native if r['case']=='q1_l' and r['storage']=='csr' and r['group'] in ['padding','padding-full']),key=lambda r:r['n']):
        assert r['status']=='ok'
        dimension_rows.append([r['n'],fmt(r['total_ms_mean'],6),r['expected_nnz'],fmt(r['peak_rss_gib'])])
    section('4. Глобальная размерность и активная область нужны отдельно',
        'Оставить одинаковые 496 активных вершин и одинаковые номера их строк/столбцов, добавляя только изолированные вершины.',
        'Размерность влияет на стоимость материализации полной I, хотя положительные пути не меняются. Одновременно оценка A+ ошибочно меняется при добавлении изолированных вершин: точный ответ 564, прогнозы '+fmt(model['real:plus_a']['predicted_nnz'])+' и '+fmt(model['real_compact:plus_a']['predicted_nnz'])+'.',
        table(['N','q1_l, мс','Пар в ответе','Peak RSS, ГиБ'],dimension_rows),
        'Для этой таблицы во всех трёх размерах используются одинаковые компактные ID. Нельзя просто заменить N активной областью во всей модели: физическая размерность и диагональ всё равно зависят от N.')
    dr=[]
    for name in ['real','cycle64','cycles2']:
        d=next(r for r in depth if r['dataset']==name and r['label']=='a')
        dr.append([name,d['star']['iterations'],d['plus']['iterations'],d['actual_plus'],fmt(d['pang_plus_estimate'])])
    section('5. Скалярных статистик и семпла пересечений недостаточно для глубины',
        'Сопоставить прогнозы итераций с точной рекуррентностью и native-счётчиками; построить графы с одинаковыми nnz/rows/cols, но разной структурой.',
        'На реальных A и B текущая модель даёт одну итерацию, native выполняет 16 и 6. Цикл длины 64 и 32 отдельных цикла длины 2 имеют одинаковые скалярные статистики и точное J(A/A)=64, но разные глубину и размеры замыкания. Даже идеальное семплирование Pang этого не различает: при c=1 и D=6 оба прогноза равны 384.',
        table(['Граф','Star: итерации','Plus: итерации','A+: точное nnz','Pang: точное J, эвристика D'],dr),
        'Счётчики включают последнюю проверку сходимости. Для всех синтетических случаев результаты рекуррентности сверяются с инструментированным native-исполнением.')
    ab=model['real:ab']
    section('6. Формулы одной композиции несогласованны между контекстами',
        'Применить текущую cost function к одинаковым A и B как к Seq и как к произведению внутри closure.',
        f'Подтверждено: точный AB содержит {ab["nnz"]} пару; Seq предсказывает {ab["ab_seq_nnz"]:.6f}, closure-product — {ab["ab_closure_nnz"]:.9g}. Различия возникают из разных знаменателей и последующего ограничения статистик.',
        '<p>Использована копия текущего cost.rs с SHA256 в provenance.json; сами формулы для этого опыта не переписывались на Python. Для пары синтетических графов join_aligned/join_disjoint скалярная модель выдаёт одинаковые прогнозы, хотя точные AB равны 16 и 0.</p>')
    boundrows=[]
    micro=json.loads((root/'extra-results/micro-summary.json').read_text())
    for r in micro:
        if r['case']!='bound_l':continue
        m=model.get(f'real:bound:{r["target"]}')
        boundrows.append([r['target'],m.get('first_hop') if m else '',r['pairs'],fmt(m['predicted_nnz']) if m else '',fmt(r['total_ms_median']*1000,2)])
    section('7. Конкретная фиксированная вершина имеет значение',
        'Сравнить несколько конечных вершин для одинакового выражения A*D, включая изолированную и глубокую вершину.',
        'Текущая модель присваивает всем NamedVertex одинаковые данные и оценки. Точные размеры достижимой области различаются. Первая степень полезна, но тоже не определяет глубину: вершины с одной входящей дугой имеют разные числа предков.',
        table(['ID, 0-based','Входящих A','Точных пар','Прогноз пар','Native median, мкс'],boundrows),
        'Быстрые случаи повторены по 200 раз после 20 прогревов с неинструментированными production kernels. Это исключает влияние вывода профиля на микросекундные измерения.')
    dagrows=[]
    for storage in ['csr','csc']:
        shared=pick('dag','dag',storage,'shared');tree=pick('dag','dag',storage,'tree')
        dagrows.append([storage.upper(),fmt(sec(shared)),fmt(sec(tree)),fmt(sec(tree)/sec(shared),2)+'×'])
    dag=model['real:dag']
    section('8. Стоимость дерева завышает повторное вычисление общих узлов',
        'В принудительном плане A* × A* сравнить один общий узел A* с двумя независимыми узлами; сохранить математический результат.',
        f'Повторное использование подтверждено native-счётчиками и временами. Для этого выражения текущая стоимость дерева {dag["score"]:.3f}, сумма локальных стоимостей уникальных узлов DAG {dag["dag_score"]:.3f}.',
        table(['Формат','Общий A*, с','Два A*, с','Ускорение от reuse'],dagrows),
        'Это подтверждает источник ошибки оценки. Улучшение выбора планов от нового DAG-extractor на широком workload здесь не проверялось. A*×A* также допускает отдельное алгебраическое упрощение.')
    small=json.loads((root/'statistics-results/sampling-summary.json').read_text())
    large=json.loads((root/'large-sampling-results/summary.json').read_text())
    largemeta=json.loads((root/'large-sampling-results/metadata.json').read_text())
    samplerows=[[r['budget'],r['positive_trials'],fmt(r['positive_qerror_p50']),fmt(r['positive_qerror_p95']),r['false_zeros'],fmt(r['probe_ms_p95'])] for r in large]
    section('9. Семплирование Pang улучшает оценку пересечений, но не решает всё',
        'Реализовать §7.2.5: равномерно выбирать вершины из targets(l), проверять существование пути R минимизированным DFA и оценивать J(l/R) по доле успехов.',
        'На 14 задачах по более плотным реальным меткам, из которых 4 имеют ненулевое пересечение, получены результаты ниже. На диагностическом real a/b с точным J=21 медианный прогноз при 128 пробах близок к 21; выборка из всего V почти всегда возвращает ноль. Но редкое пересечение размера 1 иногда пропускается даже при 512 пробах. Нулевой семпл не доказывает пустоту.',
        table(['Проб','Положительных испытаний','Q-error p50','Q-error p95','Ложных нулей','Проверки p95, мс'],samplerows)+
        table(['Метка','Рёбер','Непустых строк','Непустых столбцов'],[[k,v['nnz'],v['rows'],v['cols']] for k,v in largemeta.items()]),
        'Q-error считается для размера J, среди испытаний с ненулевым истинным J, с нижним сглаживанием размеров до 1; ложные нули приведены отдельно. По 24 seed на бюджет. Время относится к Python-прототипу на загруженном графе, без чтения файлов и компиляции DFA; это не измерение интеграции в оптимизатор. Кеш проверок обнуляется между испытаниями.')
    section('10. Даже точное J не даёт точную Boolean-кардинальность',
        'Подставить точное пересечение вместо семпла и проверить оставшуюся ошибку формулы композиции.',
        'Для конструкции 0→i→0 через 63 разных промежуточных вершины точный результат состоит из одной пары (0,0), а формула с точным J предсказывает 63. Семплирование пересечений не учитывает схлопывание нескольких свидетелей пути в одну пару. В плотных циклических примерах ошибка сохраняется и при идеальном J.',
        '<p>Все точные отношения и прогнозы с точным J сохранены в statistics-results/sampling-audit.json. Это отдельный источник ошибки от неточности случайной выборки.</p>')
    thread=json.loads((root/'extra-results/thread-audit.json').read_text())
    threadrows=[]
    for r in thread:
        data=[json.loads(line) for line in r['stdout'].splitlines() if line.startswith('{')]
        d=data[-1] if data else {}
        threadrows.append([r['threads'],r['bind'],d.get('before_available_parallelism'),d.get('after_available_parallelism'),d.get('lagraph_inner'),r['exit_code']])
    section('11. ThreadScope и накладные расходы требуют отдельного учёта',
        'Повторить аудит настоящего Rust-загрузчика и отделить время поиска плана от native solve/copy/destroy.',
        'Восстановление потоков через available_parallelism не сохраняет прежнюю настройку. Основная native-серия обходит этот guard и явно задаёт LAGraph (1,16) после инициализации. Прогретый e-graph-поиск в двух проверенных выражениях занял около 6–9 мкс; неинструментированный native на коротких bound-случаях — около 17–123 мкс. Доминирование поиска в прогретом режиме в этой пробе не подтверждено; первое обращение к e-graph заняло около 0,6 мс.',
        table(['OMP threads','Bind','CPU до','CPU после','LAGraph inner после','Код выхода'],threadrows),
        'Rust-аудит использует сохранённый ранее бинарник с тем же неизменённым ThreadScope и новый маленький входной граф. Замер e-graph-поиска не включает весь prepare/парсинг/построение native-плана; полного доказательства причин Total-overhead по всем запросам эта серия не даёт.')
    summary=dict(hypotheses=hypotheses,native_cases=len(native),native_ok=sum(r['status']=='ok' for r in native),
        diagnostic_datasets=10,large_sampling_queries=14,analysis_excluded=True)
    (root/'findings.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    intro='''<h1>Проверка гипотез оптимизатора RPQMatrix</h1>
<p>15 ноября 2026. Сервер sacredheart, AMD Ryzen 7 8700F: 8 физических ядер / 16 логических CPU, 30 ГиБ RAM. Использованы все 16 доступных потоков; измеряемые процессы запускались последовательно. Основной протокол — 1 прогрев и 4 измерения. OMP_DYNAMIC=FALSE, OMP_PROC_BIND=FALSE; LAGraph явно настроен на (1,16).</p>
<p>Полный RPQBench: N=57 761 174. Для контролируемых native-планов загружены реальные матрицы coauthor (333 ребра) и predecessor (63 ребра), сохранена исходная размерность. Это эксперименты над двумя реальными отношениями, а не замер загрузки/исполнения всего workload. Для дополнительной проверки семплирования использованы references, cite, editor и другие метки. Полного Wikidata в проверенных каталогах не обнаружено: перенос выводов на него требует новой серии.</p>
<p>Production-исходники не изменены. Исследовательские варианты находятся отдельно. E-class Analysis исключён по просьбе пользователя. Сравниваются правильные результаты: на компактных графах — полные наборы пар; на полном N — число пар, а для малых результатов также все пары. Сырые результаты, stdout/stderr и команды сохранены.</p>
<p><a href="native-timings.csv">Времена native</a> · <a href="operator-profiles.csv">Профили операций</a> · <a href="cardinality-errors.csv">Ошибки кардинальностей</a> · <a href="findings.json">Выводы JSON</a> · <a href="runtime.json">Окружение и SHA256</a> · <a href="verification.json">Проверки результатов</a> · <a href="optimizer_hypotheses_20261115/prepared/provenance.json">Версии исходников</a></p>'''
    outro='''<h2>Что делать дальше</h2><ol>
<li>Исправить ThreadScope как независимую задачу воспроизводимости.</li>
<li>Разделить логическую оценку отношения и физическую стоимость его вычисления; согласовать формулу композиции между Seq и замыканиями.</li>
<li>Добавить семплирование Pang как ограниченный по бюджету источник статистики пересечений, с кешем и явным отсутствием доказательства пустоты при нулевой выборке.</li>
<li>Отдельно исследовать глубину/дублирование путей: семплирование одного J не заменяет эти статистики.</li>
<li>Рассмотреть положительное замыкание с отложенным I как отдельное улучшение исполнителя; после него заново калибровать выбор физических планов.</li>
<li>Проверить интегрированные варианты на отложенной части запросов по времени «оптимизация + исполнение». Ускорение от их совместной интеграции эта серия пока не устанавливает.</li></ol>'''
    css='body{font:16px/1.55 system-ui,sans-serif;max-width:1150px;margin:40px auto;padding:0 24px;color:#202938}h1,h2{line-height:1.2}section{border-top:1px solid #d5dce5;padding:20px 0}table{border-collapse:collapse;font-size:14px;margin:18px 0;max-width:100%;display:block;overflow:auto}td,th{padding:8px 12px;border:1px solid #d5dce5;text-align:right}td:first-child,th:first-child{text-align:left}th{background:#edf2f7}.note{color:#576275;font-size:14px}a{color:#1459a0}img{max-width:100%}'
    (root/'REPORT.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>RPQ optimizer hypotheses — 2026-11-15</title><style>'+css+'</style><body>'+intro+''.join(sections)+outro+'</body></html>')
    print(json.dumps(dict(report=str(root/'REPORT.html'),hypotheses=len(hypotheses))))

if __name__=='__main__':main()
