# Лабораторная работа 4

ОС: Ubuntu 22.04 LTS

## Состав

- `docker-compose.yml` - Grafana, Prometheus, Postgres, SQL Exporter.
- `scanner.py` - запуск CdxGen, запуск osv-scanner и запись результатов в БД.
- `db/init.sql` - схема БД.
- `scripts/install_node_exporter.sh` - установка Node Exporter на Linux-хост.
- `scripts/install_tools.sh` - установка CdxGen, osv-scanner и Python-зависимостей.
- `scripts/run_scans_loop.sh` - запуск сканирования каждые 5 минут.

## Запуск

Работу нужно запускать на Ubuntu 22.04 LTS. Если текущая WSL отличается от 22.04,
Node Exporter и `scanner.py` нужно выполнять на отдельной Ubuntu 22.04 VM/WSL,
иначе в БД и отчёте будет записана другая ОС.

```bash
cd /home/sergey/lab4
docker compose up -d
```

Node Exporter должен быть установлен на Linux-дистрибутиве, а не в Docker:

```bash
sudo bash scripts/install_node_exporter.sh
```

Инструменты для сканирования:

```bash
bash scripts/install_tools.sh
```

Один ручной прогон:

```bash
python3 scanner.py
```

Периодический запуск раз в 5 минут:

```bash
bash scripts/run_scans_loop.sh
```

Вариант через systemd timer:

```bash
sudo bash scripts/install_scanner_timer.sh
```

Адреса:

- Grafana: `http://localhost:3000`, логин `admin`, пароль `admin`
- Prometheus: `http://localhost:9090`
- SQL Exporter metrics: `http://localhost:9399/metrics`
- Node Exporter metrics: `http://localhost:9100/metrics`

Dashboard в Grafana: `Lab4 / Lab4 Vulnerability Monitoring`.

## Алерты

Правила находятся в `configs/prometheus/alerts.yml`.

- Нет данных CdxGen больше 30 минут.
- Нет данных OSV больше 30 минут.
- Есть 1 Critical, 3 High, 5 Medium или 10 уязвимостей ниже Medium.

Prometheus проверяет правила каждую минуту.
