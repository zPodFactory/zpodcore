#!/bin/sh
# Worker of the zpodengine-metrics pool: a process pool, so the metrics flows
# (metrics_rollup, later usage_collect) run as plain processes in this container,
# never take one of the 8 Docker slots deploys use, and start no container.

echo "Waiting for zpodengine server to start"
curl --head -X GET --retry 10 --retry-connrefused --retry-delay 2 --silent --output /dev/null http://zpodengineserver:4200

prefect work-pool inspect zpodengine-metrics >/dev/null 2>&1 \
  || prefect work-pool create -t process zpodengine-metrics
prefect work-pool set-concurrency-limit zpodengine-metrics 1
# Runs killed with the previous container still hold the one slot: mark them CRASHED.
# Never fatal, the worker starts anyway.
python -m zpodengine.lib.crash_dead_runs zpodengine-metrics \
  || echo "Could not clear dead zpodengine-metrics runs" >&2

echo "Start metrics worker"
exec prefect worker start -p zpodengine-metrics
