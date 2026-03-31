from datetime import datetime
from models import db, AuditLog

def log_action(user, role, action):
    log = AuditLog(user=user, role=role, action=action,
                   timestamp=str(datetime.now()))
    db.session.add(log)
    db.session.commit()
