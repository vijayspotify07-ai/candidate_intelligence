# Candidate Intelligence Platform

This repository contains a working MVP for the AI-powered Candidate Intelligence and Job Readiness Platform described in the product brief.

## Features
- Candidate registration and login
- Resume upload and text parsing
- Structured candidate profile creation
- Completeness analysis and missing-field detection
- Gap-filling question workflow
- Candidate role recommendations
- Candidate role selection
- Adaptive assessment flow and readiness benchmark
- Knowledge chunk storage for candidate retrieval

## Run locally

1. Install dependencies:
   pip install -r requirements.txt
2. Start the API:
   uvicorn app.main:app --reload
3. Open the docs:
   http://127.0.0.1:8000/docs

## Example API flow
- Register: POST /auth/register
- Login: POST /auth/login
- Upload resume: POST /resume/upload
- View profile: GET /profile/me
- Answer gap question: POST /profile/gap-fill
- Get role recommendations: GET /recommendations
- Select roles: POST /profile/role-preferences
- Start assessment: POST /assessments/start
- Answer question: POST /assessments/{session_id}/answer
- View benchmark: GET /benchmark

## Notes
This is a Phase 1 MVP designed to be runnable and demonstrable without a large external ML stack.
