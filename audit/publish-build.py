from pathlib import Path
import hashlib
import json
import shutil
import sys

root=Path(__file__).resolve().parent
stage=Path(sys.argv[1]).resolve()
assert stage.is_relative_to(root) and not any(stage.iterdir())
a=json.loads((root/'logs/analysis.json').read_text())
files=[]
def add(source, relative=None):
    assert source.resolve()==source and source.is_relative_to(root) and source.is_file(),source
    files.append((source,Path(relative) if relative else source.relative_to(root)))
for file in sorted((root/'logs').iterdir()):
    if file.name!='identity-before.json' and file.is_file():
        add(file)
for name in ('clean-shell.sh','next-case.sh','observe-case.py','control-old.sh','check-prior-prefix.py','analyze.py','publish-build.py'):
    add(root/name,Path('audit')/name)
add(root/'references/TESTER_AB.md','references/TESTER_AB.md')
for name in ('run-probe.sh','sdl-instead','sdl2-observe.c'):
    add(root/'probe-source'/name)
allowed={'.log','.json','.jsonl','.txt','.tsv','.command','.path','.exit','.sha256','.stderr','.conf','.script'}
excluded={'profile','shell-profile','instead-home','instead-appdata','instead-game-overlay','nlbnavigator-home','__pycache__','diff','state'}
roots=[root/'a0', *(root/c['directory'] for c in a['cases'])]
failed=next(n for n in root.glob('wire-default.*') if (n/'logs/record-compile.exit').read_text().strip()=='1')
roots.append(failed)
for top in roots:
    for path in sorted(top.rglob('*')):
        relative=path.relative_to(top)
        if not excluded.intersection(relative.parts) and path.suffix in allowed and path.is_file() and not path.is_symlink() and path.resolve()==path:
            add(path)
wire_dir=root/a['wire']['log'].split('/')[0]
for source in ('x11-record.c','sdl-instead'):
    add(wire_dir/source)
parts=[]
for src,relative in files:
    dest=stage/relative
    dest.parent.mkdir(parents=True,exist_ok=True)
    payload=src.read_bytes()
    if len(payload)<=750_000:
        assert not dest.exists()
        shutil.copyfile(src,dest)
    else:
        cursor=0
        pieces=[]
        while cursor<len(payload):
            end=min(len(payload),cursor+700_000)
            if end<len(payload):
                end=payload.rfind(b'\n',cursor,end)+1
            assert end>cursor
            part=dest.with_name(f'{dest.name}.part-{len(pieces)+1:03d}.txt')
            part.write_bytes(payload[cursor:end])
            pieces.append(str(part.relative_to(stage)))
            cursor=end
        assert b''.join((stage/x).read_bytes() for x in pieces)==payload
        parts.append({'original':str(relative),'parts':pieces,'sha256':hashlib.sha256(payload).hexdigest()})
if parts:
    (stage/'PARTS.json').write_text(json.dumps(parts,ensure_ascii=False,indent=2)+'\n')
    (stage/'PARTS.md').write_text('# Части первичных файлов\n\nОбъедините части по порядку и проверьте SHA-256 из PARTS.json.\n')

metadata=dict(a,verdict='ordinary_smoke_reproducibly_blocked_at_window_discovery',
              main='b3102cf5dc771f062e8eed727d6b18c9dd85c28d',
              draft_pr=82, same_previously_failing_container=True,
              code_changed=False, gl_override_selected_as_fix=False)
