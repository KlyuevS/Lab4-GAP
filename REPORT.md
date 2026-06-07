# Отчёт

## Задача 1

Для базового мониторинга используются:

- Grafana в Docker для визуализации.
- Prometheus в Docker для сбора метрик.
- Node Exporter на Linux-хосте Ubuntu 22.04 LTS для метрик ОС.

Команды развёртывания:

```bash
docker compose up -d
sudo bash scripts/install_node_exporter.sh
```

Prometheus собирает метрики Node Exporter с `host.docker.internal:9100`, а Grafana получает данные из Prometheus. Dashboard автоматически добавляется через provisioning.

Сложность: Node Exporter по заданию нельзя разворачивать в Docker. Решение: он устанавливается как systemd-сервис на Linux-хост Ubuntu 22.04, а Prometheus из Docker обращается к хосту через `host.docker.internal`.

Скриншоты для отчёта:

- `docker compose ps` с запущенными Grafana, Prometheus, Postgres, SQL Exporter.
- Страница Prometheus Targets.
- Dashboard Grafana `Lab4 Vulnerability Monitoring`.

## Задача 2

Для инвентаризации ОС используется CdxGen:

```bash
cdxgen -t os -o results/cdxgen_<time>.json --spec-version 1.5
```

Скрипт `scanner.py` парсит CycloneDX SBOM и записывает данные в Postgres. БД хранит:

- уникальный идентификатор ассета из `/etc/machine-id`;
- сведения об ОС;
- запуски сканирования;
- список найденного ПО;
- время сбора информации.

SQL Exporter читает представления `latest_os_info` и `current_package_count`, после чего Prometheus получает метрики:

- `lab4_os_last_info`;
- `lab4_installed_packages`;
- `lab4_cdxgen_last_scan_timestamp_seconds`.

Сканирование запускается каждые 5 минут:

```bash
sudo bash scripts/install_scanner_timer.sh
```

## Задача 3

Для поиска уязвимостей используется `osv-scanner` по CycloneDX SBOM:

```bash
osv-scanner -L results/cdxgen_<time>.json --format json
```

Результаты записываются в таблицы `vulnerabilities` и `package_vulnerabilities`. БД отражает:

- идентификаторы уязвимостей;
- описание, ссылку и критичность;
- ПО, где найдена уязвимость;
- время нахождения уязвимости.

SQL Exporter отдаёт метрики:

- `lab4_current_vulnerability_info`;
- `lab4_vulnerabilities_by_severity`;
- `lab4_osv_last_scan_timestamp_seconds`.

В Grafana добавлены:

- таблица актуальных уязвимостей на ассете;
- временной график количества уязвимостей по уровню критичности.

## Задача 4

Алерты настроены в Prometheus в файле `configs/prometheus/alerts.yml`.

Проверка выполняется каждую минуту:

- если CdxGen-данные не поступали более 30 минут;
- если OSV-данные не поступали более 30 минут;
- если найдена 1 Critical, 3 High, 5 Medium или 10 уязвимостей ниже Medium.

Отправка в почту или мессенджеры не настраивалась, потому что по заданию она не требуется.
