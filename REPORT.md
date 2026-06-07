# Отчёт

## Задача 1

Для базового мониторинга используются:

- Grafana в Docker для визуализации.
- Prometheus в Docker для сбора метрик.
- Ubuntu 22.04 LTS в Docker как целевая система.
- Node Exporter внутри контейнера Ubuntu 22.04 LTS для метрик целевой ОС.

Команды развёртывания:

```bash
docker compose up -d
```

Prometheus собирает метрики Node Exporter с `ubuntu_target:9100`, а Grafana получает данные из Prometheus. Dashboard автоматически добавляется через provisioning.

Сложность: текущая WSL отличается от Ubuntu 22.04. Решение: целевой ассет вынесен в отдельный контейнер `ubuntu_target` на базе `ubuntu:22.04`, всё ПО для сканирования и Node Exporter устанавливается внутри этого контейнера.

Скриншоты для отчёта:

- `docker compose ps` с запущенными Grafana, Prometheus, Postgres, SQL Exporter.
- Страница Prometheus Targets.
- Dashboard Grafana `Lab4 Vulnerability Monitoring`.

## Задача 2

Для инвентаризации ОС используется CdxGen:

```bash
cdxgen -t os -o results/cdxgen_<time>.cdx.json --spec-version 1.5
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

Сканирование запускается внутри контейнера `ubuntu_target` каждые 5 минут.

В текущем прогоне получено: Ubuntu 22.04.5 LTS, `amd64`, 301 компонент в CycloneDX SBOM.

## Задача 3

Для поиска уязвимостей используется `osv-scanner` по CycloneDX SBOM:

```bash
osv-scanner --sbom results/cdxgen_<time>.cdx.json --format json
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

В текущем прогоне OSV найдено 14 уязвимостей: 4 High, 4 Moderate, 1 Low и 5 Unknown.

## Задача 4

Алерты настроены в Prometheus в файле `configs/prometheus/alerts.yml`.

Проверка выполняется каждую минуту:

- если CdxGen-данные не поступали более 30 минут;
- если OSV-данные не поступали более 30 минут;
- если найдена 1 Critical, 3 High, 5 Medium или 10 уязвимостей ниже Medium.

Отправка в почту или мессенджеры не настраивалась, потому что по заданию она не требуется.
