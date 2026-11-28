# 企业内网服务健康巡检系统（Django 笔试题 · 方案 C）

用 Django + Celery 实现内网服务巡检的笔试题：多表模型、CRUD、按需健康检查、Token 定时轮换加密、每日健康率统计、请求耗时中间件。

## 功能对照

| 题目要求 | 实现位置 |
| --- | --- |
| 服务 / 环境 / 负责团队 多表模型 | `patrol/models.py` |
| 模型增删改查接口 | `patrol/views.py`、`patrol/urls.py` |
| 按需触发服务健康检查 | `patrol/probes.py`、`/api/services/{id}/check/` |
| 每 8 小时随机重置 Token 并加密记录 | `patrol/tasks.py::rotate_service_tokens` |
| 每天 00:00 按环境 × 团队统计近 24 小时健康率 | `patrol/tasks.py::daily_health_stats` |
| 统计请求耗时的中间件 | `common/middleware.py` |

## 技术栈

Python 3.12 / Django 5.2 / DRF / Celery 5 + Redis / requests / cryptography（Fernet）/ SQLite

## 快速开始

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# 把输出填入 .env 的 FIELD_ENCRYPTION_KEY

python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

打开 <http://127.0.0.1:8000/api/> 查看接口索引。

启动 Celery（需要 Redis）：

```bash
celery -A config worker -l info
celery -A config beat -l info
```

## 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET/POST | `/api/teams/` | 团队 |
| GET/PUT/PATCH/DELETE | `/api/teams/{id}/` | 团队详情 |
| GET/POST | `/api/services/` | 服务（支持 `?env=` `?team=`） |
| GET/PUT/PATCH/DELETE | `/api/services/{id}/` | 服务详情（`token` 仅写入） |
| POST | `/api/services/{id}/check/` | 按需巡检，结果落库 |
| GET | `/api/services/{id}/results/` | 历史巡检记录 |
| GET | `/api/health-stats/` | 健康率统计查询 |

```bash
curl -X POST "http://127.0.0.1:8000/api/services/1/check/?timeout=3"
```

返回：

```json
{"id": 37, "service": 1, "checked_at": "2026-11-28T13:00:23+08:00",
 "success": false, "status_code": null, "latency_ms": 2013.32,
 "error": "timeout", "health_url": "http://127.0.0.1:8000/api/health/"}
```

## 设计要点

### 补充了巡检明细表（本题核心差异）

题目要求统计「近 24 小时健康率」，但没有说明巡检记录从哪来。因此增加了 `CheckResult` 明细表，每次检查写一条；并按需触发之外再加一个 `patrol_all_services` 每 10 分钟全量巡检，否则只有手动触发时数据过于稀疏，健康率没有意义。

### 健康率口径

以任务执行时刻为终点向前回溯 24 小时：`成功次数 / 总巡检次数`，`total=0` 时记 0，不做除法，避免除零。

### Token 安全

巡检 Token Fernet 加密后存 `encrypted_token`，序列化器 `token` 为 `write_only`，响应只返回 `has_token`。请求时解密后放入 `X-Patrol-Token` 头；解密失败不阻塞巡检。

### 定时任务

| 任务 | 频率 |
| --- | --- |
| `rotate_service_tokens` | 每 8 小时 |
| `patrol_all_services` | 每 10 分钟 |
| `daily_health_stats` | 每天 00:00 |

时区统一为 `Asia/Shanghai`，避免 0 点任务在 08:00 执行。

### 统计幂等

`DailyHealthStat` 唯一约束 `(stat_date, service)`，任务用 `update_or_create`，重跑不产生重复行。

## 测试

```bash
python manage.py test
```

覆盖健康率计算（3 成功 / 1 失败 = 0.75）、零总量不报错、统计幂等、Token 加密落库。

## 已知取舍

全量巡检是串行 HTTP 请求，服务数量大时应改为线程池或异步，并配合限流。真实内网服务在笔试环境不可达，演示数据指向本地端口，失败结果同样会落库。

## 推送到 GitHub

```bash
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git branch -M main
git push -u origin main
```
