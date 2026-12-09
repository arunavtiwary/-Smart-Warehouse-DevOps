# CloudWatch alarms - AWS CLI examples

Run these after the EC2 instance and SNS topic exist. Replace placeholders with your actual Instance ID, region, and account ID.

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

## EC2 instance status check alarm
```bash
aws cloudwatch put-metric-alarm \
  --alarm-name warehouse-ec2-status-failed \
  --namespace AWS/EC2 --metric-name StatusCheckFailed \
  --dimensions Name=InstanceId,Value=i-REPLACE_ME \
  --statistic Maximum --period 60 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold \
  --evaluation-periods 2 --alarm-actions arn:aws:sns:REGION:ACCOUNT_ID:warehouse-alerts
```

## Composite alarm example
```bash
aws cloudwatch put-composite-alarm \
  --alarm-name warehouse-critical-composite \
  --alarm-rule 'ALARM(warehouse-ec2-high-cpu) OR ALARM(warehouse-ec2-status-failed)' \
  --alarm-actions arn:aws:sns:REGION:ACCOUNT_ID:warehouse-alerts
```

## Missing data
CloudWatch metric alarms support `--treat-missing-data` values `missing`, `ignore`, `breaching`, and `notBreaching`. For a heartbeat/status check metric, `breaching` treats missing data as a failure; for sparse metrics, `notBreaching` avoids false alarms.
