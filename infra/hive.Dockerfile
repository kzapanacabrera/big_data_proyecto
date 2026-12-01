FROM curlimages/curl:8.14.1 AS jdbc
RUN curl --fail --silent --show-error --location \
    https://repo.maven.apache.org/maven2/org/postgresql/postgresql/42.7.7/postgresql-42.7.7.jar \
    --output /tmp/postgresql.jar

FROM apache/hive:4.0.0
COPY --from=jdbc /tmp/postgresql.jar /opt/hive/lib/postgresql.jar
