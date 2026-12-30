'use strict';

const english={
 'Обновление':'Update',
 'Модель недоступна, показана коллизия':'Mesh unavailable, showing collision cells',
 'Форма и коллизия':'Shape and collision',
 'Форма блоков':'Block shape',
 'Коллизии':'Collisions',
 'Изолировать блок':'Isolate block',
 'Загружать тела без определений блоков':'Load bodies with missing definitions',
 'Нет определения блока':'Missing block definition',
 'Без определений':'Missing definitions',
 'Метка не участвует в расчёте F2 и очистке.':'Marker excluded from F2 and cleanup.',
 'Включите загрузку тел без определений блоков.':'Enable loading bodies with missing definitions.',
 'Выберите весь крафт, чтобы найти блок.':'Select Whole vehicle to locate this block.',
 'Журнал':'Log',
 'Все события':'All events',
 'Ошибки':'Errors',
 'Предупреждения':'Warnings',
 'Информация':'Info',
 'Сохранить лог':'Save log',
 'Очистить журнал':'Clear log',
 'Загружено тел':'Bodies loaded',
 'Пропущено тело':'Skipped body',
 'Приближённый срез по сетке':'Grid approximation',
 'Пересчёт плоскости по матрице':'Plane estimated from matrix',
 'Приближённая физика':'Approximate physics',
 'Сверьте с F2 после спавна':'Check F2 after spawning',
 'См. журнал':'See log',
 'ячеек':'cells',
 'Защита включена':'Safety mode on',
 'Без защиты до закрытия':'Safety off for this tab',
 'Без защиты для XML':'Safety off for this XML',
 'Фильтр компонентов':'Component filter',
 'Отключить защиту?':'Disable safety mode?',
 'Поворот шарнира может изменить направление вращения или положение механизма. Выберите нужные типы вручную и проверьте копию в игре. Включение защиты не отменяет применённые изменения.':'Changing a pivot may reverse its motion or shift the mechanism. Select types manually and test a copy in game. Turning safety back on keeps applied edits.',
 'Для этой постройки':'This vehicle',
 'До закрытия вкладки':'Until tab closes',
 'Отмена':'Cancel',
 'Поиск по ID':'Search by ID',
 'Компонент':'Component',
 'Всего':'Total',
 'С флагом t':'Mirrored',
 'Допуск':'Access',
 'Сбросить выбор':'Clear selection',
 'Под защитой':'Protected',
 'Вместе с основанием':'With parent',
 'Не поддерживается':'Not supported',
 'Нет пары в выборе':'No matching half in scope',
 'Включите снятие отражений':'Enable Remove mirroring',
 'Пар':'Pairs',
 'Снять подсветку':'Clear highlight',
 'Подсветить тип':'Highlight type',
 'Связан с':'Linked to',
 'Исключить тип':'Exclude type',
 'Включить тип':'Include type',
 'Только эта пара':'Only this pair',
 'Только этот блок':'Only this block',
 'Только этот тип':'Only this type',
 'Для отмены изменений шарнира выберите весь крафт.':'Select Whole vehicle to undo pivot edits.',
 'Полёт':'Fly',
 'К блоку':'To cell',
 'В центр':'Inside',
 'Отсечение':'Clip near',
 'ЛКМ · осмотр':'Left drag · look',
 'ПКМ · сдвиг':'Right drag · pan',
 'Колесо · вперёд / назад':'Wheel · forward / back',
 'WASD · движение':'WASD · move',
 'Q / E · вниз / вверх':'Q / E · down / up',
 'Shift · ускорение':'Shift · speed up',
 'F · к выбранному блоку':'F · go to selected cell',
 'Esc · выйти из полёта':'Esc · leave flight',

 'Фигуры F2':'F2 shapes',
 'Блоки':'Blocks',
 'Трубы':'Pipes',
 'Убрать отражения':'Remove mirroring',
 'Сбросить поворот кубов':'Reset cube rotation',
 'Грузовые кубы':'Weight blocks',
 'Изменения попадут в копию после нажатия «Применить». Отмена очистки сохраняет порядок F2.':'Click Apply to include the changes in the copy. Undo keeps the F2 order.',
 'Можно очистить':'Ready',
 'Лишние отражения':'Extra reflections',
 'Нужно отражение':'Mirror required',
 '3 → 1 отражение':'3 → 1 mirror',
 'С отражением':'Mirrored',
 'Отражения':'Reflections',
 'Исходная r':'Original r',
 'Текущая r':'Current r',
 'После очистки':'After cleanup',
 'r по умолчанию':'Default r',
 'Своя матрица':'Custom matrix',
 'Нет изменений':'Unchanged',
 'Пропущено':'Skipped',
 'Вне выбора':'Excluded',
 'Очищено':'Applied',
 'Применить':'Apply',
 'Отменить очистку':'Undo cleanup',
 'Геометрия изменилась. Очистка отменена.':'Geometry changed. Cleanup canceled.',
 'Цвета показывают состояние блоков. Числа вверху относятся к физическим фигурам.':'Colors show block status. The top row counts physics shapes.',
 'К изменению':'Pending',

 'Нет постройки':'No vehicle',
 'Открыть XML':'Open XML',
 'Сохранить копию':'Save a copy',
 'Выход':'Exit',
 'Постройка':'Vehicle',
 'Весь крафт':'Whole vehicle',
 'Активное тело':'Active body',
 'Выберите файл':'Select a file',
 'Ось':'Axis',
 'X · борта':'X · sides',
 'Нет':'None',
 'Центр':'Center',
 'Автоцентр':'Auto center',
 'Оптимизация':'Optimization',
 'Режим':'Mode',
 'Поиск + доработка':'Search + refine',
 'Глобальный поиск':'Global search',
 'Доработка':'Refine',
 'Профиль':'Preset',
 'Баланс':'Balanced',
 'Симметрия':'Symmetry',
 'Меньше фигур':'Fewer shapes',
 'Быстрый':'Quick',
 'Грузовик':'Truck',
 'Свой':'Custom',
 'Попытки':'Trials',
 'Попыток/тело':'Trials/body',
 'Вес симметрии':'Symmetry weight',
 'Без пары':'Unpaired',
 'Одиночные':'Singles',
 'Точки роста':'Anchors',
 'Выберите ячейку на модели':'Select a cell on the model',
 'Добавить точку':'Add anchor',
 'Папка Stormworks':'Stormworks folder',
 'До':'Before',
 'После':'After',
 'Оболочки':'Hulls',
 'Ячейки':'Cells',
 'Ячейки (авто)':'Cells (auto)',
 'Фигуры':'Shapes',
 'Изменения':'Changes',
 'Асимметрия сетки':'Grid asymmetry',
 'Без оболочки':'No hull',
 'Сверху':'Top',
 'Снизу':'Bottom',
 'Сбоку':'Side',
 'Спереди':'Front',
 'Перетащите XML постройки':'Drop a vehicle XML here',
 'или выберите файл Stormworks':'or click Open XML',
 'Все слои':'All layers',
 'Срез X':'X slice',
 'Срез Y':'Y slice',
 'Срез Z':'Z slice',
 'Готово к работе':'Ready',
 'Сброс':'Reset',
 'Сброс всех':'Reset all',
 '▶ Запустить':'▶ Run',
 '▶ Запустить все':'▶ Run all',
 '■ Остановить':'■ Stop',
 'Инспектор':'Inspector',
 'Щёлкните по фигуре для диагностики':'Click a shape to inspect it',
 'Сделать активным':'Set active body',
 'Изолировать фигуру':'Isolate shape',
 'Общий цвет у пары':'Match pair colors',
 'Распределение':'Distribution',
 'Размер фигур в ячейках':'Shape size in cells',
 'Управление':'Controls',
 'ЛКМ · вращение':'Left drag · rotate',
 'ПКМ · перемещение':'Right drag · pan',
 'Колесо · масштаб':'Scroll · zoom',
 'Щелчок · выбор ячейки':'Click · select cell',
 'Расчётная модель физики F2. Реальное разбиение при спавне может отличаться.':'F2 physics preview. In-game shapes may differ after spawning.',
 'Для просмотра модели нужно включить WebGL 2 в браузере':'Enable WebGL 2 in your browser to view the model',
 'Для просмотра модели включите WebGL 2':'Enable WebGL 2 to view the model',
 'яч.':'cells',
 'Тело':'Body',
 'Фигура':'Shape',
 'Ячеек':'Cells',
 'Вершин':'Vertices',
 'Пара':'Mirror',
 'Сама':'Self',
 'Тип':'Type',
 'Срез':'Cut',
 'Куб':'Cube',
 'Оболочек':'Hulls',
 'из':'of',
 'В режиме «Ячейки» видны также группы без объёма.':'Switch to Cells to see groups with zero volume.',
 'Физика выбранного тела. В режиме «Ячейки» видна исходная сетка.':'Showing the active body. Switch to Cells to see the original grid.',
 'Поиск и сброс действуют на весь крафт. Точки роста действуют только на активное тело.':'Search and reset affect the entire vehicle. Anchors apply only to the active body.',
 'Пропущены тела':'Skipped bodies',
 'Макс.':'Largest',
 'Среднее':'Average',
 'Без отражения':'No mirror',
 'Ошибка запроса':'Request failed',
 'Укажите папку игры':'Select the game folder',
 'Чтение XML...':'Reading XML…',
 'Попытки и Seed должны быть целыми числами':'Trials and seed must be integers',
 'Для точек роста выберите режим доработки':'Choose a mode with refinement to use anchors',
 'Построение физической сетки...':'Building the physics grid…',
 'Поиск':'Search',
 'Остановлено':'Stopped',
 'Сброшено':'Reset',
 'Модель загружена':'Vehicle loaded',
 'Нет тел для оптимизации':'No bodies to optimize',
 'Обработано тел':'Bodies processed',
 'Готово':'Done',
 'Переставлено записей':'Entries reordered',
 'Расчёт прерван':'Calculation interrupted',
 'Остановка...':'Stopping…',
 'Скачивание началось':'Download started',
 'Остановить сервер Shape Studio для всех вкладок? Несохранённые изменения будут потеряны.':'Stop Shape Studio for all tabs? Unsaved changes will be lost.',
 'Сервер остановлен. Вкладку можно закрыть.':'Server stopped. This tab can be closed.',
 'Сервер недоступен. Проверьте окно Shape Studio.':'Server unavailable. Check the Shape Studio window.',
 'Сервер недоступен. Перезапустите Shape Studio.':'Server stopped. Restart Shape Studio.',
 'Выберите папку Stormworks или rom/data/definitions':'Select the Stormworks folder or rom/data/definitions',
 'Ожидается UTF-8 XML Stormworks':'Expected a UTF-8 Stormworks XML file',
 'В XML нет тел постройки':'No vehicle bodies found in the XML',
 'В этом теле нет физических ячеек':'This body has no physics cells',
 'Нет доступных тел.':'No bodies available.',
 'Центр должен быть целым или полуцелым числом':'The center must be a multiple of 0.5',
 'Проверьте параметры поиска':'Check the search settings',
 'Ошибка проверки разбиения':'Partition verification failed',
 'Расчёт уже запущен':'A calculation is already running',
 'Максимальный размер XML 100 МБ':'Maximum XML size is 100 MB'
};

