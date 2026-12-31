"""Optional read-only AWS collection with existing authorized credentials; may incur charges."""
import argparse, datetime, json, re
from pathlib import Path
import boto3
from botocore.config import Config
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--region",required=True)
p.add_argument("--instance-id",required=True)
p.add_argument("--out",default="aws-snapshot.json")
p.add_argument("--confirm-authorized-existing-access",action="store_true",help="Confirm existing authorized access and reviewed cost")
a=p.parse_args()
if not a.confirm_authorized_existing_access: p.error("Existing authorized AWS access and cost review required. No account or resource creation is provided.")
if not re.fullmatch(r"i-[0-9a-f]+",a.instance_id): p.error("Invalid instance ID")
cfg=Config(connect_timeout=5,read_timeout=15,retries={"max_attempts":2})
session=boto3.Session(region_name=a.region)
ec2=session.client("ec2",config=cfg)
cw=session.client("cloudwatch",config=cfg)
now=datetime.datetime.now(datetime.timezone.utc)
response=ec2.describe_instances(InstanceIds=[a.instance_id])
instances=[{"id":i["InstanceId"],"type":i["InstanceType"],"state":i["State"]["Name"]} for r in response["Reservations"] for i in r["Instances"]]
points=cw.get_metric_statistics(Namespace="AWS/EC2",MetricName="CPUUtilization",Dimensions=[{"Name":"InstanceId","Value":a.instance_id}],StartTime=now-datetime.timedelta(hours=1),EndTime=now,Period=300,Statistics=["Average"])
data={"source":"AWS EC2 / CloudWatch APIs","collected_at":now.isoformat(),"region":a.region,"instances":instances,
"metrics":[{"timestamp":x["Timestamp"].isoformat(),"average":x["Average"],"unit":x["Unit"]} for x in sorted(points["Datapoints"],key=lambda x:x["Timestamp"])]}
Path(a.out).write_text(json.dumps(data,indent=2),encoding="utf-8")
print("AWS observation saved. Inspect before importing into AWS monitoring page.")
