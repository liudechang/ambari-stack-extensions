# Ambari Web extensions

The stock Ambari service summary page only knows upstream services. These
extensions add summary cards and heat-map sections for the custom services in
this repository.

## Injectors

`inject/` contains self-contained browser snippets that define custom
`App.MainDashboardService*View` classes and render the summary row. They are
loaded into the deployed `app.js`.

`patches/` contains Python scripts that:

1. back up `/usr/lib/ambari-server/web/javascripts/app.js`;
2. append the matching injector;
3. register the service class in the custom view map;
4. add the service to the heat-map section list where applicable.

Review the paths and service-name patterns in each patch before running it,
then restart Ambari Server and hard-refresh the browser.

## Source views

`views/` and `templates/` contain the corresponding Ember views and Handlebars
templates. Doris and RocketMQ are registered in Ambari Web's service summary
map directly; the other services can also be enabled through the injectors.

When building Ambari Web from source, copy these files into:

```text
ambari-web/app/views/main/service/services/
ambari-web/app/templates/main/service/services/
```

and add the service names to `serviceCustomViewsMap` in
`ambari-web/app/views/main/service/info/summary.js`.

## Elasticsearch authentication

The Elasticsearch summary view can call a secured Elasticsearch REST endpoint.
It reads optional HTTP Basic credentials from the global:

```js
window.ELASTICSEARCH_BASIC_AUTH = 'user:password';
```

Set this in the Ambari Web bootstrap or an injector. If it is unset, the view
calls Elasticsearch without an `Authorization` header, which is appropriate
only when Elasticsearch security is disabled.

Never hard-code credentials in the view or in `app.js`.