const help={
 releaseLink:['Открыть новый релиз на GitHub.','Open the new release on GitHub.'],
 typeSort:['Нажмите для сортировки по возрастанию, затем по убыванию. Третье нажатие вернёт порядок по допуску и имени.','Click to sort in ascending order, then descending. A third click restores the default order by access and name.'],
 typeSelection:['Сортировка по галочкам. Третье нажатие вернёт порядок по допуску и имени.','Sort by checkbox state. A third click restores the default order by access and name.'],
 unsupportedType:['Для этого типа компонентов снятие отражений не реализовано. Отключение защиты не меняет доступность очистки.','Mirror removal is not implemented for this component type. Disabling safety mode does not enable cleanup.'],
 missingType:['Определение компонента не найдено. Без него нельзя проверить форму и расположение портов при снятии отражения.','The component definition is missing. Shape Studio cannot verify the shape and port positions after removing a mirror.'],
 blockLayers:['Матрица XML применяется к форме блока или базовой модели оборудования из папки игры. Непрозрачные ячейки показывают расчётную коллизию. При срезе видны только ячейки.','The XML matrix transforms the block shape or the base equipment mesh from the game folder. Solid cells show the estimated collision. Slices show cells only.'],
 fallback:['Показывать неизвестные компоненты красными полупрозрачными кубами в точках vp. Метки не участвуют в F2 и очистке. Расчёт остальных фигур приблизительный.','Show unknown components as translucent red cubes at their vp coordinates. Markers are excluded from F2 and cleanup. Other shapes are estimates.'],
 locateCell:['Показать ячейку и открыть её свойства.','Focus the cell and show its properties.'],
 logTab:['Развернуть или свернуть журнал. Потяните границы панелей, чтобы изменить их размер. Двойной щелчок сбрасывает размер.','Expand or collapse the log. Drag panel borders to resize them. Double-click to reset the size.'],
 logLevel:['Фильтр по уровню события.','Filter by event level.'],
 logSearch:['Поиск по тексту, ID тела или координатам.','Find text, a body ID or coordinates.'],
 logSave:['Сохранить видимые записи в текстовый файл.','Save visible entries to a text file.'],
 logClear:['Удалить все записи журнала за этот сеанс.','Clear all log entries for this session.'],
 safety:['По умолчанию шарниры заблокированы. Для обработки нужны обе половины в режиме «Весь крафт».','Pivots are locked by default. Select Whole vehicle to include both halves.'],
 filterTypes:['Ограничить обработку по типам. Список относится к выбранным телам.','Filter the component types in the selected bodies.'],
 clearScope:['Вернуться ко всем разрешённым типам и снять подсветку.','Return to all enabled types and clear the highlight.'],
 fly:['Свободная камера без столкновений. ЛКМ для осмотра, F для перехода к выбранной ячейке. Esc вернёт прежний ракурс.','Fly through walls. Left drag to look around. F approaches the selected cell. Esc restores the previous view.'],
 jump:['Подлететь к выбранной ячейке с текущего направления. Клавиша F.','Approach the selected cell along the current viewing direction. Shortcut F.'],
 inside:['Переместить камеру в центр габаритов постройки. Камера может оказаться внутри сплошного блока.','Move to the center of the vehicle bounds. This may place the camera inside a solid block.'],
 near:['Скрыть всё ближе указанного расстояния от камеры в ячейках. Ноль возвращает обычную видимость.','Hide geometry closer than this distance from the camera in cells. Zero restores normal visibility.'],
 flightKeys:['WASD для полёта, Q вниз, E вверх. Удерживайте Shift для ускорения. Esc вернёт прежний вид.','Fly with WASD, Q down, E up. Hold Shift to speed up. Esc restores the previous view.'],

 transform:['t хранит оси отражения. X = 1, Y = 2, Z = 4. Значения складываются. Для t = 0 отражений нет.','Mirror flags use X = 1, Y = 2 and Z = 4. Add the values to get t. Zero means no mirrors.'],
 matrix:['Строки матрицы r в порядке XML, без применения флагов t. Если r отсутствует, показана матрица по умолчанию.','Matrix r in XML row order, before applying t. If r is absent, the default matrix is shown.'],
 reflections:['Число отражённых осей в порядке матриц ниже. Текущая матрица сохраняется в копии. Для сохранения изменений нажмите «Применить».','Number of mirrored axes in the order shown below. The copy uses the current matrix until you apply the preview.'],

 physics:['Оптимизировать порядок компонентов для разбиения F2.','Optimize component order for F2 shapes.'],
 blocks:['Проверить повороты и отражения. Для проверки одного тела снимите «Весь крафт».','Inspect rotations and mirrors. Clear Whole vehicle to inspect one body.'],
 unmirror:['Заменить отражения поворотом с сохранением формы и окраски. Для пирамид 1×2×4 убираются только пары отражений.','Replace mirrors with rotations while keeping geometry and paint. Only pairs of mirrors can be removed from 1×2×4 pyramids.'],
 cubes:['Установить единичную матрицу на обычных кубах. Цвета останутся на тех же сторонах.','Set standard cubes to the identity rotation. Face colors stay on the same sides.'],
 signs:['При снятии отражения сохранить направление индикатора и оба рисунка 9×9.','Keep the indicator facing and both 9×9 images when removing mirrors.'],
 pipes:['Убрать отражения у обычных и закрытых труб, сохранив положение и направление портов и цвета граней.','Remove mirrors from exposed and enclosed pipes while preserving port positions, directions and face colors.'],
 weightBlocks:['Применить выбранные операции и к грузовым кубам.','Include weight blocks in the selected operations.'],
 legend:['Цвета относятся к компонентам. Свои матрицы и блоки с неизвестной разметкой пропускаются.','Colors represent components. Custom matrices and unknown layouts are skipped.'],
 applyBlocks:['Применить к показанным телам в памяти и проверить физические ячейки. Для записи нажмите «Сохранить копию».','Apply to displayed bodies in memory and verify physics cells. Use Save a copy to write the XML.'],
 undoBlocks:['Вернуть исходные повороты, флаги и окраску показанных тел. Порядок компонентов сохраняется.','Restore the original rotations, flags and paint of displayed bodies. Keep the current component order.'],

 github:['Открыть репозиторий на GitHub.','Open the repository on GitHub.'],
 license:['Открыть текст GNU Affero General Public License версии 3 на сайте GNU.','Read the GNU Affero General Public License version 3 on the GNU website.'],
 language:['Язык интерфейса сохраняется на этом компьютере.','The interface language is saved on this computer.'],
 filename:['Открытая постройка. Исходный файл остаётся без изменений.','Current vehicle. The source file stays unchanged.'],
 open:['Открыть XML из папки vehicles. Перед сменой постройки сохраните результат.','Load a vehicle XML. Save your changes before opening another vehicle.'],
 save:['Скачать XML со всеми изменениями. Переключатель «До» на сохранение не влияет.','Download the XML with all changes. The Before view does not affect the saved file.'],
 exit:['Остановить сервер для всех вкладок. Сначала сохраните копию.','Stop the server for all tabs. Save a copy first.'],
 whole:['Показать все тела. Поиск и сброс применяются ко всей постройке. Счётчик показывает число загруженных тел из общего числа.','Show all bodies and apply search and reset to the whole vehicle. The counter shows loaded bodies out of the total.'],
 body:['Номер тела в XML и число компонентов. Выбор задаёт тело для точек роста и очищает прежние точки.','XML body ID and component count. Switching the active body clears its anchors.'],
 axis:['Ось, перпендикулярная плоскости симметрии. Обычно X для левого и правого бортов. «Нет» отключает поиск пар.','Axis perpendicular to the mirror plane. Use X for left and right sides on most vehicles. None disables mirror matching.'],
 center:['Координата плоскости в ячейках. Например, 2,5 проходит между слоями 2 и 3. Для ручного ввода отключите автоцентр.','Mirror plane in grid units. For example, 2.5 lies between layers 2 and 3. Turn off auto center to edit it.'],
 auto:['Подобрать плоскость с наибольшим совпадением ячеек и срезов вблизи центра.','Find a plane near the center that matches the most cells and cuts.'],
 mode:['Поиск меняет общий порядок блоков. Доработка улучшает его локально. Совмещённый режим тратит четверть попыток на поиск.','Search reorders blocks across the body. Refine makes local changes. Combined mode spends a quarter of the trials on search.'],
 preset:['Профиль задаёт число попыток и веса. Для пробного запуска выберите «Быстрый».','Presets set the trial count and weights. Choose Quick for a short run.'],
 trials:['Число попыток на каждое тело, от 1 до 100 000. Больше попыток увеличивает время поиска.','Trials per body, from 1 to 100,000. More trials take longer.'],
 seed:['Начальное число генератора. Для повтора нужны тот же XML, порядок блоков и настройки. Измените Seed для другого варианта.','Random seed. Reuse it with the same XML, block order and settings to repeat a run. Change it to try a different sequence.'],
 weight:['Штраф за долю ячеек без симметричной фигуры. Увеличьте, если совпадение бортов важнее числа фигур.','Penalty for the share of cells without a matching shape. Increase it to favor symmetry over fewer shapes.'],
 unpaired:['Штраф за каждую фигуру без зеркальной пары при доработке. Для поиска пар выберите ось.','Refinement penalty for each shape without a mirror. Choose an axis to enable matching.'],
 single:['Штраф при доработке за каждую фигуру размером в одну ячейку.','Refinement penalty for each shape containing a single cell.'],
 anchors:['Доработка начинает с выбранных компонентов. Нажмите на координаты, чтобы убрать точку.','Refinement prioritizes the selected components. Click coordinates to remove an anchor.'],
 add:['Выберите доступный блок активного тела в режиме с доработкой. Для одного компонента можно задать одну точку.','Select a movable block on the active body in a mode with refinement. Each component accepts one anchor.'],
 folder:['Выберите папку игры или rom/data/definitions. Описания компонентов нужны для расчёта физической сетки.','Select the game folder or rom/data/definitions. Component definitions determine the physics grid.'],
 count:['Число расчётных физических фигур. Рядом показано изменение относительно исходного XML.','Estimated physics shape count. The change is relative to the original XML.'],
 bad:['Фигуры, для которых нет точного отражения всей группы ячеек.','Shapes without an exact mirror of their full set of cells.'],
 alone:['Фигуры, состоящие из одной физической ячейки.','Shapes consisting of a single physics cell.'],
 ratio:['Доля всех ячеек, входящих в фигуры с точным отражением. Фигура, совпадающая со своим отражением, тоже учитывается.','Share of cells in exactly mirrored shapes. Self-symmetric shapes count too.'],
 before:['Показать исходное разбиение без отмены изменений.','Preview the original shapes without undoing changes.'],
 after:['Показать разбиение для текущего порядка блоков. В копии XML сохранится этот порядок.','Show the current result used for export.'],
 geometry:['Оболочки показывают объём фигур. Ячейки показывают сетку. При срезах и некоторых фильтрах сетка включается автоматически.','Hulls show shape volumes. Cells show the grid. Slices and some filters automatically switch to cells.'],
 paint:['Выберите раскраску. Красным выделены фигуры или ячейки, подходящие под фильтр. «Изменения» сравнивает состав фигур до и после.','Choose a color mode. Diagnostic filters highlight matches in red. Changes compares shape membership before and after.'],
 camera:['Выберите ракурс. Вращайте модель левой кнопкой мыши, перемещайте правой.','Choose a view. Drag with the left button to rotate or the right button to pan.'],
 fit:['Вернуть модель в центр и сбросить масштаб.','Recenter the model and reset zoom.'],
 slice:['Выберите ось, чтобы оставить один слой. «Все слои» вернёт полный вид.','Choose an axis to isolate a layer. All layers restores the full view.'],
 layer:['Координата видимого слоя по выбранной оси.','Coordinate of the visible layer along the selected axis.'],
 info:['Размеры сетки X × Y × Z и число физических ячеек.','Grid dimensions X × Y × Z and total physics cells.'],
 run:['Запустить поиск с текущими настройками. Повторный запуск продолжает с текущего порядка. Остановка сохраняет найденный результат.','Run with the current settings. Each run starts from the current order. Stop keeps the result found so far.'],
 reset:['Вернуть исходный порядок блоков и убрать точки роста. При включённом «Весь крафт» сбросятся все тела.','Restore the original block order and clear anchors. Whole vehicle resets every body.'],
 progress:['Общее число выполненных попыток по всем обрабатываемым телам.','Total trials completed across the bodies being optimized.'],
 detail:['Выберите ячейку, чтобы увидеть компонент, номер фигуры, границы и зеркальную пару.','Select a cell to inspect its component, shape ID, bounds and mirror.'],
 activate:['Сделать тело выбранной ячейки активным. Прежние точки роста будут удалены.','Activate the body containing the selected cell. This clears existing anchors.'],
 solo:['Оставить на экране только выбранную фигуру.','Hide all shapes except the selected one.'],
 paired:['Окрашивать одинаково фигуры с точным зеркальным совпадением. Выберите ось и режим «Фигуры».','Use matching colors for exact mirror pairs. Select an axis and the Shapes color mode.'],
 hist:['Слева размер в ячейках, справа количество фигур. «Без отражения» считает ячейки без зеркального совпадения в сетке.','Left shows size in cells, right shows the shape count. No mirror counts cells without a reflected grid match.'],
 controls:['Приближайте колёсиком. Короткий щелчок выбирает ячейку для инспектора.','Use the wheel to zoom. Click a cell to inspect it.'],
 note:['Разбиение рассчитано по XML. Для проверки сравните с F2 после спавна в игре.','Shapes are estimated from XML. Compare with F2 after spawning in game.'],
 'Тело':['Идентификатор тела из XML.','Body ID from the XML.'],
 'X, Y, Z':['Координаты выбранной ячейки.','Selected cell coordinates.'],
 'Фигура':['Номер фигуры в текущем разбиении.','Shape ID in the current partition.'],
 'Ячеек':['Сколько физических ячеек объединено в фигуру.','Number of physics cells in this shape.'],
 'Вершин':['Число вершин объёмной оболочки. Ноль означает, что оболочка не построена.','Vertex count of the hull. Zero means no hull was built.'],
 bounds:['Минимальная и максимальная координаты ячеек фигуры по этой оси.','Minimum and maximum cell coordinates along this axis.'],
 'Пара':['Номер отражённой фигуры. «Сама» означает совпадение с собственным отражением.','Mirrored shape ID. Self means the shape matches its own reflection.'],
 'Тип':['Форма выбранной ячейки до объединения в фигуру.','Selected cell geometry before merging.']
};

