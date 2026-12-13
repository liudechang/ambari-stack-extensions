;(function(){
  function define() {
    var App = window.App;
    if (!App) { return false; }
    if (App.MainDashboardServiceElasticsearchView) { return true; }
    var Em = window.Em || window.Ember;
    if (!Em || !Em.Handlebars || !Em.Handlebars.compile || !App.MainDashboardServiceView) { return false; }
    App.MainDashboardServiceElasticsearchView = App.MainDashboardServiceView.extend({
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
      template: Em.Handlebars.compile(
        '<div class="row component-summary">' +
        '{{view App.SummaryMasterComponentsView mastersCompBinding="view.parentView.mastersObj" componentCommonWidgetsViewBinding="view.parentView.componentCommonWidgetsView"}}' +
        '<div class="col-md-12"><div class="col-md-2">{{#if view.parentView.showComponentsTitleForNonMasters}}{{t dashboard.services.hdfs.summary.components}}{{/if}}</div>' +
        '<div class="col-md-10">{{view App.SummarySlaveComponentsView slavesObjBinding="view.parentView.slavesObj"}}{{view App.SummaryClientComponentsView clientsObjBinding="view.parentView.clientObj"}}</div></div>' +
        '</div>' +
        '<div class="col-md-12 metrics-summary not-separate-section">' +
        '<div class="col-md-2">{{t dashboard.services.hdfs.summary.service-metrics}}</div>' +
        '<div class="col-md-10">' +
        '<div class="row col-md-3 elasticsearch-cluster-status"><div class="summary-value"><div class="main-info">{{view.clusterStatus}}</div><div class="info-desc">集群健康</div></div><div class="summary-label">集群状态</div></div>' +
        '<div class="row col-md-3 elasticsearch-nodes"><div class="summary-value main-info">{{view.nodeStarted}} / {{view.nodeTotal}}</div><div class="summary-label">Elasticsearch 节点</div></div>' +
        '<div class="row col-md-3 elasticsearch-indices"><div class="summary-value main-info">{{view.indexCount}}</div><div class="summary-label">索引数量</div></div>' +
        '<div class="row col-md-3 elasticsearch-docs"><div class="summary-value main-info">{{view.docCount}}</div><div class="summary-label">文档总数</div></div>' +
        '<div class="row col-md-3 elasticsearch-heap"><div class="summary-value"><div class="main-info">{{view.heapPercent}}</div><div class="info-desc">{{view.heapDesc}}</div></div><div class="summary-label">JVM 堆使用</div></div>' +
        '<div class="row col-md-3 elasticsearch-storage"><div class="summary-value"><div class="main-info">{{view.storageUsedPercent}}</div><div class="info-desc">{{view.storageUsedDesc}}</div></div><div class="summary-label">主机磁盘</div></div>' +
        '<div class="row col-md-3 elasticsearch-cpu"><div class="summary-value"><div class="main-info">{{view.hostCpuPercent}}</div><div class="info-desc">{{view.hostCpuDesc}}</div></div><div class="summary-label">主机 CPU</div></div>' +
        '</div>' +
        '</div>'
      ),
      didInsertElement: function () {
        this._super();
        this.scheduleMetricsLoad();
      },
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
      loadHostMetrics: function () {
        var server = App.MasterComponent.find('ELASTICSEARCH_SERVER'),
          hosts = server ? server.get('hostNames') : null,
          host = hosts && (hosts.objectAt ? hosts.objectAt(0) : hosts[0]),
          self = this;
        if (!host) { return; }
        fetch('/api/v1/clusters/' + App.get('clusterName') + '/hosts/' + host +
          '?fields=metrics/disk,metrics/cpu', {credentials: 'same-origin'})
          .then(function (response) { return response.json(); })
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
      loadEsMetrics: function () {
        var server = App.MasterComponent.find('ELASTICSEARCH_SERVER'),
          hosts = server ? server.get('hostNames') : null,
          host = hosts && (hosts.objectAt ? hosts.objectAt(0) : hosts[0]),
          self = this;
        if (!host) { return; }
        fetch('/api/v1/clusters/' + App.get('clusterName') + '/hosts/' + host +
          '?fields=Hosts/ip', {credentials: 'same-origin'})
          .then(function (response) { return response.json(); })
          .then(function (data) {
            var ip = (data.Hosts && data.Hosts.ip) || host,
              base = 'http://' + ip + ':9200',
              auth = {
                mode: 'cors',
                headers: window.ELASTICSEARCH_BASIC_AUTH ? {'Authorization': 'Basic ' + btoa(window.ELASTICSEARCH_BASIC_AUTH)} : {}
              };
            fetch(base + '/_cluster/health', auth)
              .then(function (response) { return response.json(); })
              .then(function (health) {
                self.set('clusterStatus', String(health.status || 'unknown').toUpperCase());
              })
              .catch(function () {});
            fetch(base + '/_cat/indices?format=json&h=index', auth)
              .then(function (response) { return response.json(); })
              .then(function (rows) { self.set('indexCount', rows.length); })
              .catch(function () {});
            fetch(base + '/_cat/count?format=json&h=count', auth)
              .then(function (response) { return response.json(); })
              .then(function (rows) {
                var count = rows.length ? Number(rows[0].count) : 0;
                self.set('docCount', count.toLocaleString());
              })
              .catch(function () {});
            fetch(base + '/_nodes/stats/jvm?filter_path=nodes.*.jvm.mem.heap_used_percent', auth)
              .then(function (response) { return response.json(); })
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
    window.__ELASTICSEARCH_DEFINED = true;
    return true;
  }
  window.__defineElasticsearchView = define;
  if (!define()) {
    var tries = 0;
    var timer = setInterval(function () {
      if (define() || ++tries > 120) { clearInterval(timer); }
    }, 500);
  }
})();


;(function(){
  function define() {
    var App = window.App;
    if (!App) { return false; }
    if (App.MainDashboardServiceKylinView) { return true; }
    var Em = window.Em || window.Ember;
    if (!Em || !Em.Handlebars || !Em.Handlebars.compile || !App.MainDashboardServiceView) { return false; }
    App.MainDashboardServiceKylinView = App.MainDashboardServiceView.extend({
      serverTotal: 0,
      serverStarted: 0,
      hostCpuPercent: '—',
      hostCpuDesc: '—',
      memUsedPercent: '—',
      memUsedDesc: '—',
      storageUsedPercent: '—',
      storageUsedDesc: '—',
      template: Em.Handlebars.compile(
        '<div class="row component-summary">' +
        '{{view App.SummaryMasterComponentsView mastersCompBinding="view.parentView.mastersObj" componentCommonWidgetsViewBinding="view.parentView.componentCommonWidgetsView"}}' +
        '<div class="col-md-12"><div class="col-md-2">{{#if view.parentView.showComponentsTitleForNonMasters}}{{t dashboard.services.hdfs.summary.components}}{{/if}}</div>' +
        '<div class="col-md-10">{{view App.SummarySlaveComponentsView slavesObjBinding="view.parentView.slavesObj"}}{{view App.SummaryClientComponentsView clientsObjBinding="view.parentView.clientObj"}}</div></div>' +
        '</div>' +
        '<div class="col-md-12 metrics-summary not-separate-section">' +
        '<div class="col-md-2">{{t dashboard.services.hdfs.summary.service-metrics}}</div>' +
        '<div class="col-md-10">' +
        '<div class="row col-md-3 kylin-server-nodes"><div class="summary-value main-info">{{view.serverStarted}} / {{view.serverTotal}}</div><div class="summary-label">Kylin Server 节点</div></div>' +
        '<div class="row col-md-3 kylin-host-cpu"><div class="summary-value"><div class="main-info">{{view.hostCpuPercent}}</div><div class="info-desc">{{view.hostCpuDesc}}</div></div><div class="summary-label">主机 CPU</div></div>' +
        '<div class="row col-md-3 kylin-host-memory"><div class="summary-value"><div class="main-info">{{view.memUsedPercent}}</div><div class="info-desc">{{view.memUsedDesc}}</div></div><div class="summary-label">主机内存</div></div>' +
        '<div class="row col-md-3 kylin-host-disk"><div class="summary-value"><div class="main-info">{{view.storageUsedPercent}}</div><div class="info-desc">{{view.storageUsedDesc}}</div></div><div class="summary-label">主机磁盘</div></div>' +
        '</div>' +
        '</div>'
      ),
      didInsertElement: function () {
        this._super();
        this.scheduleMetricsLoad();
      },
      scheduleMetricsLoad: function () {
        var self = this,
          attempts = 0;
        function tryLoad() {
          var clusterName = App.get('clusterName'),
            server = App.MasterComponent.find('KYLIN_SERVER');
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
        var server = App.MasterComponent.find('KYLIN_SERVER');
        this.setProperties({
          serverTotal: server ? server.get('totalCount') : 0,
          serverStarted: server ? server.get('startedCount') : 0
        });
      },
      loadHostMetrics: function () {
        var server = App.MasterComponent.find('KYLIN_SERVER'),
          hosts = server ? server.get('hostNames') : null,
          host = hosts && (hosts.objectAt ? hosts.objectAt(0) : hosts[0]),
          self = this;
        if (!host) { return; }
        fetch('/api/v1/clusters/' + App.get('clusterName') + '/hosts/' + host +
          '?fields=metrics/disk,metrics/cpu,metrics/memory', {credentials: 'same-origin'})
          .then(function (response) { return response.json(); })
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
    window.__KYLIN_DEFINED = true;
    return true;
  }
  window.__defineKylinView = define;
  if (!define()) {
    var tries = 0;
    var timer = setInterval(function () {
      if (define() || ++tries > 120) { clearInterval(timer); }
    }, 500);
  }
})();
