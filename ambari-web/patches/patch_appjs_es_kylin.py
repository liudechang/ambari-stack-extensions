#!/usr/bin/env python3
"""Patch the deployed Ambari app.js with Elasticsearch/Kylin summary views."""

import os
import shutil
import time

APP = '/usr/lib/ambari-server/web/javascripts/app.js'
INJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'inject', 'appjs-inject-es-kylin.js')

with open(APP) as f:
    s = f.read()
with open(INJECT) as f:
    inject = f.read()

backup = APP + '.bak-es-kylin-' + time.strftime('%Y%m%d%H%M%S')
shutil.copy(APP, backup)
print('backup:', backup)

old1 = """      DORIS: App.MainDashboardServiceDorisView,
      ROCKETMQ: App.MainDashboardServiceRocketmqView
    };"""
new1 = """      DORIS: App.MainDashboardServiceDorisView,
      ROCKETMQ: App.MainDashboardServiceRocketmqView,
      ELASTICSEARCH: App.MainDashboardServiceElasticsearchView,
      KYLIN: App.MainDashboardServiceKylinView
    };"""
if 'ELASTICSEARCH: App.MainDashboardServiceElasticsearchView' not in s:
    assert s.count(old1) == 1, 'map pattern count=%d' % s.count(old1)
    s = s.replace(old1, new1, 1)

old2 = """    if (serviceName === 'DORIS' && !App.MainDashboardServiceDorisView && window.__defineDorisView) { window.__defineDorisView(); }
    if (serviceName === 'ROCKETMQ' && !App.MainDashboardServiceRocketmqView && window.__defineRocketmqView) { window.__defineRocketmqView(); }
    var customServiceView = this.get('serviceCustomViewsMap')[serviceName] || (serviceName === 'DORIS' ? App.MainDashboardServiceDorisView : (serviceName === 'ROCKETMQ' ? App.MainDashboardServiceRocketmqView : null));"""
new2 = """    if (serviceName === 'DORIS' && !App.MainDashboardServiceDorisView && window.__defineDorisView) { window.__defineDorisView(); }
    if (serviceName === 'ROCKETMQ' && !App.MainDashboardServiceRocketmqView && window.__defineRocketmqView) { window.__defineRocketmqView(); }
    if (serviceName === 'ELASTICSEARCH' && !App.MainDashboardServiceElasticsearchView && window.__defineElasticsearchView) { window.__defineElasticsearchView(); }
    if (serviceName === 'KYLIN' && !App.MainDashboardServiceKylinView && window.__defineKylinView) { window.__defineKylinView(); }
    var customServiceView = this.get('serviceCustomViewsMap')[serviceName] || (serviceName === 'DORIS' ? App.MainDashboardServiceDorisView : (serviceName === 'ROCKETMQ' ? App.MainDashboardServiceRocketmqView : (serviceName === 'ELASTICSEARCH' ? App.MainDashboardServiceElasticsearchView : (serviceName === 'KYLIN' ? App.MainDashboardServiceKylinView : null))));"""
if "serviceName === 'ELASTICSEARCH' && !App.MainDashboardServiceElasticsearchView" not in s:
    assert s.count(old2) == 1, 'inject pattern count=%d' % s.count(old2)
    s = s.replace(old2, new2, 1)

old3 = "hasHeatmapSection: Em.computed.existsIn('serviceName', ['HDFS', 'YARN', 'HBASE', 'DORIS', 'ROCKETMQ'])"
new3 = "hasHeatmapSection: Em.computed.existsIn('serviceName', ['HDFS', 'YARN', 'HBASE', 'DORIS', 'ROCKETMQ', 'ELASTICSEARCH', 'KYLIN'])"
if "'ELASTICSEARCH', 'KYLIN'" not in s:
    assert s.count(old3) == 1, 'heatmap pattern count=%d' % s.count(old3)
    s = s.replace(old3, new3, 1)

if '__defineElasticsearchView' not in s or '__defineKylinView' not in s:
    s = s + '\n\n' + inject + '\n'

with open(APP, 'w') as f:
    f.write(s)
print('patched OK')