const lang=()=>document.documentElement.lang;
function t(text){
 return lang()==='en' ? english[text]??text : text;
}
function diagnostic(text){
 if(lang()==='en'){
  for(const [ru,en] of Object.entries(english)){
   if(ru.length>12)text=text.replaceAll(ru,en);
  }
  return text;
 }
 return text.replace('Missing definition: ','Нет определения ').replace(' at (',' в (').replace('Overlapping or out of range voxel','Пересечение или выход за границы сетки')
  .replace(', component ',', компонент ').replace('Deformed slope','Деформированный скат')
  .replace('Missing anchor or fixed equipment at anchor','Точка роста отсутствует или попала на неподвижный компонент')
  .replace('Incomplete partition','Неполное разбиение').replace('Expected closing component tag','Нет закрывающего тега компонента')
  .replace('Not a permutation','Нарушен порядок компонентов').replace('Component verification failed','Ошибка проверки компонентов');
}

const staticLabels=[];
const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
while(walker.nextNode()){
 const node=walker.currentNode,ru=node.data.trim();
 if(Object.hasOwn(english,ru))staticLabels.push([node,node.data,ru]);
}
function translateLabels(){
 for(const [node,original,ru] of staticLabels){
  if(node.isConnected)node.data=original.replace(ru,t(ru));
 }
}

