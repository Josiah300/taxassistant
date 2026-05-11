@echo off
set PYTHONPATH=C:\Users\Administrator\tax-architect
cd /d C:\Users\Administrator\tax-architect\backend
uvicorn app.main:app --reload --port 8000