(stage/'metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
a0=a['a0']['path']
cases=a['cases']
wire=next(c for c in cases if c['directory'].startswith('wire-default'))
first,flag,hint,stack,control=cases[:5]
def maps(c):
    top=stage/c['directory']/'logs'
    candidates=sorted(top.glob('maps-*-create-pending.txt')) or sorted(top.glob('maps-*.txt'))
    return candidates[-1].relative_to(stage)
labels=['A · default','B · software-flag','software-hint','stack-default','C · старый профиль','default + X11 RECORD']
results=[]
for label, c in zip(labels,cases):
    other=''
    if c is not control:
        flags=c['flags'].split('flags=')[1].split()[0]
        other=f'{flags}, '
    result= f"{other}Visual {', '.join(c['visuals'])}, {', '.join(c['map_states'])}"
    results.append(f"| {label} | {c['exit_code']} | {c['failure']['phase']} | {result} · [лог]({c['path']}/game/session.log) |")
table='\n'.join(results)
stack_parts = next(x for x in parts if x['original']==f"{stack['path']}/poll-stack.txt")
stack_link=stack_parts['parts'][0]
report=f"""# PR #82 · A/B-локализация окна INSTEAD в Tester

**Штатный отказ воспроизводится.** Проба §-software§ исключила GLX/Mesa из live
maps, но окно всё равно осталось §IsUnMapped§ внутри §SDL_CreateWindow§.
X11 сервер получил §MapWindow§ от игры и доставил §MapRequest§ клиенту Openbox.
В журнале до очистки отсутствуют отображение этого окна Openbox и §MapNotify§
для игрового окна. Блокер локализован до завершения mapping и до выбора renderer.

Роль Тестировщик, точный §{a['build_manifest']['head']}§, main
§b3102cf5dc771f062e8eed727d6b18c9dd85c28d§. Регламенты AGENTS.md и CLAUDE.md
и §TESTER_AB.md§ прочитаны полностью. Использован прежний отказавший контейнер,
тот же холодный префикс и исходный §nlb_sdl§. SHA-256 плеера
§{a['build_manifest']['player_sha256']}§ совпал с прошлой приёмкой.
Ключ префикса и все записи его инвентаря совпали с предыдущим холодным Setup.
[Draft PR #82](https://github.com/Antokolos/NLBNavigator/pull/82) ·
[Протокол](references/TESTER_AB.md) ·
[Первая приёмка](https://github.com/Antokolos/NLBNavigator/blob/cdee6fe38d32ce79fcc17a4553ace0d0dfff7991/REVIEW_REPORT.md) ·
[Идентичность префикса](logs/current-prefix-inventory.log).

## Исходы

| Проверка | Exit | Последняя стадия | Наблюдение |
|---|---:|---|---|
| A0 · штатный smoke | 1 | window_discovery | INSTEAD 1, SDL 0 и семь шагов, компаратор пропущен · [коды]({a0}/exit-codes.tsv) |
{table}

Сначала выполнен A0 без preload или SDL/GL-настроек. Затем пробы A, B и hint
в отдельных чистых оболочках, новых каталогах §runs§ и §logs§ и частных
HOME/XDG/TMPDIR. Предоставленные три файла сверены по SHA-256. A и B совпали
по exit, стадии и отсутствию возврата §SDL_CreateWindow§, поэтому B → A не
потребовался. §software-hint§ передал hint, однако до создания renderer дело
не дошло. Отчёт SDL A0 содержал §ok=true§, §errors=[]§.
[SDL A0]({a0}/nlbnavigator/route-report.json) · [Отказ A0]({a0}/instead/failure.jsonl) ·
[Команды и длительности проб](logs/attempts.jsonl) · [Параметры и результаты](metadata.json).

| Live-снимок | SDL2 | GLX/Mesa из §/proc/<PID>/maps§ |
|---|---|---|
| A | 2.32.4 | libGLX, libGLX_mesa, libgallium |
| B · software-flag | 2.32.4 | Эти библиотеки в снимках отсутствуют |
| software-hint | 2.32.4 | libGLX, libGLX_mesa, libgallium |
| C · старый профиль | 2.32.4 | libGLX, libGLX_mesa, libgallium |

В A, B и hint сохранены полные §maps§ ещё до возврата из §SDL_CreateWindow§.
Visual в B изменился с §0x1f2§ на §0x22§. Видимость и стадия отказа совпали.
Контроль C активировал §/workspace/nlb-environment/activate.sh§ и использовал
его INSTEAD с байтовым идентификатором в журнале. Checkout, раннер, тайм-аут,
книга и тема оставлены теми же. C также остановился на обнаружении окна.
[Maps A]({maps(first)}) · [Maps B]({maps(flag)}) · [Maps hint]({maps(hint)}) ·
[Maps C]({maps(control)}) · [Команда C]({control['path']}/route.command).

## Mapping и стек

Дополнительный X11 RECORD в своём Xvfb ограничен запросами и событиями оконного
протокола. Доказано для окна игры §{a['wire']['window']}§ и клиента INSTEAD
§0xa00000§.

1. Сервер зарегистрировал §MapWindow§ opcode 8.
2. Сервер зарегистрировал доставку §MapRequest§ type 20 клиенту §0x200000§.
   Это Openbox, подтверждённый EWMH через его окно §0x20011f§ и имя Openbox.
3. В захвате для окна игры отсутствуют завершающий §MapWindow§ от клиента
   Openbox и §MapNotify§ type 19. Повторные снимки §xwininfo§ показывают
   §IsUnMapped§. Серверная доставка MapRequest ещё не устанавливает, что
   Openbox обработал его в своём цикле событий. После доставки запросов
   видны последующие запросы Openbox на создание собственных окон.

[Пакеты X11]({a['wire']['log']}) · [EWMH, PID и видимость]({wire['directory']}/logs/observer.jsonl).
Первая компоновка диагностического наблюдателя дала §1§ из-за отсутствия
неверсионированного §libX11.so§. Следующая использовала имевшийся §libX11.so.6§
и прошла с §0§. Пакеты не устанавливались.
[Ошибка линкера]({failed.relative_to(root)}/logs/record-compile.log) · [Команда повтора]({wire_dir.relative_to(root)}/logs/record-compile.command).

§stack-default§ зарегистрировал §poll → xcb_wait_for_event → XIfEvent → SDL_CreateWindow§.
В этой инструментированной попытке CreateWindow вернулся. Пассивный
X11-наблюдатель увидел §ReparentNotify§ игрового окна §0x600006§ под рамку
Openbox §0x200173§ и §MapNotify§ этой рамки. Окно игры стало §IsViewable§.
Пассивный журнал root не устанавливает доставку §MapNotify§ самой игре.
Создался OpenGL renderer и зарегистрирован возврат §SDL_RenderPresent§. Затем строгий раннер
остановился на §render_ready§ для §title§, §seq=0§. Этот прогон имеет exit 1 и
другой симптом. Он показывает чувствительность наблюдаемой стадии к
инструментации, но исходную причину поведения Openbox не устанавливает.
[Срез стека](logs/stack-xifevent-excerpt.txt) · [Стек, первая часть]({stack_link}) ·
[Порядок объединения](PARTS.json) · [Пассивные X11-события]({stack['directory']}/logs/x11-passive-events.log) ·
[Отказ render_ready]({stack['path']}/game/failure.jsonl).

## Передача

В зафиксированном отказе §-software§ не устранил блокировку. Причина того,
почему доставленный MapRequest не завершился отображением окна, остаётся
за Разработчиком. Сверены clean/reaping штатных наблюдателей. Код, раннер,
CI, pins и настройки использованы в исходном виде. Отсутствующий отчёт
INSTEAD/компаратора относится к остановке до первого шага соответствующих
прогонов. Одиночный результат диагностики не равен функциональной приёмке.
Первичные файлы и ошибки сохранены, в метаданные публикации не включён
локальный boot ID, захват окружения ограничен указанными SDL/GL полями.
[Контрольные суммы](SHA256SUMS.txt).

> Handoff. Тестировщик, Draft PR #82 §{a['build_manifest']['head']}§.
> Передай Разработчику A0, карты A/B, control C, X11 RECORD и stack-default.
> Обсуди с Ревьюером обработку MapRequest Openbox и отдельный отказ render_ready.
> При согласованном кандидате критерий — два неинструментированных opening
> 0/0/0 и семь успешных шагов. Для новых прогонов сохраняй первичные данные
> в отдельных evidence-ветках по AGENTS.md. Ready, merge и публикация среды
> остаются решением Владельца.
"""
(stage/'REVIEW_REPORT.md').write_text(report.replace('§',chr(96)),encoding='utf-8')
sums=[]
for f in sorted(stage.rglob('*')):
    if f.is_file(): sums.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(stage)}\n")
(stage/'SHA256SUMS.txt').write_text(''.join(sums))
print(len(sums),'files,',len(parts),'split sources')

