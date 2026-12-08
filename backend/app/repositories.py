from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import User, UserCredential, Device, DeviceOwnership, DeviceInstallation, DeviceKey, DevicePassport

class IdentityRepository:
    def __init__(self,db:AsyncSession): self.db=db
    async def by_phone(self,phone:str):
        return await self.db.scalar(select(User).join(UserCredential).where(UserCredential.kind=="phone",UserCredential.subject==phone))
    def new_user(self,phone:str):
        user=User(); user.credentials=[UserCredential(kind="phone",subject=phone)];self.db.add(user);return user
class DeviceRepository:
    def __init__(self,db:AsyncSession): self.db=db
    async def owned(self,device_id,user_id):
        return await self.db.scalar(select(Device).join(DeviceOwnership).where(Device.id==device_id,DeviceOwnership.user_id==user_id,DeviceOwnership.ended_at.is_(None)))
    async def register(self,user_id,label,platform,public_key,hardware_info):
        import hashlib,base64,json
        from .services import encrypt_device_metadata
        raw=base64.b64decode(public_key,validate=True)
        fingerprint=hashlib.sha256(raw).hexdigest()
        device=Device(label=label,platform=platform,hardware_info_encrypted=encrypt_device_metadata(json.dumps(hardware_info,sort_keys=True,separators=(",",":"))));self.db.add(device);await self.db.flush()
        owner=DeviceOwnership(device_id=device.id,user_id=user_id,epoch=1);self.db.add(owner);await self.db.flush()
        install=DeviceInstallation(device_id=device.id,ownership_id=owner.id,status="pending");self.db.add(install);await self.db.flush()
        self.db.add_all([DeviceKey(installation_id=install.id,public_key=public_key,fingerprint=fingerprint,status="pending"),DevicePassport(device_id=device.id)])
        return device,install
