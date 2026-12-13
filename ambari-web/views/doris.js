/**
 * Licensed to the Apache Software Foundation (ASF) under one
 * or more contributor license agreements.  See the NOTICE file
 * distributed with this work for additional information
 * regarding copyright ownership.  The ASF licenses this file
 * to you under the Apache License, Version 2.0 (the
 * "License"); you may not use this file except in compliance
 * with the License.  You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

var App = require('app');

/**
 * Doris summary view: component list plus service-level KPI metrics
 * (storage usage, FE/BE node counts, BE host CPU, QPS, FE connections,
 * internal table count), following the same pattern as HDFS/YARN.
 */
App.MainDashboardServiceDorisView = App.MainDashboardServiceView.extend({

  templateName: require('templates/main/service/services/doris'),

  serviceName: 'DORIS',

  feTotal: 0,

  feStarted: 0,

  beTotal: 0,

  beStarted: 0,

  storageUsedPercent: '—',

  storageUsedDesc: '—',

  beCpuPercent: '—',

  beCpuDesc: '—',

  feQps: '—',

  feConnections: '—',

  feConnectionsDesc: '—',

  feTables: '—',

  feTablesDesc: '—',

  didInsertElement: function () {
    this._super();
    this.scheduleMetricsLoad();
  },

  /**
   * After a hard refresh the cluster/component models may not be loaded yet.
   * Wait for them (up to 20s) before querying component counts and metrics.
   */
  scheduleMetricsLoad: function () {
    var self = this,
      attempts = 0;
    function tryLoad() {
      var clusterName = App.get('clusterName'),
        fe = App.MasterComponent.find('DORIS_FE'),
        be = App.SlaveComponent.find('DORIS_BE');
      if (clusterName && fe && be && fe.get('totalCount') > 0) {
        self.updateComponentCounts();
        self.loadHostMetrics();
        self.loadFeMetrics();
        return;
      }
      if (++attempts < 20) {
        setTimeout(tryLoad, 1000);
      }
    }
    tryLoad();
  },

  /**
   * FE/BE node counts from Ambari component models
   */
  updateComponentCounts: function () {
    var fe = App.MasterComponent.find('DORIS_FE'),
      be = App.SlaveComponent.find('DORIS_BE');
    this.setProperties({
      feTotal: fe ? fe.get('totalCount') : 0,
      feStarted: fe ? fe.get('startedCount') : 0,
      beTotal: be ? be.get('totalCount') : 0,
      beStarted: be ? be.get('startedCount') : 0
    });
  },

  /**
   * Disk and CPU KPIs of the host running DORIS_BE (values come from AMS)
   */
  loadHostMetrics: function () {
    var be = App.SlaveComponent.find('DORIS_BE'),
      hosts = be ? be.get('hostNames') : null,
      host = hosts && hosts.objectAt ? hosts.objectAt(0) : (hosts ? hosts[0] : null),
      self = this;
    if (!host) {
      return;
    }
    fetch('/api/v1/clusters/' + App.get('clusterName') + '/hosts/' + host +
      '?fields=metrics/disk,metrics/cpu', {credentials: 'same-origin'})
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        var metrics = data.metrics || {},
          disk = metrics.disk || {},
          cpu = metrics.cpu || {},
          total = Number(disk.disk_total),
          free = Number(disk.disk_free);
        if (total > 0) {
          var used = total - free;
          self.setProperties({
            storageUsedPercent: ((used * 100) / total).toFixed(1) + '%',
            storageUsedDesc: used.toFixed(1) + ' GB / ' + total.toFixed(1) + ' GB'
          });
        }
        var user = Number(cpu.cpu_user) || 0,
          system = Number(cpu.cpu_system) || 0;
        self.setProperties({
          beCpuPercent: (user + system).toFixed(1) + '%',
          beCpuDesc: 'User ' + user.toFixed(1) + '% / System ' + system.toFixed(1) + '%'
        });
      })
      .catch(function () {
        // keep placeholder values if metrics are unavailable
      });
  },

  /**
   * FE business KPIs from the Doris FE REST metrics endpoint:
   * - QPS: delta of doris_fe_query_total over 5 seconds
   * - FE connections: doris_fe_connection_total
   * - internal tables/databases: doris_fe_internal_table_num / doris_fe_internal_database_num
   */
  loadFeMetrics: function () {
    var fe = App.MasterComponent.find('DORIS_FE'),
      hosts = fe ? fe.get('hostNames') : null,
      host = hosts && hosts.objectAt ? hosts.objectAt(0) : (hosts ? hosts[0] : null),
      self = this;
    if (!host) {
      return;
    }
    fetch('/api/v1/clusters/' + App.get('clusterName') + '/hosts/' + host +
      '?fields=Hosts/ip', {credentials: 'same-origin'})
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        var ip = (data.Hosts && data.Hosts.ip) || host,
          metricsUrl = 'http://' + ip + ':8030/metrics',
          sample;
        fetch(metricsUrl, {mode: 'cors'})
          .then(function (response) {
            return response.text();
          })
          .then(function (text) {
            var metrics = self.parseFeMetrics(text),
              q0 = metrics.query_total || 0;
            self.setProperties({
              feConnections: metrics.connection_total || 0,
              feConnectionsDesc: '最大 ' + (metrics.connection_max || 0),
              feTables: metrics.internal_table_num,
              feTablesDesc: '数据库 ' + (metrics.internal_database_num || 0) + ' 个'
            });
            setTimeout(function () {
              fetch(metricsUrl, {mode: 'cors'})
                .then(function (response) {
                  return response.text();
                })
                .then(function (text2) {
                  var q1 = self.parseFeMetrics(text2).query_total || 0;
                  self.set('feQps', ((q1 - q0) / 5).toFixed(1));
                })
                .catch(function () {});
            }, 5000);
          })
          .catch(function () {});
      })
      .catch(function () {});
  },

  /**
   * Parse the Prometheus text format from Doris FE /metrics and sum
   * the KPI series (labels are ignored, values are added up).
   */
  parseFeMetrics: function (text) {
    var keys = ['connection_total', 'connection_max', 'query_total',
        'internal_table_num', 'internal_database_num'],
      result = {};
    text.split('\n').forEach(function (line) {
      if (!line || line.charAt(0) === '#') {
        return;
      }
      var spaceIndex = line.indexOf(' ');
      if (spaceIndex < 0) {
        return;
      }
      var name = line.slice(0, spaceIndex).split('{')[0];
      if (name.indexOf('doris_fe_') !== 0) {
        return;
      }
      var key = name.slice('doris_fe_'.length),
        value = parseFloat(line.slice(spaceIndex + 1));
      if (keys.indexOf(key) >= 0 && !isNaN(value)) {
        result[key] = (result[key] || 0) + value;
      }
    });
    return result;
  }
});
