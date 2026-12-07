# ELK-Lab
# ELK Log Monitoring Lab

A hands-on centralized logging setup built with Docker Compose. A sample API writes logs, Filebeat ships them, Logstash parses them, Elasticsearch stores them, and Kibana is used to search, visualise and alert on them.

I built this to learn ELK from a Support / SRE / DevOps point of view: not just getting it running, but breaking it on purpose and fixing it.

## Architecture

```mermaid
flowchart LR
    A[log-generator<br/>sample API logs] -->|/logs/api.log| B[Filebeat]
    B -->|port 5044| C[Logstash<br/>grok + date]
    C --> D[(Elasticsearch<br/>api-logs-YYYY.MM.dd)]
    D --> E[Kibana<br/>Discover / Dashboard / Alerts]
```

| Component | Role in this lab |
|-----------|------------------|
| **log-generator** | Python script that writes fake API logs (200 / 4xx / 5xx, random latency) |
| **Filebeat** | Reads `/logs/*.log`, adds `app` / `env` tags and host metadata, ships to Logstash |
| **Logstash** | Parses each line with `grok`, sets the real `@timestamp` with `date`, writes to Elasticsearch |
| **Elasticsearch** | Single node, security enabled, stores logs in daily `api-logs-*` indices |
| **Kibana** | Search with KQL, dashboards, alert rules |

Sample log line:

```
2026-12-07T08:11:18Z INFO orders /api/orders 200 371ms user=517
```

After Logstash it becomes structured fields: `level`, `service`, `endpoint`, `status`, `response_time_ms`, `user_id`.

## Run it

Requirements: Docker + Docker Compose, about 4 GB free RAM.

```bash
# Linux only: Elasticsearch needs this
sudo sysctl -w vm.max_map_count=262144

cp .env.example .env        # then edit the passwords
docker compose up -d
docker compose ps
```

Kibana takes a few minutes on first start: http://localhost:5601 (user `elastic`, password from `.env`).

In Kibana create a data view: `api-logs-*`, timestamp field `@timestamp`.

Handy commands:

```bash
docker compose stop        # pause, keeps data
docker compose start       # resume
docker compose down -v     # delete everything, fresh start

# simulate an error spike
docker compose exec log-generator touch /logs/SPIKE
docker compose exec log-generator rm /logs/SPIKE
```

## What I did

- Built the full pipeline with Docker Compose (Elasticsearch, Kibana, Logstash, Filebeat, log generator)
- Wrote a grok pattern to turn raw log lines into structured fields
- Searched logs in Kibana Discover with KQL (`and` / `or` / `not`, brackets, wildcards, number ranges)
- Built an error dashboard with four panels: total 5xx errors, errors over time, errors by service, top failing endpoints
- Used `.keyword` fields for grouping, and numeric fields for ranges and counts
- Used Dev Tools to inspect the cluster: `_cluster/health`, `_cat/indices`, `_cat/shards`, `_search`, `_count`, `_mapping`
- Tuned memory for a low-RAM laptop (Elasticsearch heap 512 MB, Logstash heap 256 MB)

## Things I broke and fixed

| Scenario | What I saw | What I learned |
|----------|------------|----------------|
| Elasticsearch `unhealthy` after restart | Kibana, Logstash, Filebeat stayed in `Created` state | Other services wait for Elasticsearch to be healthy. Once ES recovers, `docker compose up -d` starts the rest |
| Cluster **yellow** | 1 unassigned shard | On a single node a replica has no other node to live on. Primary is fine, data is safe. Set replicas to 0 to get green on a lab |
| Wrong `paths` in `filebeat.yml` | No new logs in Kibana, but `filebeat test config` said OK | Filebeat does not error on a path that matches nothing. Check that data is arriving, not only that the config is valid |
| Elasticsearch stopped | Kibana stuck in a loading loop, curl on port 9200 refused | Kibana stores everything in Elasticsearch. When Kibana will not load, check Elasticsearch first |

## Troubleshooting order I use

When logs are missing in Kibana, follow the path of the data:

1. Is the app writing logs? (`tail` the file)
2. Is Filebeat reading the right path? (`filebeat test config`, `filebeat test output`, Filebeat logs)
3. Is Logstash receiving and parsing them? (Logstash logs, `tags: _grokparsefailure`)
4. Did the index get created? (`GET _cat/indices?v`)
5. Is Elasticsearch healthy and is the disk OK? (`_cluster/health`, `_cat/allocation?v`)
6. Does the Kibana data view match the index name?
7. Is the time range wide enough?

## In progress

- [ ] Break grok on purpose (`_grokparsefailure`) and fix it
- [ ] Alert rule: 5xx count above threshold in 5 minutes, test with the SPIKE flag
- [ ] ILM policy and index template (retention, replicas)
- [ ] Collect Kubernetes pod logs with a Filebeat DaemonSet
- [ ] Screenshots of dashboards and alerts

## Screenshots

<!-- Add images to a /screenshots folder and link them here -->
- Error dashboard: `screenshots/error-dashboard.png`
- Discover with KQL: `screenshots/discover-kql.png`

## Notes

- This is a **learning lab**. HTTP TLS is turned off on Elasticsearch to keep setup simple. In production, keep TLS on, use proper roles and secrets management.
- Passwords live in `.env`, which is git-ignored. Use `.env.example` as the template.
