# app.js patchers

These scripts patch the deployed Ambari Web bundle at:

```text
/usr/lib/ambari-server/web/javascripts/app.js
```

Each script:

1. backs up `app.js`;
2. adds the service to the custom summary-view map;
3. appends the matching injector from `../inject/`;
4. makes the service eligible for the heat-map section where applicable.

Run one script at a time and restart Ambari Server afterwards.

## Compatibility

The exact string patterns in these scripts come from an Ambari 3.0.0 build that
already includes the Doris and RocketMQ view registrations shipped in
`../views/` and `../templates/`. If you are patching a stock Ambari build,
first:

1. copy the Doris/RocketMQ views and templates into the Ambari Web source;
2. add `DORIS` and `ROCKETMQ` to `serviceCustomViewsMap` in
   `ambari-web/app/views/main/service/info/summary.js`;
3. rebuild/redeploy Ambari Web.

Then review and run these patchers. If your `app.js` differs, adapt the
`old1`/`old2`/`old3` patterns rather than forcing the replacement.
