# Peripheral Battery — интеграция GNOME

Модификация [AreYouLowBattery](https://github.com/ryan-mant/AreYouLowBattery) с поддержкой AJAZZ и AULA F75 через USB-приёмники 2,4 ГГц. Интерфейс работает в панели GNOME, бэкенд не требует PySide6.

## Проверенное окружение

- Ubuntu 26.04, GNOME Shell 50.1, Wayland.
- AJAZZ: USB ID a8a5:2255.
- AULA F75: USB ID 3554:fa09.
- Интервал опроса 300 секунд, обновление интерфейса 10 секунд.
- Предыдущий практический замер бэкенда: 17,2 МиБ PSS, 0% CPU в простое на момент измерения. Память GNOME Shell не включена.

## Установка (тестовая версия)

Необходимы Git, Python 3.10+ с venv, GNOME Shell, systemd и доступ sudo. На Ubuntu при отсутствии venv установите пакет python3-venv.

```bash
mkdir -p ~/projects
git clone -b feature/gnome-release-prep https://github.com/mirnyGraf/AreYouLowBattery.git ~/projects/AreYouLowBattery
cd ~/projects/AreYouLowBattery
bash install.sh
```

Если оригинальная служба AreYouLowBattery включена, остановите её перед установкой, чтобы исключить двойной опрос. После установки запустите «Мониторинг заряда устройств» в меню приложений. При необходимости переподключите USB-приёмники или перезайдите в сеанс GNOME.

```bash
systemctl --user start peripheral-battery.service
gnome-extensions enable peripheral-battery@local
```

Автозапуск намеренно не включается. Остановка: `systemctl --user stop peripheral-battery.service`. Удаление интеграции: `bash uninstall.sh` (исходники и кеш сохраняются).

## Ограничения

Показания AULA экспериментальные, особенно при неполном заряде; состояние зарядки клавиатуры не подтверждено. Показания мыши могут колебаться; фильтрация не повышает физическую точность. Задержка отображения нового состояния до следующего опроса и обновления панели. AULA KeyGuard снижает, но не исключает риск зависания клавиш при конфигурационном обмене. Если это происходит, остановите службу. Правила udev предоставляют активному пользователю доступ к HID-интерфейсам указанных устройств, включая отчёты клавиатуры. Не запускайте параллельно конфигураторы и другие мониторы.

Установщик ещё требует проверки на чистой системе. Проект не является официальной утилитой производителей.

## Авторы и лицензия

Оригинальный проект — [ryan-mant/AreYouLowBattery](https://github.com/ryan-mant/AreYouLowBattery). Драйвер клавиатуры — [bakiakyol/aula-f75-hub](https://github.com/bakiakyol/aula-f75-hub), версия закреплена в aula-driver-version.txt. Сохраняются исходные лицензии MIT.
