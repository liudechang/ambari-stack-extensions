#!/usr/bin/env python3
"""Patch the deployed Ambari app.js with Elastic APM Server summary view."""

import os
import shutil
import time

APP = '/usr/lib/ambari-server/web/javascripts/app.js'
INJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'inject', 'appjs-inject-apm.js')

with open(APP) as f:
    s = f.read()
with open(INJECT) as f:
    inject = f.read()

backup = APP + '.bak-apm-' + time.strftime('%Y%m%d%H%M%S')
shutil.copy(APP, backup)
print('backup:', backup)

old1 = """      KIBANA: App.MainDashboardServiceKibanaView,
      LOGSTASH: App.MainDashboardServiceLogstashView
    };"""
new1 = """      KIBANA: App.MainDashboardServiceKibanaView,
      LOGSTASH: App.MainDashboardServiceLogstashView,
      ELASTIC_APM_SERVER: App.MainDashboardServiceElasticApmServerView
    };"""
if 'ELASTIC_APM_SERVER: App.MainDashboardServiceElasticApmServerView' not in s:
    assert s.count(old1) == 1, 'map pattern count=%d' % s.count(old1)
    s = s.replace(old1, new1, 1)

old2 = """    if (serviceName === 'KIBANA' && !App.MainDashboardServiceKibanaView && window.__defineKibanaView) { window.__defineKibanaView(); }
    if (serviceName === 'LOGSTASH' && !App.MainDashboardServiceLogstashView && window.__defineLogstashView) { window.__defineLogstashView(); }
    var customServiceView = this.get('serviceCustomViewsMap')[serviceName] || (serviceName === 'DORIS' ? App.MainDashboardServiceDorisView : (serviceName === 'ROCKETMQ' ? App.MainDashboardServiceRocketmqView : (serviceName === 'ELASTICSEARCH' ? App.MainDashboardServiceElasticsearchView : (serviceName === 'KYLIN' ? App.MainDashboardServiceKylinView : (serviceName === 'KIBANA' ? App.MainDashboardServiceKibanaView : (serviceName === 'LOGSTASH' ? App.MainDashboardServiceLogstashView : null))))));"""
new2 = """    if (serviceName === 'KIBANA' && !App.MainDashboardServiceKibanaView && window.__defineKibanaView) { window.__defineKibanaView(); }
    if (serviceName === 'LOGSTASH' && !App.MainDashboardServiceLogstashView && window.__defineLogstashView) { window.__defineLogstashView(); }
    if (serviceName === 'ELASTIC_APM_SERVER' && !App.MainDashboardServiceElasticApmServerView && window.__defineElasticApmServerView) { window.__defineElasticApmServerView(); }
    var customServiceView = this.get('serviceCustomViewsMap')[serviceName] || (serviceName === 'DORIS' ? App.MainDashboardServiceDorisView : (serviceName === 'ROCKETMQ' ? App.MainDashboardServiceRocketmqView : (serviceName === 'ELASTICSEARCH' ? App.MainDashboardServiceElasticsearchView : (serviceName === 'KYLIN' ? App.MainDashboardServiceKylinView : (serviceName === 'KIBANA' ? App.MainDashboardServiceKibanaView : (serviceName === 'LOGSTASH' ? App.MainDashboardServiceLogstashView : (serviceName === 'ELASTIC_APM_SERVER' ? App.MainDashboardServiceElasticApmServerView : null)))))));"""
if "serviceName === 'ELASTIC_APM_SERVER' && !App.MainDashboardServiceElasticApmServerView" not in s:
    assert s.count(old2) == 1, 'inject pattern count=%d' % s.count(old2)
    s = s.replace(old2, new2, 1)

old3 = "hasHeatmapSection: Em.computed.existsIn('serviceName', ['HDFS', 'YARN', 'HBASE', 'DORIS', 'ROCKETMQ', 'ELASTICSEARCH', 'KYLIN', 'KIBANA', 'LOGSTASH'])"
new3 = "hasHeatmapSection: Em.computed.existsIn('serviceName', ['HDFS', 'YARN', 'HBASE', 'DORIS', 'ROCKETMQ', 'ELASTICSEARCH', 'KYLIN', 'KIBANA', 'LOGSTASH', 'ELASTIC_APM_SERVER'])"
if "'ELASTIC_APM_SERVER']" not in s:
    assert s.count(old3) == 1, 'heatmap pattern count=%d' % s.count(old3)
    s = s.replace(old3, new3, 1)

if 'window.__defineElasticApmServerView = define;' not in s:
    s = s + '\n\n' + inject + '\n'

with open(APP, 'w') as f:
    f.write(s)
print('patched OK')
