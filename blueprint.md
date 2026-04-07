# Adaptive News Feed Recommender (MIND) for 2025–2026  
Production-style portfolio project: Retrieval + Ranking + Diversity + Contextual Bandits (local Docker Compose)

## Executive summary

This report specifies an end-to-end, production-grade “Adaptive News Feed Recommender” portfolio project that: (a) ingests recommendation logs, (b) builds a two-stage funnel (candidate generation → learning-to-rank), (c) adds deterministic diversity re-ranking, and (d) layers on contextual bandits with correct propensity logging and offline policy evaluation. It is designed to be implemented locally using Docker Compose, while matching 2025–2026 industry expectations around modularity, reproducibility, real-time-ish serving, experiment discipline, and observability. citeturn13view0turn11view0turn14search0turn6search3turn16search0

This project uses the MIND dataset for offline training and replay, and implements a MINDSim-inspired interactive simulator (a faithful replica of the full MINDSim model is research-level; this plan implements a practical “MINDSim-style” environment usable for contextual bandit iteration). The MIND dataset provides impression logs (exposures + click labels) and article metadata (category, title, abstract, entities), sufficient to build a modern retrieval+ranking system end-to-end. citeturn21search0turn22view2turn22view0turn9view2

Key deliverables you will end up with (and reviewers will care about):

- **A reproducible monorepo**: training pipelines, evaluation harness, model registry, and a fully runnable local deployment. citeturn6search3turn15search6turn17search4  
- **Two-stage recommender**: content-based retrieval (SentenceTransformers + Qdrant/Milvus/FAISS) + CF baseline (Implicit/LightFM) + CatBoost/LightGBM ranker. citeturn5search0turn16search30turn8search4turn5search2turn5search3  
- **Diversity layer**: MMR (and optional DPP) as a post-ranker with measurable diversity metrics. citeturn7search0turn7search9  
- **Contextual bandit layer**: Vowpal Wabbit to adapt a discrete policy choice (e.g., diversity-strength / feed strategy) with correct logging (action + propensity + reward) and unbiased OPE via IPS/DR for iteration safety. citeturn8search2turn11view0turn13view0  
- **Experimentation support**: A/B design + sample-size/power examples + variance-reduction notes (CUPED) + training/serving observability. citeturn18search0turn18search3turn18search16turn7search6turn14search3

Estimated total effort (solo, experienced ML engineer): **~160–260 hours** (6–10 weeks at 20–30 hrs/week), depending on how far you push the simulator, dashboards, and bandit integration. citeturn13view0turn11view0turn6search3

## Domain justification for news in 2025–2026

**Why news feeds are still a “FAANG-level” recommender domain:** news recommendation remains one of the hardest production RS settings because items are extremely time-sensitive, the catalog churns rapidly, user interests drift within sessions, and diversity/novelty constraints are business-critical (avoid repetition, broaden coverage, prevent narrow “filter bubbles”). The MINDSim paper explicitly frames news as requiring modeling fast and complex user interest drifts and time-sensitive separation to avoid leakage. citeturn9view2turn21search0

**Why it’s relevant to 2025 product reality:** audience behavior continues shifting toward platform-mediated, algorithmic gateways (social/video/aggregators), making personalization and feed ranking central to distribution and engagement. Summaries of the Reuters Institute Digital News Report 2025 emphasize platform dominance and the growing role of AI-driven interfaces/recommendations in how people access news. citeturn4view3turn2view3

**Why this is an excellent *portfolio* sphere (2025–2026 lens):**
- It’s the archetype “high-load feed” problem: many requests, low latency budgets, heavy logging, and continuous retraining or frequent refresh. The Multiworld Testing Decision Service paper describes real-time decisioning pressures (apps often target ~100ms total response budgets; decisioning ideally ~10ms), which maps directly onto feed serving constraints you should demonstrate. citeturn13view0  
- It forces you to demonstrate *correct* experimentation discipline (propensity logging, unbiased offline evaluation) rather than hand-wavy “I ran an A/B test.” citeturn13view0turn11view0  
- It adds a meaningful **diversity** requirement beyond pure CTR maximization (MMR/DPP), which differentiates you from “basic recsys” portfolios. citeturn7search0turn7search9

## Datasets, download, schema mapping, and production-log augmentation

### Recommended dataset stack

| Option | What you use it for | Pros | Cons | Use in this project |
|---|---|---|---|---|
| **MIND-small (train/dev)** | Rapid local iteration, first end-to-end pipeline | Small enough to iterate quickly; official format is identical to large | Not full scale; only train/dev (no test) | Week 1–2 “make it run” pipeline citeturn22view0turn22view2 |
| **MIND-large (train/dev)** | “Production-ish” training scale, stress ETL/serving | Much closer to real scale; 160k+ articles and large impression logs | Heavier compute and storage | Final model + performance tuning citeturn22view2turn21search0 |
| **MINDSim (paper)** | Interactive simulation concept for RL/bandits | Defines a news-focused user simulator (GAN + encoder-decoder) | Full replica is substantial research engineering; code not guaranteed public | Implement a practical “MINDSim-style” simulator (described below) citeturn9view2turn9view3 |

