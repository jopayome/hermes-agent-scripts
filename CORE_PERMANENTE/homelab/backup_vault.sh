#!/bin/bash
BACKUP_DIR="/root/backups_vault"
mkdir -p "$BACKUP_DIR"
FECHA=$(date +%Y%m%d_%H%M%S)
tar -czf "$BACKUP_DIR/backup_vault_$FECHA.tar.gz" -C /root/hermes-agent obsidian_vault
# Mantener solo los ultimos 15 backups
find "$BACKUP_DIR" -name "backup_vault_*.tar.gz" -type f -mtime +15 -delete
