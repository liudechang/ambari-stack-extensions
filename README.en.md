# Ambari Stack Extensions

[English](README.en.md) | [简体中文](README.md)

Custom Apache Ambari service definitions and Ambari Web dashboard extensions for
analytics databases and the Elastic observability stack.

This project packages service definitions that can be dropped into an Ambari
3.0 stack and managed through the Ambari UI: install, start, stop, configure,
service checks, metrics widgets and quick links. It also contains optional
Ambari Web summary views for these services.

## Included services

| Service | Version | Category |
| --- | --- | --- |
| Apache Doris | 4.1.5 | OLAP database |
| Apache Kylin | 5.0.5 | OLAP / BI |
| Apache RocketMQ | 5.5.1 | Messaging |
| Elasticsearch | 9.2.3 | Search / observability |
| Kibana | 9.2.3 | Visualization |
| Logstash | 9.2.3 | Data pipeline |
| Elastic APM Server | 9.2.3 | APM |
| Filebeat | 9.2.3 | Log shipper |
| Metricbeat | 9.2.3 | Metric shipper |
| Heartbeat | 9.2.3 | Uptime monitoring |

## Layout

```text
stacks/                     Ambari service definitions
ambari-web/inject/          Self-contained Ambari Web summary view injectors
ambari-web/patches/         Scripts that patch the deployed Ambari app.js
ambari-web/views/           Custom Ambari Web service view sources
ambari-web/templates/       Handlebars templates for the custom views
docs/                       Deployment notes and integration walkthroughs
tests/                      Browser checks and widget provisioning examples
tools/                      Supporting scripts
```

## Requirements

- Apache Ambari 3.0.0 (the definitions target the `BIGTOP/3.3.0` stack)
- Python 3 on Ambari-managed hosts
- The service binaries or archives referenced by each service README
- Ambari Web only if you want the custom dashboard summary views

The service definitions are intentionally independent from the Ambari server
source tree. Install them into:

```text
/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/<SERVICE>/
```

Then restart Ambari Server and add the service from **Add Service** in the
Ambari UI. Each service directory has its own README with ports, prerequisites
and configuration notes.

## Ambari Web summary views

`ambari-web/inject/` contains browser-side injectors for the custom summary
cards. `ambari-web/patches/` contains scripts that copy an injector into a
deployed Ambari server and patch `/usr/lib/ambari-server/web/javascripts/app.js`.

For source builds, copy the view and template files from `ambari-web/views/`
and `ambari-web/templates/` into the corresponding directories of the Ambari
Web source tree, then register the views in the service summary map. See
[`ambari-web/README.md`](ambari-web/README.md) for details.

## Security

All passwords in this repository are placeholders (`CHANGE_ME` and
`ChangeMe...`). Replace them before deploying. In particular:

- Elasticsearch built-in user passwords in the service configuration
- Kylin metadata database password
- The Ambari Web Elasticsearch summary view reads its optional HTTP Basic
  credentials from the global `window.ELASTICSEARCH_BASIC_AUTH`; set it to
  `user:password` in your Ambari Web bootstrap, or leave it unset if
  Elasticsearch security is disabled.

Do not commit real credentials, cluster tokens or private keys.

## Tests

The scripts under `tests/` are examples that were used to validate the service
definitions in a lab. They contain example host addresses and must be adapted
(`AMBARI_URL`, credentials, service host names) before use. They are not a
self-contained CI test suite.

## Compatibility notes

- The definitions use Ambari's Python resource management APIs and target
  Bigtop 3.3.0 paths.
- The Elastic stack definitions assume Elastic 9.x package layouts.
- Doris, Kylin and RocketMQ definitions assume the versions listed above.
- Ambari Web internals differ between Ambari releases; the app.js patchers are
  written for Ambari 3.0.0 and should be reviewed before applying to another
  version.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