const tooltip=document.createElement('div');
tooltip.id='hint';
tooltip.role='tooltip';
tooltip.hidden=true;
document.body.append(tooltip);
for(const id of Object.keys(help)){
 const el=document.getElementById(id);
 if(el)(el.closest('label')||el).dataset.help=id;
}
for(const [i,id] of ['whole','mode','anchors','detail','hist','controls'].entries()){
 document.querySelectorAll('.cap')[i].dataset.help=id;
}
for(const [i,id] of ['before','after'].entries())document.querySelectorAll('#compare button')[i].dataset.help=id;
for(const [id,key] of Object.entries({path:'folder',pos:'layer',status:'progress',empty:'open'}))
 document.getElementById(id).dataset.help=key;

let timer,owner,dismissed,tabFocus=false;
const openSelect=CSS.supports('selector(select:open)')?()=>document.querySelector('select:open'):()=>false;
function hideHelp(){
 clearTimeout(timer);
 tooltip.hidden=true;
 if(owner)owner.removeAttribute('aria-describedby');
 owner=null;
}
function showHelp(e){
 const el=e.target.closest?.('[data-help]')||null;
 if(e.type==='focusin'){
  if(!tabFocus)return;
  tabFocus=false;
 }else if(e.buttons||(el&&el===dismissed))return;
 dismissed=null;
 if(owner===el)return;
 hideHelp();
 if(!el)return;
 owner=el;
 timer=setTimeout(()=>{
  if(!el.isConnected||openSelect())return hideHelp();
  const host=el.closest('dialog[open]')||document.body;
  if(tooltip.parentNode!==host)host.append(tooltip);
  tooltip.textContent=help[el.dataset.help][lang()==='en'?1:0];
  tooltip.hidden=false;
  el.setAttribute('aria-describedby','hint');
  const r=el.getBoundingClientRect(),h=tooltip.offsetHeight;
  tooltip.style.left=Math.max(8,Math.min(innerWidth-tooltip.offsetWidth-8,r.left))+'px';
  tooltip.style.top=(r.bottom+h+12<innerHeight?r.bottom+7:Math.max(8,r.top-h-7))+'px';
 },e.type==='focusin'?350:700);
}
function dismissHelp(e){
 tabFocus=e.type==='keydown'&&e.key==='Tab';
 dismissed=e.target.closest?.('[data-help]')||null;
 hideHelp();
}
document.addEventListener('pointermove',showHelp);
document.addEventListener('focusin',showHelp);
for(const name of ['pointerdown','keydown','click','change'])document.addEventListener(name,dismissHelp,true);
for(const name of ['scroll','focusout'])document.addEventListener(name,hideHelp,true);
document.addEventListener('close',hideHelp,true);
window.addEventListener('blur',hideHelp);
document.documentElement.addEventListener('pointerleave',hideHelp);
translateLabels();
