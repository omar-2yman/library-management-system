"""UC10 Daily Backup (R15)."""
import os
import shutil
from datetime import datetime

import config
from controllers import db, Result
from persistence.dbmgr import DB_PATH, BASE


class BackupController:
    def lastBackup(self):
        return db.getMeta("last_backup")

    def listBackups(self):
        folder = os.path.join(BASE, config.BACKUP_FOLDER)
        files = sorted((f for f in os.listdir(folder) if f.endswith(".db")), reverse=True) if os.path.isdir(folder) else []
        return [(f, os.path.getsize(os.path.join(folder, f))) for f in files[:10]]

    def startBackup(self):
        folder = os.path.join(BASE, config.BACKUP_FOLDER)
        os.makedirs(folder, exist_ok=True)
        now = datetime.now()
        name = f"library_{now:%Y-%m-%d_%H-%M-%S}.db"
        shutil.copy2(DB_PATH, os.path.join(folder, name))
        stamp = now.strftime("%d %b %Y, %H:%M")
        db.setMeta("last_backup", stamp)
        return Result(True, f"Backup completed: {stamp}", file=name)