### Exact download links (usable locally)

Microsoft’s Azure Open Datasets page provides the blob container and file names for MIND-small and MIND-large zips. citeturn22view2

```bash
# MIND dataset base URL (as documented by Microsoft Learn)
BASE="https://mind201910small.blob.core.windows.net/release"

# Small (quick iteration)
wget -c "$BASE/MINDsmall_train.zip" -O data/raw/MINDsmall_train.zip
wget -c "$BASE/MINDsmall_dev.zip"   -O data/raw/MINDsmall_dev.zip

# Large (final scale)
wget -c "$BASE/MINDlarge_train.zip" -O data/raw/MINDlarge_train.zip
wget -c "$BASE/MINDlarge_dev.zip"   -O data/raw/MINDlarge_dev.zip

unzip -q data/raw/MINDsmall_train.zip -d data/raw/MINDsmall_train
unzip -q data/raw/MINDsmall_dev.zip   -d data/raw/MINDsmall_dev
```

The MIND dataset is explicitly described as intended for non-commercial research use and provided “as is”; you should respect those terms and reflect them in your repository’s LICENSE/README. citeturn22view0turn21search3

### MIND schema (official)

MIND packages the behavior logs and news metadata in TSVs:

- `behaviors.tsv` columns: **impression_id**, **user_id**, **time**, **history**, **impressions**. citeturn22view0turn22view2  
- `news.tsv` columns include: **news_id**, **category**, **subcategory**, **title**, **abstract**, **url**, **title_entities**, **abstract_entities**. The full article body is not distributed, and many URLs are expired; plan to model primarily from title+abstract+category. citeturn22view0turn22view2  

### Production-style event schema and mapping

You should convert the dataset format into an event-log schema that looks like production:

**Canonical events (what you will log in ClickHouse):**
- `impression` (feed rendered to user/session)
- `click` (user clicked item)
- `engagement` (dwell/watch_time proxy)
- `experiment_assignment` (variant, policy_id, bandit propensity)
- `recommendation_response` (what you served: candidate list, rank scores, diversification params)

**Mapping from MIND to production events**

| Production concept | Source in MIND | Notes |
|---|---|---|
| `impression_id` | behaviors.tsv Impression ID | Unique group/query id for learning to rank; also primary key for request-level analytics. citeturn22view0turn22view2 |
| `user_id` | behaviors.tsv User ID | Already anonymized/hashed IDs. citeturn22view0turn22view2 |
| `timestamp` | behaviors.tsv Time | Parse `"MM/DD/YYYY HH:MM:SS AM/PM"`. citeturn22view0turn22view2 |
| `displayed_items[]` | behaviors.tsv Impressions | Each token is `news_id-clickLabel` where label is 1/0. citeturn22view0turn22view2 |
| `labels` | behaviors.tsv Impressions | Binary click labels for offline ranking metrics (MRR, nDCG). citeturn19view0 |
| `user_history[]` | behaviors.tsv History | Use as “recent clicks” feature and to build user interest embedding. citeturn22view0turn21search0 |

### Data augmentation plan to simulate realistic production logs

MIND has **impressions** and **click/no-click labels**, but lacks dwell time, device, and explicit session ids. Implement augmentation deterministically (seeded) so runs are reproducible:

1. **Sessionization**
   - Sort impressions per user by timestamp.
   - Start a new session if gap > **30 minutes** (configurable).
   - `session_id = hash(user_id, session_start_ts)`.

2. **Device / platform**
   - Derive `device_type ∈ {mobile, desktop, tablet}` from a stable hash of `(user_id)` plus time-of-day bias (e.g., more mobile in commute hours). Keep it synthetic but plausible.
   - Add `os_family`, `app_version` similarly.

3. **Dwell/watch_time proxy**
   - For clicked items: sample `dwell_seconds ~ LogNormal(μ, σ)` with μ depending on approximate article length (`len(title)+len(abstract)`), category, and device.
   - For non-clicked items: set `dwell_seconds = 0` (or tiny “glance” values).
   - Clip and discretize (e.g., max 300s) to stabilize training.

4. **Exposure position**
   - MIND says impression order is shuffled, not original display order. Treat list index as a “dataset position,” and optionally simulate a realistic “served_position” by re-ranking with your baseline model during replay.

