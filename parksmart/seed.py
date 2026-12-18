"""Demo data: a few accounts and two parking lots."""
from .models import Driver, ParkingAdministrator, Role, SecurityGuard

ACCOUNTS = [
    ("admin@uni.edu", "admin123", "Parking administrator"),
    ("finance@uni.edu", "finance123", "Finance officer"),
    ("guard@uni.edu", "guard123", "Security guard"),
    ("sara@uni.edu", "sara123", "Driver (student)"),
    ("omar@uni.edu", "omar123", "Driver with a disability"),
]


def seed(ctx) -> None:
    """Fill an empty database. Does nothing if users already exist."""
    db = ctx.db
    if db.users.all():
        return
    db.users.add(ParkingAdministrator("ADM1", "Alex Admin", "admin@uni.edu", "admin123", "S-100"))
    db.users.add(ParkingAdministrator("FIN1", "Fatma Finance", "finance@uni.edu", "finance123",
                                      "S-200", role=Role.FINANCE))
    db.users.add(SecurityGuard("GRD1", "Gamal Guard", "guard@uni.edu", "guard123", "B-17"))
    db.users.add(Driver("DRV1", "Sara Student", "sara@uni.edu", "sara123", "20255048"))
    db.users.add(Driver("DRV2", "Omar Driver", "omar@uni.edu", "omar123", "20256018", has_disability=True))
    ctx.parking.create_lot("Lot A", standard=45, accessible=5)
    ctx.parking.create_lot("Lot B", standard=20, accessible=2)
