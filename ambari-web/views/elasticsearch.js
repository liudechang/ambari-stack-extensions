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
 * Elasticsearch summary view: component list plus service-level KPI metrics
 * (cluster health, node count, indices, documents, JVM heap, host disk/CPU).
 */
App.MainDashboardServiceElasticsearchView = App.MainDashboardServiceView.extend({

  templateName: require('templates/main/service/services/elasticsearch'),

  serviceName: 'ELASTICSEARCH',

  nodeTotal: 0,

  nodeStarted: 0,

  clusterStatus: '—',

  indexCount: '—',

  docCount: '—',

  heapPercent: '—',

  heapDesc: 'JVM 堆使用率',

  storageUsedPercent: '—',

  storageUsedDesc: '—',

  hostCpuPercent: '—',

  hostCpuDesc: '—',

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
        server = App.MasterComponent.find('ELASTICSEARCH_SERVER');
      if (clusterName && server && server.get('totalCount') > 0) {
        self.updateComponentCounts();
        self.loadHostMetrics();
        self.loadEsMetrics();
        return;
      }
      if (++attempts < 20) {
        setTimeout(tryLoad, 1000);
      }
    }
    tryLoad();
  },

  updateComponentCounts: function () {
    var server = App.MasterComponent.find('ELASTICSEARCH_SERVER');
    this.setProperties({
      nodeTotal: server ? server.get('totalCount') : 0,
      nodeStarted: server ? server.get('startedCount') : 0
    });
  },

  /**
   * Disk and CPU KPIs of the host running ELASTICSEARCH_SERVER (values from AMS)
   */
  loadHostMetrics: function () {
    var server = App.MasterComponent.find('ELASTICSEARCH_SERVER'),
      hosts = server ? server.get('hostNames') : null,
      host = hosts && (hosts.objectAt ? hosts.objectAt(0) : hosts[0]),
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
          hostCpuPercent: (user + system).toFixed(1) + '%',
          hostCpuDesc: 'User ' + user.toFixed(1) + '% / System ' + system.toFixed(1) + '%'
        });
      })
      .catch(function () {});
  },

  /**
   * Cluster health, indices, documents and JVM heap from the Elasticsearch
   * REST API on the node host (CORS must be enabled on the ES side).
   */
  loadEsMetrics: function () {
    var server = App.MasterComponent.find('ELASTICSEARCH_SERVER'),
      hosts = server ? server.get('hostNames') : null,
      host = hosts && (hosts.objectAt ? hosts.objectAt(0) : hosts[0]),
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
          base = 'http://' + ip + ':9200',
          auth = {
            mode: 'cors',
            headers: window.ELASTICSEARCH_BASIC_AUTH ? {'Authorization': 'Basic ' + btoa(window.ELASTICSEARCH_BASIC_AUTH)} : {}
          };

        fetch(base + '/_cluster/health', auth)
          .then(function (response) {
            return response.json();
          })
          .then(function (health) {
            self.set('clusterStatus', String(health.status || 'unknown').toUpperCase());
          })
          .catch(function () {});

        fetch(base + '/_cat/indices?format=json&h=index', auth)
          .then(function (response) {
            return response.json();
          })
          .then(function (rows) {
            self.set('indexCount', rows.length);
          })
          .catch(function () {});

        fetch(base + '/_cat/count?format=json&h=count', auth)
          .then(function (response) {
            return response.json();
          })
          .then(function (rows) {
            var count = rows.length ? Number(rows[0].count) : 0;
            self.set('docCount', count.toLocaleString());
          })
          .catch(function () {});

        fetch(base + '/_nodes/stats/jvm?filter_path=nodes.*.jvm.mem.heap_used_percent', auth)
          .then(function (response) {
            return response.json();
          })
          .then(function (stats) {
            var nodes = stats.nodes || {},
              key = Object.keys(nodes)[0],
              used = key ? nodes[key].jvm.mem.heap_used_percent : null;
            if (used !== null && used !== undefined) {
              self.setProperties({
                heapPercent: Number(used).toFixed(1) + '%',
                heapDesc: 'JVM 堆使用率'
              });
            }
          })
          .catch(function () {});
      })
      .catch(function () {});
  }
});
