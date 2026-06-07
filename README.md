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

Целевой Linux-дистрибутив поднимается отдельным Docker-контейнером `ubuntu_target`
на базе Ubuntu 22.04 LTS. В нём установлены Node Exporter, CdxGen, osv-scanner
и скрипт периодического сканирования.

```bash
cd /home/sergey/lab4
docker compose up -d
```

Сканирование CdxGen и OSV запускается внутри `ubuntu_target` каждые 5 минут.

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
