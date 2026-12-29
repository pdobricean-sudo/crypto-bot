#!/bin/bash
# Rulat de cron la ~15 min pe serverul AWS.
cd /home/ubuntu/bot || exit 1
. /home/ubuntu/bot/secrets.env
echo "=== $(TZ=Europe/Bucharest date '+%Y-%m-%d %H:%M RO') ===" >> /home/ubuntu/bot/bot.log
/home/ubuntu/bot/venv/bin/python /home/ubuntu/bot/cloud_bot.py >> /home/ubuntu/bot/bot.log 2>&1
