from datetime import datetime, date, timezone
from django.core.management.base import BaseCommand
from api.models import Device

def luhn_imei(seed):
    digits=str(seed).zfill(14)[:14]
    total=0
    for i,d in enumerate(reversed(digits)):
        n=int(d)*(2 if i%2==0 else 1)
        total+=n//10+n%10
    return digits+str((10-total%10)%10)

class Command(BaseCommand):
    help="Create five synthetic sample devices idempotently."
    def handle(self,*args,**kwargs):
        samples=[
          ("MOCK-TF600001","TF6",85,True,"AVAILABLE",5.25),
          ("MOCK-TF600002","TF6S",70,True,"IN_TRIP",6.20),
          ("MOCK-TF600003","TF6",15,True,"AVAILABLE",9.80),
          ("MOCK-TF600004","TF6S",10,False,"MAINTENANCE",3.50),
          ("MOCK-TF600005","TF6",45,False,"AVAILABLE",7.10),
        ]
        for i,(did,typ,battery,online,status,temp) in enumerate(samples,1):
            if Device.objects.filter(device_id=did).exists():continue
            Device.objects.create(
              device_id=did,device_name=f"Cold Chain Tracker {i:02d}",device_type=typ,
              serial_number=f"MOCKSN{i:06d}",imei=luhn_imei(1234567890123+i),
              iccid=str(8901000000000000000+i),manufacturer="Demo Devices",
              model_number=f"{typ}-PRIME",hardware_version="1.1",firmware_version="1.0.19",
              battery_percentage=battery,signal_strength=-65-i,temperature=temp,humidity=60+i,
              latitude=13.034607+i/1000,longitude=77.623421+i/1000,location_type="WIFI",
              power_source="BATTERY",is_charging=False,is_online=online,movement_status="IDLE",
              device_status=status,sampling_interval=5,upload_interval=15,
              last_reported_at=datetime(2026,11,30,8,30,tzinfo=timezone.utc),
              manufactured_on=date(2026,1,10),registered_on=date(2026,11,1),
              contact_email="operator@example.com",contact_phone="+12025550101",
              description="Synthetic seeded tracker.")
        self.stdout.write(self.style.SUCCESS("Seed command complete."))
