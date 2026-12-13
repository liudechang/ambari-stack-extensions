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
 * Elastic APM Server summary view: component list plus service-level KPI metrics
 * (server node count, host CPU, memory and disk usage from AMS).
 */
App.MainDashboardServiceElasticApmServerView = App.MainDashboardServiceView.extend({

  templateName: require('templates/main/service/services/elastic_apm_server'),

  serviceName: 'ELASTIC_APM_SERVER',

  serverTotal: 0,

  serverStarted: 0,

  hostCpuPercent: '—',

  hostCpuDesc: '—',

  memUsedPercent: '—',

  memUsedDesc: '—',

  storageUsedPercent: '—',

  storageUsedDesc: '—',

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
        server = App.MasterComponent.find('APM_SERVER');
      if (clusterName && server && server.get('totalCount') > 0) {
        self.updateComponentCounts();
        self.loadHostMetrics();
        return;
      }
      if (++attempts < 20) {
        setTimeout(tryLoad, 1000);
      }
    }
    tryLoad();
  },

  updateComponentCounts: function () {
    var server = App.MasterComponent.find('APM_SERVER');
    this.setProperties({
      serverTotal: server ? server.get('totalCount') : 0,
      serverStarted: server ? server.get('startedCount') : 0
    });
  },

  /**
   * CPU, memory and disk KPIs of the host running APM_SERVER (values from AMS)
   */
  loadHostMetrics: function () {
    var server = App.MasterComponent.find('APM_SERVER'),
      hosts = server ? server.get('hostNames') : null,
      host = hosts && (hosts.objectAt ? hosts.objectAt(0) : hosts[0]),
      self = this;
    if (!host) {
      return;
    }
    fetch('/api/v1/clusters/' + App.get('clusterName') + '/hosts/' + host +
      '?fields=metrics/disk,metrics/cpu,metrics/memory', {credentials: 'same-origin'})
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        var metrics = data.metrics || {},
          disk = metrics.disk || {},
          cpu = metrics.cpu || {},
          memory = metrics.memory || {},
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
        var memTotal = Number(memory.mem_total),
          memFree = Number(memory.mem_free);
        if (memTotal > 0) {
          var memUsed = memTotal - memFree;
          self.setProperties({
            memUsedPercent: ((memUsed * 100) / memTotal).toFixed(1) + '%',
            memUsedDesc: (memUsed / 1048576).toFixed(1) + ' GB / ' + (memTotal / 1048576).toFixed(1) + ' GB'
          });
        }
      })
      .catch(function () {});
  }
});
