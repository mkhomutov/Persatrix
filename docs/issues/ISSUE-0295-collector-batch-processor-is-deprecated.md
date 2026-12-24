---
id: ISSUE-0295
summary: "`config/observability/otel-collector.yaml` batches with the Collector's `batch` processor, which Collector 0.167.0 marks as deprecated and which OpenTelemetry plans to remove in v0.177.0 (May 2027); batching has to move to the exporters before the image reaches that version."
status: open
severity: low
area: observability
created: 2026-12-25
refs:
  - config/observability/otel-collector.yaml
  - docker-compose.yaml
  - docs/rfcs/0019-opentelemetry-completion.md
  - .github/dependabot.yml
  - https://github.com/mkhomutov/Persatrix/pull/1198
  - https://opentelemetry.io/blog/2026/collector-batching-migration/
---

# ISSUE-0295: The Collector's `batch` processor, which our configuration uses, is deprecated and will be removed

## Summary

`config/observability/otel-collector.yaml` groups telemetry with the
`batch` processor in all three pipelines: traces, metrics and logs.
Collector 0.167.0 logs at start-up that this processor is deprecated.
OpenTelemetry plans to remove it in v0.177.0, in May 2027
([its migration guide](https://opentelemetry.io/blog/2026/collector-batching-migration/)).

## Context

Found on 2026-12-25 while checking
[#1198](https://github.com/mkhomutov/Persatrix/pull/1198), which moves the
Collector image from 0.166.0 to 0.167.0. Both versions were run for 15
seconds on this configuration, as programs, not in Docker. 0.166.0 logged
no warning. 0.167.0 started and was ready, and logged this once for each
pipeline:

```
warn  The batch processor is deprecated. Use exporter-level batching or the queue_batch processor.
```

## Impact

None today: 0.167.0 still runs the processor. Once an image without it is
taken, the Collector should refuse the configuration and not start, and
the stack would then have no traces, metrics or logs. No check on a pull
request starts the Collector, so green checks on that Dependabot PR would
not show it.

## Proposed fix / investigation path

Move the batching into the exporters that send, and take `batch` out of
`processors:` and of every pipeline:

```yaml
exporters:
  otlp_grpc/jaeger:
    sending_queue:
      batch:
        enabled: true
        flush_timeout: 1s
        min_size: 1024
```

- `otlp_http/loki` gets the same block. The values are those of today's
  `timeout` and `send_batch_size`.
- The `prometheus` exporter is scraped and sends nothing, so its pipeline
  only loses the processor.

This was tried on 0.167.0 with a stand-in for Loki: the configuration is
valid and the warning is gone, 20 log records sent one by one reached the
stand-in in one request, and a metric could be scraped. Traces to Jaeger
were not tried.

To settle in the fix: `queue_size`. It counts requests, by default 1 000,
and the queue now comes before the batching, so the same number holds less
telemetry when a backend is down. The guide suggests raising it, or
counting items.

From v0.171.0, planned for February 2027, most exporters batch by default.
That does not replace this fix: the processor must still leave the file.