5. **Bandit propensities**
   - For any exploration action, log `p(action|context)` to enable IPS/DR. Propensity logging is foundational to counterfactual evaluation and is emphasized in contextual bandits systems like Multiworld Testing. citeturn13view0turn11view0

## Architecture, repo layout, API contracts, and implementation roadmap

### System architecture (Mermaid)

```mermaid
flowchart LR
  subgraph Client
    U[Client App / Notebook Replay]
  end

  subgraph Serving
    API[FastAPI Rec API<br/>asyncio + Pydantic]
    FEAT[Online Feature Service<br/>Redis]
    RET[Candidate Generation<br/>SBERT + CF + Trending]
    VDB[Vector DB<br/>Qdrant / Milvus / FAISS]
    RANK[Ranker Service<br/>CatBoost / LightGBM]
    DIV[Diversity Re-ranker<br/>MMR / DPP]
    BANDIT[Contextual Bandit Policy<br/>Vowpal Wabbit]
  end

  subgraph Ingestion
    EVT[Event Collector API<br/>FastAPI]
    RS[Redis Streams<br/>queue + consumer groups]
    CH[(ClickHouse<br/>event log + aggregates)]
    PG[(Postgres<br/>catalog + experiments + MLflow backend)]
  end

  subgraph Training
    SPARK[PySpark ETL / Feature Jobs]
    EMB[Embedding Builder<br/>SentenceTransformers]
    TRN[Model Training<br/>CatBoost/LightGBM + VW]
    MLF[MLflow Tracking + Registry]
  end

  U -->|get_feed| API
  API --> FEAT
  API --> RET
  RET --> VDB
  RET --> CH
  RET --> PG
  API --> RANK
  RANK --> DIV
  DIV --> BANDIT
  BANDIT --> API

  API -->|log rec response| EVT
  EVT --> RS
  RS -->|XREADGROUP consumers| CH

  CH --> SPARK
  SPARK --> EMB
  EMB --> VDB
  SPARK --> TRN
  TRN --> MLF
  MLF --> RANK
  PG --> MLF
```

Key design choices:
- **Redis Streams** as ingestion buffer with consumer groups (`XREADGROUP`) for reliable fan-out and backpressure. citeturn6search2turn6search5  
- **ClickHouse** as the event log + aggregation engine; apply TTL and partitioning best practices to manage retention cheaply. citeturn7search2turn7search6turn7search10  
- **MLflow Model Registry** to demonstrate model lifecycle management (lineage/versioning/aliases). citeturn6search3turn6search6  
- **Vector DB** (Qdrant recommended) for ANN + metadata filters (category, recency, language). citeturn16search0turn16search8turn16search30  

### Monorepo layout (reference)

```text
news-recsys/
  README.md
  docker-compose.yml
  .env.example
  pyproject.toml
  .pre-commit-config.yaml
  .github/workflows/
    ci.yml

  apps/
    rec_api/                      # FastAPI serving
      main.py
      deps.py
      routers/
        recommend.py
        events.py
        health.py
      schemas/
        recommend.py              # Pydantic request/response models
        events.py
      services/
        retrieval.py
        ranking.py
        diversity.py
        bandit.py
        caching.py
      clients/
        qdrant_client.py
        redis_client.py
        clickhouse_client.py
        mlflow_client.py
      observability/
        metrics.py
        logging.py

    stream_consumer/              # Redis Streams -> ClickHouse
      main.py
      consumer.py
      batch_insert.py

  pipelines/
    spark/
      etl_impressions.py
      etl_features_offline.py
      etl_trending_mv.sql
    embeddings/
      build_news_embeddings.py
      export_to_vector_db.py
    training/
      train_cf_implicit.py
      train_ranker_catboost.py
      train_ranker_lightgbm.py
      train_bandit_vw.py
    evaluation/
      offline_metrics.py
      mind_eval_compat.py          # Wrap official MIND eval metrics
      diversity_metrics.py
      ope_ips_dr.py

  infra/
    clickhouse/
      init.sql
    postgres/
      init.sql
    mlflow/
      mlflow_server.sh
    grafana/
      dashboards/
    prometheus/
      prometheus.yml

  docs/
    architecture.md
    experiment_design.md
    blog_outline.md
    risk_register.md
```

