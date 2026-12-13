#!/usr/bin/env python3
"""Patch the deployed Ambari app.js with Metricbeat summary view."""

import os
import shutil
import time

APP = '/usr/lib/ambari-server/web/javascripts/app.js'
INJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'inject', 'appjs-inject-metricbeat.js')

with open(APP) as f:
    s = f.read()
with open(INJECT) as f:
    inject = f.read()

backup = APP + '.bak-metricbeat-' + time.strftime('%Y%m%d%H%M%S')
shutil.copy(APP, backup)
print('backup:', backup)

old1 = """      LOGSTASH: App.MainDashboardServiceLogstashView,
      ELASTIC_APM_SERVER: App.MainDashboardServiceElasticApmServerView
    };"""
new1 = """      LOGSTASH: App.MainDashboardServiceLogstashView,
      ELASTIC_APM_SERVER: App.MainDashboardServiceElasticApmServerView,
      METRICBEAT: App.MainDashboardServiceMetricbeatView
    };"""
if 'METRICBEAT: App.MainDashboardServiceMetricbeatView' not in s:
    assert s.count(old1) == 1, 'map pattern count=%d' % s.count(old1)
    s = s.replace(old1, new1, 1)

old2 = """    if (serviceName === 'ELASTIC_APM_SERVER' && !App.MainDashboardServiceElasticApmServerView && window.__defineElasticApmServerView) { window.__defineElasticApmServerView(); }
    var customServiceView = this.get('serviceCustomViewsMap')[serviceName] || (serviceName === 'DORIS' ? App.MainDashboardServiceDorisView : (serviceName === 'ROCKETMQ' ? App.MainDashboardServiceRocketmqView : (serviceName === 'ELASTICSEARCH' ? App.MainDashboardServiceElasticsearchView : (serviceName === 'KYLIN' ? App.MainDashboardServiceKylinView : (serviceName === 'KIBANA' ? App.MainDashboardServiceKibanaView : (serviceName === 'LOGSTASH' ? App.MainDashboardServiceLogstashView : (serviceName === 'ELASTIC_APM_SERVER' ? App.MainDashboardServiceElasticApmServerView : null)))))));"""
new2 = """    if (serviceName === 'ELASTIC_APM_SERVER' && !App.MainDashboardServiceElasticApmServerView && window.__defineElasticApmServerView) { window.__defineElasticApmServerView(); }
    if (serviceName === 'METRICBEAT' && !App.MainDashboardServiceMetricbeatView && window.__defineMetricbeatView) { window.__defineMetricbeatView(); }
    var customServiceView = this.get('serviceCustomViewsMap')[serviceName] || (serviceName === 'DORIS' ? App.MainDashboardServiceDorisView : (serviceName === 'ROCKETMQ' ? App.MainDashboardServiceRocketmqView : (serviceName === 'ELASTICSEARCH' ? App.MainDashboardServiceElasticsearchView : (serviceName === 'KYLIN' ? App.MainDashboardServiceKylinView : (serviceName === 'KIBANA' ? App.MainDashboardServiceKibanaView : (serviceName === 'LOGSTASH' ? App.MainDashboardServiceLogstashView : (serviceName === 'ELASTIC_APM_SERVER' ? App.MainDashboardServiceElasticApmServerView : (serviceName === 'METRICBEAT' ? App.MainDashboardServiceMetricbeatView : null))))))));"""
if "serviceName === 'METRICBEAT' && !App.MainDashboardServiceMetricbeatView" not in s:
    assert s.count(old2) == 1, 'inject pattern count=%d' % s.count(old2)
    s = s.replace(old2, new2, 1)

old3 = "hasHeatmapSection: Em.computed.existsIn('serviceName', ['HDFS', 'YARN', 'HBASE', 'DORIS', 'ROCKETMQ', 'ELASTICSEARCH', 'KYLIN', 'KIBANA', 'LOGSTASH', 'ELASTIC_APM_SERVER'])"
new3 = "hasHeatmapSection: Em.computed.existsIn('serviceName', ['HDFS', 'YARN', 'HBASE', 'DORIS', 'ROCKETMQ', 'ELASTICSEARCH', 'KYLIN', 'KIBANA', 'LOGSTASH', 'ELASTIC_APM_SERVER', 'METRICBEAT'])"
if "'METRICBEAT']" not in s:
    assert s.count(old3) == 1, 'heatmap pattern count=%d' % s.count(old3)
    s = s.replace(old3, new3, 1)

if 'window.__defineMetricbeatView = define;' not in s:
    s = s + '\n\n' + inject + '\n'

with open(APP, 'w') as f:
    f.write(s)
print('patched OK')
