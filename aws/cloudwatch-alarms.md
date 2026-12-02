# CloudWatch alarms - AWS CLI examples

Run these only after the AWS resources and SNS topic exist. Replace placeholders. Alarm creation can incur costs depending on metrics/features.

## CPU utilization alarm for EC2
```bash
aws cloudwatch put-metric-alarm \
  --alarm-name warehouse-ec2-high-cpu \
  --namespace AWS/EC2 --metric-name CPUUtilization \
  --dimensions Name=InstanceId,Value=i-REPLACE_ME \
  --statistic Average --period 300 --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 --alarm-actions arn:aws:sns:REGION:ACCOUNT_ID:warehouse-alerts
```

## RDS CPU alarm
```bash
aws cloudwatch put-metric-alarm \
  --alarm-name warehouse-rds-high-cpu \
  --namespace AWS/RDS --metric-name CPUUtilization \
  --dimensions Name=DBInstanceIdentifier,Value=warehouse-db \
  --statistic Average --period 300 --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 --alarm-actions arn:aws:sns:REGION:ACCOUNT_ID:warehouse-alerts
```

## Composite alarm example
```bash
aws cloudwatch put-composite-alarm \
  --alarm-name warehouse-critical-composite \
  --alarm-rule 'ALARM(warehouse-ec2-high-cpu) OR ALARM(warehouse-rds-high-cpu)' \
  --alarm-actions arn:aws:sns:REGION:ACCOUNT_ID:warehouse-alerts
```

## Missing data
CloudWatch metric alarms support `--treat-missing-data` values `missing`, `ignore`, `breaching`, and `notBreaching`. Choose based on the metric: for a heartbeat/availability metric, missing data may indicate a failure; for sparse metrics, treating missing data as non-breaching may avoid false alarms. Document the selected policy in the alarm.