Design rationale: keep **apps/** (runtime services) cleanly separated from **pipelines/** (batch jobs) and **infra/** (local deployment). This matches what production teams expect when reviewing portfolios.

### API contracts (FastAPI + Pydantic)

FastAPI’s async model (`async def`) should be used for I/O concurrency, consistent with FastAPI’s guidance on async path functions. citeturn6search0  
Use Pydantic models (`BaseModel`) for strict validation and schema clarity. citeturn6search1turn6search10

**Endpoints (minimum set):**
- `POST /v1/recommendations/feed` — Produce a ranked, diversified feed for a user/session.
- `POST /v1/events/impression` — Log impression event (what was shown).
- `POST /v1/events/click` — Log click event.
- `POST /v1/events/engagement` — Log dwell/watch_time proxy.
- `GET /healthz` and `GET /readyz`.

**Pydantic schemas (illustrative):**
```python
from datetime import datetime
from typing import List, Optional, Dict
from pydantic import BaseModel, Field

class FeedRequest(BaseModel):
    user_id: str
    session_id: str
    timestamp: datetime
    k: int = Field(default=20, ge=1, le=100)
    device_type: Optional[str] = Field(default=None)  # mobile|desktop|tablet
    locale: Optional[str] = "en-US"
    # For replay tests / A/B:
    experiment_id: Optional[str] = None
    variant: Optional[str] = None

class FeedItem(BaseModel):
    news_id: str
    score: float
    reason: Optional[str] = None
    rank_features: Optional[Dict[str, float]] = None

class FeedResponse(BaseModel):
    request_id: str
    impression_id: str
    items: List[FeedItem]
    # Logging correctness for bandits:
    policy_id: str
    action: str
    propensity: float = Field(ge=0.0, le=1.0)

class ImpressionEvent(BaseModel):
    impression_id: str
    user_id: str
    session_id: str
    timestamp: datetime
    shown_news_ids: List[str]
    policy_id: str
    action: str
    propensity: float

class ClickEvent(BaseModel):
    impression_id: str
    user_id: str
    session_id: str
    timestamp: datetime
    news_id: str

class EngagementEvent(BaseModel):
    impression_id: str
    user_id: str
    session_id: str
    timestamp: datetime
    news_id: str
    dwell_seconds: float = Field(ge=0.0)
```

### Implementation roadmap with milestones, weekly tasks, priorities, and hours

Below is a reviewer-friendly plan that yields a shippable portfolio project early, then hardens it.

**Total effort target:** ~8 weeks, ~200 hours (adjust to your pace).

| Week | Milestone | Deliverable | Priority | Est. effort |
|---|---|---|---|---|
| Week A | Data + infra bootstrap | Docker Compose up: ClickHouse, Postgres, Redis, Qdrant, MLflow; load MIND-small; parse behaviors/news | P0 | 20–28h citeturn15search6turn6search3turn22view2turn16search2 |
| Week B | Event schema + ETL | ClickHouse DDLs + ingestion path; sessionization + dwell proxy; offline train/valid splits by time | P0 | 20–30h citeturn7search2turn7search6turn22view0turn7search3 |
| Week C | Retrieval v1 | SentenceTransformers embeddings + Qdrant index; baseline CF (Implicit ALS); recall@K harness | P0 | 25–35h citeturn5search4turn16search30turn8search4 |
| Week D | Ranking v1 | CatBoostRanker or LightGBM ranker; offline nDCG/MRR with MIND-compatible metrics | P0 | 25–35h citeturn5search2turn5search3turn19view0 |
| Week E | Diversity layer | MMR implementation + category coverage; diversity metrics + regression tests | P1 | 15–25h citeturn7search0turn7search9 |
| Week F | Bandit layer | VW contextual bandit over policy variants; correct propensity logging; OPE via IPS/DR; MINDSim-style simulator | P1 | 25–40h citeturn8search2turn11view0turn9view2turn13view0 |
| Week G | Serving hardening | Async FastAPI inference, caching, timeouts, fallbacks; load tests; latency budgets | P0 | 20–30h citeturn6search0turn13view0turn14search3 |
| Week H | Observability + CI/CD + polish | Prometheus/Grafana dashboards; MLflow registry usage; GitHub Actions CI; README + blog | P1 | 20–30h citeturn6search3turn17search0turn17search17turn15search0 |

A timeline view (Mermaid Gantt) that you can paste into your repo:

```mermaid
gantt
  title Adaptive News Feed Recommender (MIND) - Implementation Timeline
  dateFormat  YYYY-MM-DD
  axisFormat  %b %d

  section Foundations
  Infra + dataset loader           :a1, 2026-03-04, 7d
  Event schema + ClickHouse DDL    :a2, after a1, 7d

  section Modeling
  Retrieval (SBERT + Qdrant + CF)  :b1, after a2, 10d
  Ranker (CatBoost/LightGBM)       :b2, after b1, 10d
  Diversity reranking              :b3, after b2, 7d
  Contextual bandit + OPE          :b4, after b3, 10d

  section Productionization
  Serving hardening + caching      :c1, after b4, 7d
  Observability + CI/CD + docs     :c2, after c1, 7d
```

## Data engineering design: events, ETL, storage schemas, and online/offline features

### Event ingestion strategy (Redis Streams → ClickHouse)

Redis Streams are an append-only log type; `XREADGROUP` reads from a consumer group and can block until messages are available, making it suitable for ingestion workers. citeturn6search5turn6search2

**Pattern:**
1. Recommendation API emits `ImpressionEvent` (with `policy_id`, `action`, `propensity`) to Redis Stream via `XADD`.
2. Stream consumer reads with `XREADGROUP`, batches inserts into ClickHouse (every N events or T milliseconds).
3. Click events and engagement events follow the same pipeline.

For throughput, pipeline/batch commands to reduce round-trips (Redis pipelining). citeturn14search3turn14search7

### ClickHouse schema (event log + aggregates)

ClickHouse’s MergeTree family uses an `ORDER BY` sorting key; aligning partitioning with TTL is a recommended best practice for efficient retention. citeturn7search2turn7search6turn7search10

**Raw event table (suggested):**
```sql
CREATE TABLE IF NOT EXISTS events_feed
(
  event_date Date DEFAULT toDate(timestamp),
  timestamp DateTime64(3),
  event_type LowCardinality(String),     -- impression|click|engagement
  request_id String,
  impression_id UInt64,
  user_id String,
  session_id String,
  news_id String,
  shown_news_ids Array(String),

  -- bandit logging:
  policy_id LowCardinality(String),
  action LowCardinality(String),
  propensity Float32,

  -- engagement:
  dwell_seconds Float32,

  device_type LowCardinality(String),
  locale LowCardinality(String)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_date)
ORDER BY (event_date, event_type, user_id, impression_id)
TTL event_date + INTERVAL 90 DAY;
```

Why this shape:
- Partitioning by month supports TTL dropping whole partitions efficiently (ClickHouse TTL guidance). citeturn7search6turn7search10  
- ORDER BY includes date + user/impression for common query slicing. citeturn7search2turn7search30  

**Aggregates (trending):** Use incremental materialized views to compute per-news counts at insert time—ClickHouse describes these as “continually updating indexes” updated as new data flows in. citeturn14search0turn14search8

```sql
CREATE TABLE IF NOT EXISTS agg_news_trending_1h
(
  hour DateTime,
  news_id String,
  impressions UInt64,
  clicks UInt64,
  dwell_sum Float64
)
ENGINE = SummingMergeTree
PARTITION BY toYYYYMMDD(hour)
ORDER BY (hour, news_id);

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_trending_1h
TO agg_news_trending_1h AS
SELECT
  toStartOfHour(timestamp) AS hour,
  news_id,
  countIf(event_type = 'impression') AS impressions,
  countIf(event_type = 'click') AS clicks,
  sumIf(dwell_seconds, event_type = 'engagement') AS dwell_sum
FROM events_feed
GROUP BY hour, news_id;
```

`SummingMergeTree` automatically sums numeric columns during merges for rows with the same sorting key, which is suitable for pre-aggregates like (hour, news_id). citeturn14search1

### Postgres schema (catalog + experiments + MLflow backend)

Use Postgres for:
- `news_catalog` snapshot (deduped news metadata, categories).
- Experiment assignment tables.
- MLflow backend store (Model Registry requires a database-backed backend store). citeturn6search6turn14search2

Postgres declarative partitioning is available with `PARTITION BY` (useful if you store large experiment logs here, though ClickHouse should take most event volume). citeturn14search2turn14search6

### Online/offline feature store design (Redis + ClickHouse)

**Offline features (ClickHouse / Parquet):**
- `user_profile_vector` (embedding of recent clicked news)
- user aggregates: `click_rate_7d`, `avg_dwell_7d`, `active_days_28d`
- item aggregates: `ctr_24h`, `dwell_avg_24h`, `freshness_hours`

**Online features (Redis):**
- `user:{user_id}:recent_clicks` → list/news_ids
- `user:{user_id}:profile_vec` → bytes/float array
- `session:{session_id}:recent_shown` → bloom/list to avoid repeats
- `exp:{experiment_id}:user:{user_id}` → variant assignment
- `bandit:{policy_id}:state` → vw model pointer/version + last refresh

Use pipelining when reading multiple keys per request to reduce RTT. citeturn14search3turn14search7

## Modeling: candidate generation, ranking, diversity, and contextual bandits

### Candidate generation (Retrieval)

You should implement **at least two retrieval branches** and union them:

1. **Content embedding retrieval**
   - Use SentenceTransformers to encode titles+abstracts into dense vectors. citeturn5search4turn5search8  
   - Store vectors in Qdrant and query using cosine/IP similarity with payload filters (category, recency window). Qdrant supports filtering conditions over payload and ids; payload indexes improve filtered search. citeturn16search0turn16search8turn16search12  
   - Use HNSW parameters (`m`, `ef_construct`, `ef`) for tuning; Qdrant explicitly exposes these parameters for HNSW control. citeturn16search6turn16search30  

2. **Collaborative filtering baseline**
   - Implement Implicit ALS and/or BPR; the Implicit library provides fast implementations for implicit feedback datasets, including ALS and BPR. citeturn8search4turn8search0  
   - Build a user-item interaction matrix from clicks and dwell proxy.

**Embedding dimensions (practical defaults):**
- SentenceTransformers common models are 384 or 768-d depending on architecture; `all-mpnet-base-v2` is a strong baseline in many embedding settings (dimension 768), while smaller MiniLM variants are more latency-friendly (dimension 384). The SentenceTransformers docs describe loading and using pretrained models for embedding. citeturn5search12turn5search4turn5search0

**Negative sampling strategy:**
- For ranking training, treat shown-but-not-clicked as negatives (MIND provides this directly in impressions). citeturn22view0turn22view2  
- Add “in-batch negatives” for embedding training (if you later fine-tune embeddings), and sample “fresh non-exposed negatives” from the recent pool to simulate open-world retrieval.

**Retrieval evaluation (offline):**
- Evaluate Retrieval with `Recall@K` against clicked items in each impression.
- Keep your evaluation faithful to MIND: it is impression-based ranking; MIND provides official metric computation code for nDCG/MRR and AUC. citeturn19view0turn21search2

### Vector DB indexing strategy and freshness policy

**Recommended default: Qdrant**
- Qdrant supports payload filtering and recommends payload indexes when filtering by metadata. citeturn16search0turn16search8turn16search12  
- Configure HNSW for a balanced local setup, then benchmark recall/latency:
  - start: `m=16`, `ef_construct=200`, query-time `hnsw_ef=64` (then tune). The principle and knobs are described by Qdrant’s HNSW configuration guidance. citeturn16search6turn16search30  

**Alternative: Milvus**
- Milvus supports HNSW and scalar filtering expressions; docs show how filtering is expressed and how to build HNSW indexes. citeturn16search1turn16search3  

**Alternative: FAISS**
- FAISS provides similarity search indexes like HNSW; its wiki documents supported HNSW index types and tradeoffs (notably no delete in HNSW). citeturn5search1turn5search13  

**Freshness / refresh policy**
- News is time-sensitive; re-index embeddings frequently:
  - Embed new items continuously or in micro-batches (every 5–15 minutes).
  - Soft-delete expired items (older than N days) via payload filtering (Qdrant) or by moving them to an “archive” collection.
- Your retrieval should filter to “fresh” items by default (e.g., last 3 days), with a fallback widening window if inventory is small.

### Ranking model (CatBoost / LightGBM)

MIND provides impression-level click labels; ranking is evaluated by metrics like MRR and nDCG; the official evaluation script defines `dcg_score`, `ndcg_score`, and `mrr_score` for this exact impression-list setting. citeturn19view0

**Training data construction (core idea):**
- One training row per (impression_id, candidate_news_id).
- `group_id = impression_id`.
- Label options:
  - **Click objective:** label = 1/0 (from MIND).
  - **Dwell objective:** label = dwell_seconds proxy (augmented).

**Feature set (must feel production-real)**

User / session features:
- recency of last click, session depth, time-of-day, device_type, user activity stats (7d/28d)
- user embedding vector summary stats (norm, top PCA components, or dot products rather than raw 768 dims if using CatBoost)

Item features:
- category/subcategory (categorical), title length, abstract length
- freshness_hours
- trending metrics (clicks_1h, ctr_24h)

Cross features:
- user_profile_vec · item_vec (dot product)
- cosine similarity
- CF score
- retrieval rank position and retrieval score
- category match between user’s recent categories and item category

**CatBoostRanker recipe**
CatBoost supports ranking objectives and requires consistent grouping (`GroupId`) for ranking modes; CatBoost ranking docs explicitly discuss ranking objectives and GroupId usage. citeturn5search2turn5search14turn5search34

Suggested baseline params (starting point):
```python
catboost_params = dict(
    loss_function="YetiRankPairwise",
    eval_metric="NDCG:top=10",
    iterations=2000,
    learning_rate=0.05,
    depth=8,
    l2_leaf_reg=3.0,
    random_seed=42,
    od_type="Iter",
    od_wait=100,
    task_type="CPU"
)
```

**LightGBM alternative**
If you choose LightGBM ranking, use `LGBMRanker` with group/query construction; LightGBM documents this ranker class. citeturn5search3

### Diversity re-ranker (MMR + optional DPP)

**MMR (Maximal Marginal Relevance)** is a classic diversity-based reranking method combining relevance with novelty (penalizing redundancy). The original paper describes a linear combination of query relevance and similarity-to-selected for diversification. citeturn7search0turn7search12

MMR implementation recipe:
- Input: ranked list with per-item predicted relevance score `s(i)` and an embedding `e(i)`.
- Choose top-K iteratively:
  - `argmax_i [ λ * norm_score(i) - (1-λ) * max_{j in selected} cosine(e(i), e(j)) ]`
- Tune `λ ∈ [0.2, 0.9]` via offline diversity metrics and bandit learning.

**DPP (Determinantal Point Processes)** provide a probabilistic model of repulsion (diverse subset selection); Kulesza & Taskar provide algorithms and intuitions for DPPs in ML, including diverse set selection for search results. citeturn7search9turn7search1  
Portfolio suggestion: treat DPP as an “advanced/bonus” track (implement greedy MAP DPP for K items).

**Diversity metrics to report**
- Category coverage@K
- Intra-list similarity (avg cosine similarity)
- “Unique sources” proxy (if you synthesize publisher_id from title entities)

### Contextual bandit layer (Vowpal Wabbit) + offline-to-online simulation

**Why bandits here:** news feeds change fast; you need safe exploration + correct logging to learn from outcomes without naive A/B testing overhead. The Multiworld Testing Decision Service paper motivates why exploration+logging are essential for unbiased learning and why contextual bandits can test exponentially more policies than classic A/B, provided you log (x, a, r, p). citeturn13view0turn11view0

**Practical action space (portfolio-friendly, production-real):**  
Instead of trying to bandit over every article (huge action set), bandit over a *discrete set of feed policies*:

- `A0`: pure ranker (no diversity)
- `A1`: ranker + MMR λ=0.3
- `A2`: ranker + MMR λ=0.6
- `A3`: ranker + category coverage constraint
- `A4`: ranker + DPP (optional)

This is powerful because it:
- keeps bandit actions small and stable,
- still changes user experience materially,
- makes propensity logging straightforward.

**VW setup and exploration strategies**
VW provides a contextual bandits tutorial and explicit offline policy evaluation guidance, including unbiased estimators like IPS and doubly robust (DR), and discourages biased DM for evaluation. citeturn8search2turn11view0

Example VW commands (illustrative for K=5 actions):
```bash
# Example: contextual bandit with exploration (choose one):
# epsilon-greedy
vw --cb_explore 5 --epsilon 0.05 -d bandit_train.vw -f bandit.model

# more advanced exploration options exist (e.g., cover); use VW docs for exact flags
# (keep these as documented options in your project docs)
```

**Reward design**
- Immediate reward: click (0/1)
- Engagement reward: normalized dwell proxy (0–1)
- Composite: `reward = 0.3*click + 0.7*dwell_norm` (document and justify)

**Regret metrics (offline simulation)**
- Cumulative reward vs best fixed policy in hindsight (in simulator)
- Online CTR/dwell improvements under exploration vs baseline

**Offline-to-online simulation with a “MINDSim-style” environment**
MINDSim defines a news-specific user simulator and models user interest drift; it frames the system as a POMDP interaction where the recommender outputs a list and the user produces click labels, updating state. citeturn9view2  
For a practical portfolio:
- Train a **behavior model** `P(click|user_state,item,context)` on MIND logs.
- In simulation, sample actions (policy variants) → generate a slate → sample clicks/dwell → update user_state (e.g., rolling average of clicked item embeddings).
- This yields an interactive loop suitable for bandit iteration even if you do not replicate the full MINDSim GAN+encoder-decoder architecture. citeturn9view2turn21search0

## Serving, experimentation, observability, and security

### Serving flow (async FastAPI) + caching + fallbacks

FastAPI supports `async def` endpoints for awaited I/O; use it with non-blocking clients (async redis client, async HTTP calls for ClickHouse/Qdrant or threadpool isolation). citeturn6search0turn16search12

**Latency budget target (portfolio-grade)**
- Aim to keep p95 < 100ms end-to-end for feed generation on local hardware; the Decision Service paper notes many apps target ~100ms total response and ~10ms decisioning needs. citeturn13view0

**Recommended inference pipeline**
1. Validate request (Pydantic).
2. Fetch online user/session features from Redis (pipeline).
3. Candidate generation:
   - vector retrieval (Qdrant) with filters
   - CF candidates (precomputed topK) from Redis/Postgres
   - trending fallback from ClickHouse aggregate
4. Rank candidates (CatBoost/LightGBM).
5. Apply diversity re-ranking (MMR).
6. Ask bandit for policy/action (or run bandit before diversity to select λ).
7. Return list; log impression with propensity.

**Fallback logic**
- Cold user: trending + category-based exploration.
- Empty inventory after filters: widen time window, fallback to trending.
- Qdrant timeout: fallback to CF + trending.

### Experimentation design and sample-size/power examples

**Core principles**
- Always specify OEC (overall evaluation criterion): CTR + dwell/retention proxy.
- Run experiments long enough to capture weekly cycles (common practice in experimentation literature). citeturn18search16turn12search26

**Power / sample size**
Statsmodels includes power calculations for two-sample tests (`NormalIndPower`) which can be used for rough A/B sizing. citeturn18search0turn18search15

Minimal Python example (proportions; CTR-like):
```python
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

baseline = 0.10      # 10% CTR
treatment = 0.11     # +1% absolute
effect = proportion_effectsize(baseline, treatment)

analysis = NormalIndPower()
n_per_group = analysis.solve_power(effect_size=effect, power=0.8, alpha=0.05, ratio=1.0)
print(n_per_group)
```
Power tooling exists in statsmodels; the docs describe the class and its role in z-test power computations. citeturn18search0turn18search15turn18search27

**Variance reduction (optional but impressive): CUPED**
CUPED uses pre-experiment covariates to reduce variance and improve sensitivity, described in the CUPED paper. citeturn18search3

### Observability & ops

**Model registry**
MLflow Model Registry provides centralized store, versioning, aliasing, and lineage for model lifecycle. citeturn6search3turn6search6

**ClickHouse retention**
TTL-based retention should align partitioning with TTL time field to drop partitions efficiently; ClickHouse notes TTL best practice and that TTL operations happen via merges. citeturn7search6turn7search26

**Dashboards to implement (minimum)**
- Serving p50/p95 latency, error rate
- Candidate recall@K drift (offline daily)
- CTR/dwell proxy trending
- Diversity metrics (intra-list similarity, category coverage)
- Feature drift: distributions of key features (freshness, similarity scores)

### Security, privacy, and compliance considerations

Even for a portfolio, demonstrate that you understand production concerns:

- **PII minimization & retention**: treat user_id as anonymized; store only what you need; implement TTL retention for logs. GDPR principles emphasize storage limitation and integrity/confidentiality. citeturn15search17turn7search6  
- **API security**: reference OWASP API Security Top 10 (2023) and implement object-level authorization patterns for any endpoints that access user data by id. citeturn15search0turn15search8  
- **Redis access control**: Redis ACLs restrict which commands/keys a user can access and require username/password authentication. citeturn15search3turn15search11  
- **Logging policy**: never log raw request bodies containing secrets; separate analytics logs from operational logs.

## Example README outline, technical blog outline, and risk register

### README outline (what recruiters will scan in 60 seconds)

- What this project is (two-stage news feed RS + diversity + bandits)
- Quickstart (single `docker compose up`)
- Data download (MIND-small → MIND-large)
- “Run an offline experiment” commands
- “Run the service and hit /recommendations/feed” example
- Architecture diagram (Mermaid)
- Metrics: offline (Recall@K, nDCG@10, MRR) + diversity + OPE
- MLflow Model Registry screenshots (optional)
- Limitations: MIND URLs expired; dwell time is a proxy; simulator is MINDSim-inspired

### Technical blog outline (portfolio-grade narrative)

- Why news feeds are hard: recency, drift, diversity, exploration
- Dataset → production event schema conversion
- Retrieval: embeddings + vector DB + CF + trending
- Ranker: CatBoostRanker group-based training
- Diversity: MMR tradeoffs and real metrics
- Bandits: propensities, IPS/DR, why naive offline replay is wrong
- Serving: async FastAPI, caching, latency budgets
- Observability: drift, data quality, experiment monitoring
- What you would do next: true dwell labels, real-time embedding refresh, slates bandits

### Risk register (with mitigations)

| Risk | Why it matters | Mitigation |
|---|---|---|
| Dataset mismatch to production (MIND impression order shuffled) | Position bias and display-order assumptions break realism | Learn ranker independent of original position; simulate serving order during replay; log `served_position`. citeturn22view0 |
| No true dwell time | Hard to optimize “watch time” realistically | Build dwell proxy; clearly separate click-optimized vs dwell-optimized model variants; later add simulator-based reward. citeturn9view2turn13view0 |
| Counterfactual evaluation pitfalls | Offline replay is biased without propensities | Log propensities; use IPS/DR (VW supports) for OPE. citeturn11view0turn13view0 |
| Vector DB filter latency | Strict filters can harm ANN performance | Build payload indexes; keep filters minimal; widen windows; benchmark. citeturn16search8turn16search12 |
| ClickHouse retention surprises | TTL not immediate; merges schedule | Design TTL + partitioning; validate retention; document ops. citeturn7search6turn7search26 |
| Async endpoints calling blocking clients | Latency spikes and concurrency collapse | Use async clients or threadpool isolation; follow FastAPI async guidance. citeturn6search0 |
| Weak CI hygiene | Hard to trust/reproduce | Add GitHub Actions for Python tests and Docker build; use pre-commit. citeturn17search4turn17search0turn17search3 |

