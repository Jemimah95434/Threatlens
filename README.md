# THREATLENS : SCORING SUSPICIOUS IP BEHAVIOUR IN WEB SERVER LOGS

Big-data course project. Pipeline: Kaggle web-server logs -> MongoDB -> cleaning -> MapReduce
-> behaviour types + fading ("decay") weights -> fair evaluation -> charts + dashboard.

**Dataset:** https://www.kaggle.com/datasets/eliasdabbas/web-server-access-logs (semi-structured server logs)

## Requirements checklist (course instructions)
| Requirement | Where |
|---|---|
| Kaggle dataset, >= 50,000 records, semi-structured | `check_log.py` verifies size/format; link above |
| Ingest into MongoDB | `threatlens/ingest.py` -> `weblogs.raw` |
| Preprocessing and cleaning | `threatlens/clean.py` -> `weblogs.clean`, `outputs/cleaning_report.json` |
| MapReduce inside MongoDB | `threatlens/mapreduce_jobs.py` (3 jobs, `mapReduce` command) |
| Python (PyMongo) | whole project |
| Insights / trends / patterns | `outputs/charts/`, dashboard, `outputs/metrics.json` |

## Setup (Windows)
1. Install MongoDB Community Server 7.0 as a service, check with `mongosh` then `db.version()`.
2. `python -m venv .venv` then `.venv\Scripts\activate` then `pip install -r requirements.txt`
3. Download the Kaggle dataset into `data/` and unzip.
4. `python check_log.py data\access.log` (proceed only if it says PASS: >= 50,000 lines, >= 95% matching, span >= 4 days).
5. If the file is huge (> ~1 million lines): `python sample_by_ip.py data\access.log data\sample.log`

## Run
```
python -m threatlens all --log data\access.log      (or data\sample.log)
pytest
```
Single steps: `python -m threatlens ingest|clean|mapreduce|benchmark|analyze`.
Outputs appear in `outputs/`.

The dashboard runs as a FastAPI backend plus React frontend:

```
uvicorn api.main:app --reload --port 8000
cd frontend
npm run dev
```

## Hadoop lane

The Hadoop lane is independent of the MongoDB MapReduce jobs. With Hadoop 3.4.2
running, execute these commands from the project root:

```
python scripts/prepare_hadoop_input.py
hdfs dfs -mkdir -p /user/$USER/threatlens/input
hdfs dfs -put -f hadoop/input/access_for_hdfs.log /user/$USER/threatlens/input/
hdfs dfs -rm -r -f /user/$USER/threatlens/output
hadoop jar "$HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-3.4.2.jar" \
  -files hadoop/mapper.py,hadoop/reducer.py,hadoop/mapper.sh,hadoop/reducer.sh \
  -input /user/$USER/threatlens/input/access_for_hdfs.log \
  -output /user/$USER/threatlens/output \
  -mapper mapper.sh -reducer reducer.sh
hdfs dfs -get -f /user/$USER/threatlens/output/part-* hadoop/output_local/ip_summary/
python scripts/load_hadoop_to_mongo.py
uvicorn api.main:app --reload --port 8000
```

Results are stored in `weblogs.hadoop_ip_summary` and served at
`GET /api/hadoop/ip-summary`; they do not replace `mr_ip_totals`. The React
dashboard is in `frontend/` and runs with `npm install && npm run dev`.

## Method (short)
- Bots (by user agent) are excluded from IP scoring and reported separately.
- Time is cut into 6-hour windows (UTC). The data covers ~4.7 days = ~19 windows. Early ~60% of windows = training, later windows = test.
- Each IP with failures (status >= 400) in training is typed: burst (failures in <= 25% of windows), constant (>= 60% of windows), intermittent (in between).
- Score = sum of failures x exp(-lambda x age), age in days. lambda per type is chosen using the training window only.
- Label "bad" = IP has >= `BAD_THRESHOLD` (default 10) failures in the test windows.
- Compared: no decay, one global lambda, per-type lambda, and a "last training window" baseline (AUC, precision@k).
- Whichever wins is reported, including when it is not the per-type method.

## Limitations (put these in the report)
- The label measures persistence of failing requests, not confirmed malicious intent.
- Access logs cannot show password guessing; read results as "scanning-like behaviour".
- Failures are not always attacks (broken links, crawlers); bots are filtered by user agent only.
- Decay of indicators is not new (MISP decaying-IOC model, IOC aging studies); the contribution is the per-behaviour-type, held-out comparison.
- MapReduce is deprecated since MongoDB 5.0; `benchmark` compares it to `$group`.

`tools/make_fake_log.py` makes a SYNTHETIC log for testing the code only. Never report its results.
