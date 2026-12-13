# Tests and lab helpers

These scripts are examples from a real lab, not a hermetic test suite.

- `ambari-ui/` contains Playwright checks for the custom Ambari service pages,
  summary cards, heat maps and quick links.
- `*-widgets/` contains small Python/Node scripts that provision Ambari metric
  widgets for the custom services.
- `es-hadoop/` contains an Elasticsearch/Hadoop/Spark integration smoke test.

Before running any script, adjust:

- Ambari URL and credentials
- Service host names and ports
- Elasticsearch/Kibana credentials
- Any fixed cluster name or component name

The scripts intentionally contain documentation-range addresses such as
`192.0.2.x`; they will not work without replacing them with your environment.
