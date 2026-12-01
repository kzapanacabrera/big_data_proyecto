#!/usr/bin/env bash
set -euo pipefail

role=${1:?Indica el rol Hadoop}
export HADOOP_HOME=${HADOOP_HOME:-/opt/hadoop}
export PATH="$HADOOP_HOME/bin:$PATH"
export HADOOP_CONF_DIR=/tmp/academico-hadoop-conf
export HADOOP_LOG_DIR=/tmp/academico-hadoop-logs
export HADOOP_HEAPSIZE_MAX=${HADOOP_HEAPSIZE_MAX:-256}
mkdir -p "$HADOOP_CONF_DIR" "$HADOOP_LOG_DIR"
cp -a "$HADOOP_HOME/etc/hadoop/." "$HADOOP_CONF_DIR/"

cat > "$HADOOP_CONF_DIR/core-site.xml" <<XML
<configuration>
  <property><name>fs.defaultFS</name><value>hdfs://$VM1_IP:8020</value></property>
</configuration>
XML
cat > "$HADOOP_CONF_DIR/hdfs-site.xml" <<XML
<configuration>
  <property><name>dfs.replication</name><value>3</value></property>
  <property><name>dfs.namenode.name.dir</name><value>file:///project-data/namenode</value></property>
  <property><name>dfs.datanode.data.dir</name><value>file:///project-data/datanode</value></property>
  <property><name>dfs.namenode.rpc-address</name><value>$VM1_IP:8020</value></property>
  <property><name>dfs.namenode.http-address</name><value>$VM1_IP:9870</value></property>
  <property><name>dfs.namenode.datanode.registration.ip-hostname-check</name><value>false</value></property>
  <property><name>dfs.datanode.hostname</name><value>$NODE_IP</value></property>
  <property><name>dfs.datanode.address</name><value>$NODE_IP:9866</value></property>
  <property><name>dfs.datanode.ipc.address</name><value>$NODE_IP:9867</value></property>
  <property><name>dfs.datanode.http.address</name><value>$NODE_IP:9864</value></property>
  <property><name>dfs.client.use.datanode.hostname</name><value>true</value></property>
  <property><name>dfs.datanode.use.datanode.hostname</name><value>true</value></property>
</configuration>
XML
cat > "$HADOOP_CONF_DIR/yarn-site.xml" <<XML
<configuration>
  <property><name>yarn.resourcemanager.hostname</name><value>$VM1_IP</value></property>
  <property><name>yarn.nodemanager.hostname</name><value>$NODE_IP</value></property>
  <property><name>yarn.nodemanager.address</name><value>$NODE_IP:8041</value></property>
  <property><name>yarn.nodemanager.localizer.address</name><value>$NODE_IP:8040</value></property>
  <property><name>yarn.nodemanager.webapp.address</name><value>$NODE_IP:8042</value></property>
  <property><name>yarn.nodemanager.resource.memory-mb</name><value>${YARN_NODE_MEMORY_MB:-768}</value></property>
  <property><name>yarn.nodemanager.resource.cpu-vcores</name><value>${YARN_NODE_CORES:-1}</value></property>
  <property><name>yarn.scheduler.minimum-allocation-mb</name><value>256</value></property>
  <property><name>yarn.scheduler.maximum-allocation-mb</name><value>4096</value></property>
  <property><name>yarn.nodemanager.vmem-check-enabled</name><value>false</value></property>
  <property><name>yarn.nodemanager.disk-health-checker.max-disk-utilization-per-disk-percentage</name><value>${YARN_DISK_MAX_PERCENT:-90}</value></property>
  <property><name>yarn.nodemanager.disk-health-checker.min-free-space-per-disk-mb</name><value>${YARN_DISK_MIN_FREE_MB:-0}</value></property>
  <property><name>yarn.nodemanager.env-whitelist</name><value>JAVA_HOME,HADOOP_COMMON_HOME,HADOOP_HDFS_HOME,HADOOP_CONF_DIR,HADOOP_YARN_HOME,HADOOP_HOME,PATH,LANG,TZ,SPARK_LOCAL_IP</value></property>
  <property><name>yarn.nodemanager.local-dirs</name><value>/project-data/nodemanager/local</value></property>
  <property><name>yarn.nodemanager.log-dirs</name><value>/project-data/nodemanager/logs</value></property>
</configuration>
XML

case "$role" in
  namenode)
    mkdir -p /project-data/namenode
    if [ ! -f /project-data/namenode/current/VERSION ]; then
      if [ -n "$(find /project-data/namenode -mindepth 1 -maxdepth 1 -print -quit)" ]; then
        echo 'El volumen NameNode contiene datos; se requiere revisar su estado.' >&2
        exit 2
      fi
      hdfs namenode -format -nonInteractive
    fi
    exec hdfs namenode
    ;;
  datanode)
    exec hdfs datanode
    ;;
  resourcemanager|nodemanager)
    export SPARK_LOCAL_IP=$NODE_IP
    exec yarn "$role"
    ;;
  *)
    echo "Rol Hadoop desconocido: $role" >&2
    exit 2
    ;;
esac
