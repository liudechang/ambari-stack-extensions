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
 * RocketMQ summary view: component list plus service-level KPI metrics
 * (Broker storage, NameServer/Broker node counts, Broker host CPU).
 */
App.MainDashboardServiceRocketmqView = App.MainDashboardServiceView.extend({

  templateName: require('templates/main/service/services/rocketmq'),

  serviceName: 'ROCKETMQ',

  namesrvTotal: 0,

  namesrvStarted: 0,

  brokerTotal: 0,

  brokerStarted: 0,

  storageUsedPercent: '—',

  storageUsedDesc: '—',

  brokerCpuPercent: '—',

  brokerCpuDesc: '—',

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
        namesrv = App.MasterComponent.find('ROCKETMQ_NAMESRV'),
        broker = App.SlaveComponent.find('ROCKETMQ_BROKER');
      if (clusterName && namesrv && broker && namesrv.get('totalCount') > 0) {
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
    var namesrv = App.MasterComponent.find('ROCKETMQ_NAMESRV'),
      broker = App.SlaveComponent.find('ROCKETMQ_BROKER');
    this.setProperties({
      namesrvTotal: namesrv ? namesrv.get('totalCount') : 0,
      namesrvStarted: namesrv ? namesrv.get('startedCount') : 0,
      brokerTotal: broker ? broker.get('totalCount') : 0,
      brokerStarted: broker ? broker.get('startedCount') : 0
    });
  },

  /**
   * Disk and CPU KPIs of the host running ROCKETMQ_BROKER (values come from AMS)
   */
  loadHostMetrics: function () {
    var broker = App.SlaveComponent.find('ROCKETMQ_BROKER'),
      hosts = broker ? broker.get('hostNames') : null,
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
          brokerCpuPercent: (user + system).toFixed(1) + '%',
          brokerCpuDesc: 'User ' + user.toFixed(1) + '% / System ' + system.toFixed(1) + '%'
        });
      })
      .catch(function () {
        // keep placeholder values if metrics are unavailable
      });
  }
});
