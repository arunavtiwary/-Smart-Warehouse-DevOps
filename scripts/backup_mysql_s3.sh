#!/usr/bin/env bash
# MySQL backup script for Smart Warehouse (Docker Swarm -> AWS S3)
#
# Prerequisites on EC2:
#   - awscli installed and EC2 IAM role with s3:PutObject on your backup bucket
#   - chmod +x scripts/backup_mysql_s3.sh
#
# Example cron entry (daily at 02:00 UTC):
#   0 2 * * * S3_BUCKET=your-private-bucket-name MYSQL_USER=warehouse MYSQL_PASSWORD=warehousepass MYSQL_DATABASE=warehouse /home/ubuntu/Smart_Warehouse_DevOps_Project/scripts/backup_mysql_s3.sh >> /var/log/warehouse_backup.log 2>&1

set -euo pipefail

: "${S3_BUCKET:?S3_BUCKET environment variable must be set}"
MYSQL_DATABASE="${MYSQL_DATABASE:-warehouse}"
MYSQL_USER="${MYSQL_USER:-warehouse}"
MYSQL_PASSWORD="${MYSQL_PASSWORD:-warehousepass}"
BACKUP_DIR="${BACKUP_DIR:-/tmp/warehouse_backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"

mkdir -p "$BACKUP_DIR"

CONTAINER_ID="$(sudo docker ps --filter 'name=warehouse_mysql' --format '{{.ID}}' | head -n 1)"
if [ -z "$CONTAINER_ID" ]; then
  echo "ERROR: warehouse_mysql container not found." >&2
  exit 1
fi

TIMESTAMP="$(date -u +%Y%m%d_%H%M%S)"
BACKUP_FILE="${BACKUP_DIR}/warehouse_${TIMESTAMP}.sql.gz"

sudo docker exec "$CONTAINER_ID" \
  mysqldump --single-transaction --routines --triggers -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE" \
  | gzip > "$BACKUP_FILE"

aws s3 cp "$BACKUP_FILE" "s3://${S3_BUCKET}/backups/warehouse_${TIMESTAMP}.sql.gz"

# Clean up old local backup files
find "$BACKUP_DIR" -type f -name 'warehouse_*.sql.gz' -mtime +"$RETENTION_DAYS" -delete

echo "Backup uploaded successfully: s3://${S3_BUCKET}/backups/warehouse_${TIMESTAMP}.sql.gz"
